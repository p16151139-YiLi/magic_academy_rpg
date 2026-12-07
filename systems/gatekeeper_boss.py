"""Data-driven, pygame-independent Gatekeeper boss prototype.

This is the battle-logic core; NOT wired into GameScene or presented as a
released boss. Scenes can supply player position, world obstacles and damage.
Sourcing stats: Gatekeeper_Boss_Stats_Design_V1.json; player-corrected ranged
binding projectile overrides the outdated design-file's sword-control entry.
"""
from __future__ import annotations
from dataclasses import dataclass, field
from collections import deque
from math import atan2, cos, sin, hypot, pi
from typing import Any
import random

MAX_HP=14000
CORE_PERIOD=15.0
CORE_WINDOW=5.0
CORE_HP=320
CORE_DAMAGE=1400
PHASE_TWO_HP=7000
PHASE_TWO_TIMER=300.0
TRANSFORMATION_DURATION=1.8
DEBUFF_DURATION=5.0
BIND_DURATION=0.8
DIRECTIONS=('down','left','right','up')
PHASE_ONE_ORDER=('charged_slash','equipment_break','fire_rain','lightning','binding_strike')
COMBOS=(
    ('charged_slash','lightning'), ('charged_slash','fire_rain'),
    ('equipment_break','lightning'),('equipment_break','charged_slash'),
    ('equipment_break','fire_rain'),('equipment_break','binding_strike'),
    ('binding_strike','fire_rain'),('binding_strike','lightning'),
    ('fire_rain','lightning'))

@dataclass(frozen=True)
class Wall:
    x:float;y:float;w:float;h:float
    blocks_move:bool=True
    blocks_projectile:bool=True
    blocks_sword:bool=True
    blocks_spell_target:bool=True

    def contains(self,x,y):return self.x<=x<=self.x+self.w and self.y<=y<=self.y+self.h

@dataclass
class Player:
    x:float;y:float
    radius:float=16.0
    hp:float=1000.0
    armor_numeric_active:bool=True
    equipment_suppressed_until:float=0.0
    bound_until:float=0.0
    forced_defeat:bool=False

@dataclass
class Event:
    when:float
    tag:str
    data:dict[str,Any]=field(default_factory=dict)

@dataclass
class Projectile:
    x:float;y:float
    dx:float;dy:float
    speed:float=440.0
    radius:float=11.0
    expire_at:float=0.0

@dataclass
class GroundMark:
    kind:str;x:float;y:float;radius:float;impact_at:float
    attack_factor:float
    cast_id:int
    max_hits:int=3
    track_until:float=0.0
    tracking_decoy:bool=False


def line_rect(p,q,wall, expand=0):
    """Fraction of first segment intersection with an AABB, or None.

    Bounding-box expansion by projectile radius prevents tunnelling through
    thin walls even when one frame moves past the entire obstacle.
    """
    (x0,y0),(x1,y1)=p,q
    xmin=wall.x-expand; xmax=wall.x+wall.w+expand
    ymin=wall.y-expand; ymax=wall.y+wall.h+expand
    dx=x1-x0;dy=y1-y0
    lo=0.;hi=1.
    for s,t in ((-dx,x0-xmin),(dx,xmax-x0),(-dy,y0-ymin),(dy,ymax-y0)):
        if abs(s)<1e-9:
            if t<0:return None
        else:
            u=t/s
            if s<0:lo=max(lo,u)
            else:hi=min(hi,u)
            if lo>hi:return None
    return lo


def first_block(p,q,walls,which='blocks_projectile',expand=0):
    hits=(line_rect(p,q,w,expand) for w in walls if getattr(w,which))
    return min((h for h in hits if h is not None),default=None)

class GatekeeperBoss:
    def __init__(self,x=320.,y=180.,arena=(0.,0.,900.,600.),walls=(),seed=7, *, health_scale=1., core_health_scale=1., attack_scale=1., defense_scale=1., phase_two_defense_scale=None):
        self.x=float(x);self.y=float(y);self.arena=tuple(map(float,arena))
        self.walls=tuple(walls)
        self.rng=random.Random(seed)
        self.max_hp = MAX_HP * health_scale
        self.phase_two_hp = self.max_hp / 2
        self.max_core_hp = CORE_HP * core_health_scale
        self.attack_scale = attack_scale
        self.defense_scale = defense_scale
        self.phase_two_defense_scale = (defense_scale if phase_two_defense_scale is None
                                        else phase_two_defense_scale)
        self.hp = self.max_hp
        self.phase=1;self.elapsed=0.;self.phase_elapsed=0.
        self.core_exposed=False;self.core_hp=self.max_core_hp;self.core_close_at=0.
        self.next_core_at=CORE_PERIOD;self.core_broken_in_window=False
        self.stagger_until=0.
        self.next_cast_at=1.5;self.cast_pointer=0
        self.next_combo_at=3.5
        self.phase2_ready_at=None;self.phase2_countdown_left=PHASE_TWO_TIMER
        self.ultimate_started=False;self.ultimate_impact_at=None
        self.dead=False
        self.events=[];self.scheduled=[];self.projectiles=[];self.marks=[]
        self.cast_id=0;self.cast_hit_count={};self.active_tracks=[]
        self.player_behavior=deque(maxlen=160)
        self.recent_pairs=deque(maxlen=2)
        self.last_pair=None
        self.cooldowns={}

    def _emit(self,tag,**data):
        self.events.append(Event(round(self.elapsed,4),tag,data))

    def _schedule(self,delay,tag,**data):
        self.scheduled.append(Event(self.elapsed+max(0,float(delay)),tag,data))

    def _inside_arena(self,x,y,margin=30):
        X,Y,W,H=self.arena
        return X+margin<=x<=X+W-margin and Y+margin<=y<=Y+H-margin

    def _valid_ground(self,x,y):
        return self._inside_arena(x,y) and not any(w.contains(x,y) for w in self.walls if w.blocks_spell_target)

    def _harm(self,player,magic,scale):
        base=110 if magic and self.phase==2 else (80 if magic else 105 if self.phase==2 else 85)
        mul=2. if self.phase==1 and self.core_exposed else 1.
        # Defensive formula belongs to player stats integration; emit damage
        # calculation event with raw and multiplier rather than guessing armor.
        self._emit('damage_request',type='magic' if magic else 'physical',raw=round(base*scale*mul*self.attack_scale,3),
                   player_xy=(round(player.x,1),round(player.y,1)),core_exposure_multiplier=mul)

    def strike_boss(self,raw,damage_type='physical', *, keep_phase_two=False):
        if self.dead or self.ultimate_started:return 0
        defense=(180 if damage_type=='physical' else 170) if self.phase==1 else (65 if damage_type=='physical' else 60)
        dmg = max(0.0, float(raw))
        if damage_type != 'true':
            scale = self.defense_scale if self.phase == 1 else self.phase_two_defense_scale
            dmg *= 100 / (100 + defense * scale)
        floor = self.phase_two_hp if keep_phase_two and self.phase == 1 else 0
        dmg = min(dmg, max(0., self.hp - floor))
        self.hp = max(floor, self.hp-dmg)
        self._emit('boss_hurt',damage=round(dmg,2),damage_type=damage_type)
        self._phase_check()
        return dmg

    def strike_core(self,raw):
        if self.dead or self.phase!=1 or not self.core_exposed or self.core_broken_in_window:return 0
        amount=max(0,float(raw));self.core_hp-=amount
        self._emit('core_hurt',damage=round(amount,2),remaining=max(0,round(self.core_hp,2)))
        if self.core_hp<=0:
            self.core_broken_in_window=True
            self.core_exposed=False
            self.stagger_until=self.elapsed+1.5
            before=self.hp
            # Core cannot skip to death or erase the second phase; its floor is phase gate.
            self.hp=max(self.phase_two_hp,self.hp-self.max_hp*.1)
            self._emit('core_broken',max_hp_fraction=.1,damage=round(before-self.hp,2),stagger=1.5)
            self._phase_check()
        return amount

    def _phase_check(self):
        if self.hp<=0 and not self.dead:
            self.dead=True;self.projectiles.clear();self.marks.clear();self.scheduled.clear()
            self._emit('boss_defeated')
        elif self.phase==1 and self.hp<=self.phase_two_hp:
            self.phase=2;self.phase_elapsed=0
            self.core_exposed=False;self.next_core_at=float('inf')
            self.projectiles.clear();self.marks.clear();self.scheduled.clear()
            self.phase2_ready_at=self.elapsed+TRANSFORMATION_DURATION
            self.phase2_countdown_left=PHASE_TWO_TIMER
            self.next_combo_at=self.phase2_ready_at+1.0
            self._emit('mechanical_transformation_begin',duration=TRANSFORMATION_DURATION)

    def observe(self,kind):
        if kind in ('melee','ranged','movement','defensive','form_switch'):
            self.player_behavior.append((self.elapsed,kind))

    def behavior(self):
        counts={k:0 for k in ('melee','ranged','movement','defensive','form_switch')}
        for t,k in self.player_behavior:
            if self.elapsed-t<=8.0:counts[k]+=1
        return counts

    def eligible_pairs(self):
        return [pair for pair in COMBOS if all(self.cooldowns.get(skill,0)<=self.elapsed for skill in pair)]

    def choose_pair(self):
        valid=self.eligible_pairs()
        if not valid:return None
        activity=self.behavior()
        weights=[]
        for pair in valid:
            weight=1.0
            if activity['melee']>activity['ranged']:
                if 'charged_slash' in pair:weight*=2.5
                if 'binding_strike' in pair:weight*=1.25
            elif activity['ranged']>activity['melee']:
                if 'fire_rain' in pair or 'lightning' in pair:weight*=1.8
            if activity['movement']>=3 and 'lightning' in pair:weight*=1.3
            if activity['defensive']>=2 and 'equipment_break' in pair:weight*=2
            if pair in self.recent_pairs:weight*=.18
            weights.append(weight)
        pair=self.rng.choices(valid,weights=weights,k=1)[0]
        self.recent_pairs.append(pair)
        return pair

    def _random_fire_places(self,n=6):
        # Uniform arena samples; do not generate inside spell-blocking terrain.
        X,Y,W,H=self.arena;places=[]
        for _ in range(n):
            for _attempt in range(80):
                x=self.rng.uniform(X+50,X+W-50);y=self.rng.uniform(Y+50,Y+H-50)
                if self._valid_ground(x,y):places.append((x,y));break
        return places

    def cast(self,skill,player):
        if self.dead or self.ultimate_started:return
        if self.phase==1 and self.core_exposed and skill=='binding_strike':
            self._emit('skill_skipped_core_open',skill=skill);return
        decoy = getattr(self, 'decoy', None)
        if (decoy and decoy.active and decoy.remaining > 1.5
                and hypot(self.x-decoy.x, self.y-decoy.y) <= 340
                and first_block((self.x,self.y),decoy.position,self.walls,'blocks_projectile') is None):
            player = decoy
        self.cast_id+=1;cid=self.cast_id
        self.cast_hit_count[cid]=0
        self._emit('cast_begin',skill=skill,cast_id=cid,actor_track=({'charged_slash':'sword','binding_strike':'body_cast'}.get(skill,'device_overlay')),
                   independent_effects=True)
        # A body-animation slot and a device slot may be active together;
        # simultaneous sword/sword poses are never selected by COMBOS.
        if skill=='charged_slash':
            windup=1.3 if self.phase==1 else .75
            a=atan2(player.y-self.y,player.x-self.x)
            self._schedule(windup,'sword_active',cast_id=cid,angle=a)
        elif skill=='equipment_break':
            # Actual status delivery is conditional on LOS and range, not a guaranteed hit.
            self._schedule(.4,'equipment_debuff_pulse',cast_id=cid,decoy=decoy if player is decoy else None)
            if self.phase==2:self.cooldowns[skill]=self.elapsed+10.
        elif skill=='binding_strike':
            # Corrected: it is a ranged binding magic projectile. Sword remains held.
            self._schedule(.35,'binding_projectile_spawn',cast_id=cid,
                           decoy=decoy if player is decoy else None)
        elif skill=='lightning':
            lock=(float(player.x),float(player.y))
            if self._valid_ground(*lock):
                self.marks.append(GroundMark('lightning',*lock,44.,self.elapsed+.8,1.25,cid,
                                             track_until=self.elapsed+.44, tracking_decoy=player is decoy))
                self._emit('warning',skill=skill,target_xy=lock,duration=.8,cast_id=cid)
            else:self._emit('invalid_target',skill=skill)
        elif skill=='fire_rain':
            lock = (float(player.x), float(player.y))
            places = ([lock] if self._valid_ground(*lock) else []) + self._random_fire_places(5)
            for j,(x,y) in enumerate(places):
                self.marks.append(GroundMark('fire',x,y,65.,self.elapsed+1.1+j*.14,.3,cid))
                self._emit('warning',skill=skill,target_xy=(round(x,2),round(y,2)),cast_id=cid)

    def _run_scheduled(self,player):
        pending=self.scheduled;self.scheduled=[]
        for ev in pending:
            if ev.when>self.elapsed:
                self.scheduled.append(ev);continue
            k=ev.tag;d=ev.data
            if k=='sword_active':
                angle=d['angle'];a=atan2(player.y-self.y,player.x-self.x)
                dist=hypot(player.x-self.x,player.y-self.y)
                if dist<=140 and cos(a-angle)>=cos(pi*.44) and first_block((self.x,self.y),(player.x,player.y),self.walls,'blocks_sword') is None:
                    self._harm(player,False,1.45 if self.phase==1 else 1.2)
                decoy = getattr(self, 'decoy', None)
                if decoy and decoy.active:
                    delta = atan2(decoy.y-self.y,decoy.x-self.x)
                    if (hypot(decoy.x-self.x,decoy.y-self.y)<=140 and cos(delta-angle)>=cos(pi*.44)
                            and first_block((self.x,self.y),decoy.position,self.walls,'blocks_sword') is None):
                        decoy.take_hit()
                self._emit('sword_active',cast_id=d['cast_id'],landed=dist<=140 and cos(a-angle)>=cos(pi*.44))
            elif k=='binding_projectile_spawn':
                target = d.get('decoy')
                if target is None or not target.active:
                    target = player
                a = atan2(target.y-self.y,target.x-self.x)
                self.projectiles.append(Projectile(self.x,self.y,cos(a),sin(a),expire_at=self.elapsed+3.0))
                self._emit('binding_projectile_spawn',cast_id=d['cast_id'])
            elif k=='equipment_debuff_pulse':
                decoy = d.get('decoy')
                if decoy is not None:
                    if decoy.active:
                        decoy.take_hit()
                    continue
                clear=first_block((self.x,self.y),(player.x,player.y),self.walls,'blocks_projectile') is None
                in_range=hypot(player.x-self.x,player.y-self.y)<470
                if clear and in_range:
                    player.equipment_suppressed_until=max(player.equipment_suppressed_until,self.elapsed+DEBUFF_DURATION)
                    player.armor_numeric_active=False
                    self._emit('equipment_numeric_suppressed',fraction=1.,duration=5.,cast_id=d['cast_id'])
                else:self._emit('equipment_debuff_blocked',cast_id=d['cast_id'])

    def _move_projectiles(self,dt,player):
        remaining=[]
        for p in self.projectiles:
            if self.elapsed>=p.expire_at:continue
            start=(p.x,p.y);dest=(p.x+p.dx*p.speed*dt,p.y+p.dy*p.speed*dt)
            hit=first_block(start,dest,self.walls,'blocks_projectile',expand=p.radius)
            if hit is not None:
                self._emit('binding_blocked_by_terrain',at=hit);continue
            p.x,p.y=dest
            decoy = getattr(self, 'decoy', None)
            if decoy and decoy.active and hypot(p.x-decoy.x,p.y-decoy.y)<=p.radius+decoy.radius:
                decoy.take_hit()
                continue
            if hypot(p.x-player.x,p.y-player.y)<=p.radius+player.radius:
                player.bound_until=max(player.bound_until,self.elapsed+BIND_DURATION)
                self._emit('player_bound',duration=BIND_DURATION)
            else:remaining.append(p)
        self.projectiles=remaining

    def _resolve_ground(self,player):
        remaining=[]
        for m in self.marks:
            if self.elapsed < m.track_until:
                decoy = getattr(self, 'decoy', None)
                target = decoy if m.tracking_decoy and decoy and decoy.active else player
                if self._valid_ground(target.x, target.y):
                    m.x, m.y = target.x, target.y
            if m.impact_at>self.elapsed:
                remaining.append(m);continue
            if self._valid_ground(m.x,m.y):
                self._emit('ground_impact',kind=m.kind,cast_id=m.cast_id,radius=m.radius,at=(round(m.x,2),round(m.y,2)))
                decoy = getattr(self, 'decoy', None)
                if decoy and decoy.active and hypot(decoy.x-m.x,decoy.y-m.y)<=m.radius+decoy.radius:
                    decoy.take_hit()
                if hypot(player.x-m.x,player.y-m.y)<=m.radius+player.radius:
                    n=self.cast_hit_count.get(m.cast_id,0)
                    if m.kind=='lightning' or n<3:
                        self.cast_hit_count[m.cast_id]=n+1
                        self._harm(player,True,m.attack_factor)
        self.marks=remaining

    def _tick(self,dt,player):
        self.elapsed+=dt;self.phase_elapsed+=dt
        if self.dead:return
        if self.phase==1:
            if self.elapsed>=self.next_core_at:
                self.next_core_at+=CORE_PERIOD
                self.core_exposed=True;self.core_hp=self.max_core_hp;self.core_broken_in_window=False
                self.core_close_at=self.elapsed+CORE_WINDOW
                self._emit('core_open',window=CORE_WINDOW,core_hp=self.max_core_hp)
            if self.core_exposed and self.elapsed>=self.core_close_at:
                self.core_exposed=False;self._emit('core_closed')
            if self.elapsed>=self.next_cast_at and self.elapsed>=self.stagger_until:
                skill=PHASE_ONE_ORDER[self.cast_pointer%len(PHASE_ONE_ORDER)]
                self.cast_pointer+=1
                if skill=='binding_strike' and self.core_exposed:
                    self._emit('skill_skipped_core_open',skill=skill)
                else:self.cast(skill,player)
                self.next_cast_at=self.elapsed+1.65
        elif self.phase==2 and not self.ultimate_started:
            if self.phase2_ready_at is not None and self.elapsed>=self.phase2_ready_at:
                self.phase2_ready_at=None
                self.phase2_countdown_left=PHASE_TWO_TIMER
                self._emit('phase2_timer_start',seconds=PHASE_TWO_TIMER)
            if self.phase2_ready_at is None:
                self.phase2_countdown_left=max(0.,self.phase2_countdown_left-dt)
                if self.phase2_countdown_left<=0:
                    self.ultimate_started=True
                    self.projectiles.clear();self.marks.clear();self.scheduled.clear()
                    player.bound_until=float('inf')
                    self.ultimate_impact_at=self.elapsed+2.2
                    self._emit('ultimate_start',skill='ultimate_slash',force_bind=True,unavoidable=True)
                elif self.elapsed>=self.next_combo_at:
                    pair=self.choose_pair()
                    if pair:
                        self.last_pair=pair
                        self._emit('combo_begin',skills=pair,parallel=True)
                        for skill in pair:self.cast(skill,player)
                    self.next_combo_at=self.elapsed+1.95
        if self.ultimate_started and self.ultimate_impact_at is not None and self.elapsed>=self.ultimate_impact_at:
            self.ultimate_impact_at=None
            player.hp=0;player.forced_defeat=True
            self._emit('ultimate_full_arena_slash',player_defeated=True)
        self._run_scheduled(player)
        self._move_projectiles(dt,player)
        self._resolve_ground(player)
        if self.elapsed>=player.equipment_suppressed_until:player.armor_numeric_active=True

    def advance(self,dt,player):
        """Advance with swept collision substeps to prevent attack tunnelling."""
        self.events=[]
        if dt<0:raise ValueError('dt must be nonnegative')
        remaining=float(dt)
        while remaining>1e-9:
            sub=min(.03,remaining)
            self._tick(sub,player)
            remaining-=sub
        return list(self.events)
