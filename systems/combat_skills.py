"""V9.8.60 user-approved active skill logic; headless, data-driven.

World coordinates; no NPC damage. Enemy integration uses scene.enemies or a
future enemy_system.enemies collection. Does not silently create enemies.
"""
import math
import random
from systems.character_progression import CharacterProgression, calculate
from systems.skill_tree import all_skills, level_of, skill_value, passive_value
from systems.skill_animation_timeline import MELEE_TIMELINES, RANGED_TIMELINES, BALANCED_TIMELINES
from systems.burst_alignment import burst_muzzle, burst_direction
from systems.enemy_collision import first_block, first_rect_fraction


CLASS_SHORTCUTS = {
    'melee_mage': {'z': 'melee_empowered_slash', 'x': 'melee_mana_fortify',
                   'v': 'melee_defense_conversion', 'b': 'melee_last_stand', 'g': 'guardian_slash'},
    'ranged_mage': {'z': 'ranged_meteor', 'x': 'ranged_mana_shield',
                    'v': 'ranged_explosive_bolt', 'g': 'guardian_lightning'},
    'balanced_mage': {'z': 'balanced_arrow', 'x': 'balanced_burst',
                      'v': 'balanced_form', 'g': 'guardian_binding'},
}


def mitigation(raw, defense):
    return max(0.0,float(raw))*100/(100+max(0.0,float(defense)))


def target_position(t):
    if isinstance(t,dict):
        if 'position' in t:return tuple(t['position'])
        if 'x' in t and 'y' in t:return (t['x'],t['y'])
        if 'rect' in t:return (t['rect'].centerx,t['rect'].centery)
    if hasattr(t,'rect'):return tuple(t.rect.center)
    if hasattr(t,'position'):return (t.position.x,t.position.y)
    return None


def target_radius(t):
    r=t.get('radius') if isinstance(t,dict) else getattr(t,'radius',None)
    if r is not None:return max(0.0,float(r))
    rect=t.get('rect') if isinstance(t,dict) else getattr(t,'rect',None)
    if rect is not None:return max(rect.width,rect.height)/2
    return 15.


def attack_point(target, origin):
    body = getattr(target, 'hurtbox', None)
    if body is None:
        return target_position(target), target_radius(target)
    return (max(body.left, min(origin[0], body.right)),
            max(body.top, min(origin[1], body.bottom))), 0


def target_stat(t,name):
    if isinstance(t,dict):return float(t.get(name,0))
    return float(getattr(t,name,0))


def valid_target(t):
    if isinstance(t,dict):
        return ('hp' in t or 'health' in t) and (t.get('hp',t.get('health',0))>0)
    return (getattr(t,'hp',getattr(t,'health',0))>0)


def deal_hp(t,amount):
    field='hp' if (('hp' in t) if isinstance(t,dict) else hasattr(t,'hp')) else 'health'
    previous=(t[field] if isinstance(t,dict) else getattr(t,field))
    dealt=min(max(0.0,previous),max(0.0,amount))
    if isinstance(t,dict):t[field]=max(0,previous-dealt)
    else:setattr(t,field,max(0,previous-dealt))
    return dealt


def squared_distance_line(point, a, b):
    vx=b[0]-a[0];vy=b[1]-a[1]
    denominator=vx*vx+vy*vy
    frac=0 if not denominator else max(0,min(1,((point[0]-a[0])*vx+(point[1]-a[1])*vy)/denominator))
    x=a[0]+frac*vx;y=a[1]+frac*vy
    return (point[0]-x)**2+(point[1]-y)**2


def hit_slash(point, center, direction, rng, arc, radius):
    vx=point[0]-center[0];vy=point[1]-center[1]
    dist=math.hypot(vx,vy)
    if dist>rng+radius:return False
    if dist<=radius:return True
    dot=(vx*direction[0]+vy*direction[1])/max(1e-8,dist)
    return dot>=math.cos(math.radians(arc)/2)


def world_collision_end(a,b,obstacles,preserve_clear_range=False,channel='projectile'):
    """Clip the player's spell ray against the same terrain policy as enemies.

    The historic 0.002 fraction margin is retained for authored spell effects.
    The burst's unobstructed full range is preserved, as in V9.8.89.
    """
    best=first_block(a,b,obstacles,channel)
    if best is None: best=1.0
    if not (preserve_clear_range and best>=1.0-1e-9):
        best=max(0,best-0.002)
    return (a[0]+best*(b[0]-a[0]),a[1]+best*(b[1]-a[1]))


class CombatSkills:
    def __init__(self, progress=None):
        self.progress=progress or CharacterProgression()
        self.skills=all_skills()
        self.cooldowns={}
        self.effects=[]
        self.weapon_marks = {}
        self.pending=[]
        self.burns = {}
        self.visual_actions=[]  # render-only artwork uses the same timeline as pending gameplay events
        self.buffs={}
        self.shield=0.0
        self.equipment_suppressed = False
        self.combo=0
        self.spirit=0.0
        # HUD visual value deliberately lags real gameplay value without
        # changing attack strength, Combo, or skill availability.
        self.spirit_display=0.0
        self.spirit_fx_clock=0.0
        self.spirit_gain_pulse=0.0
        self.spirit_spent_pulse=0.0
        self.spirit_decay_fx_cooldown=0.0
        self.combo_remaining=0.0
        self.out_of_combo_decay=0.0
        self.regen_clock=0.0
        self.action_lock=0.0
        self.in_combat=0.0
        self.adversity_drain_clock = 0.0
        self.form='ranged'
        self.notice=''
        self.notice_time=0.0
        self.rng=random.Random()
        self.position=(0.,0.)
        self.direction=(0.,1.)
        self.targets=[]
        self.obstacles=[]
        self._stats_cache=None
        self._stats_age=1.0
        self._balanced_drive_fx_clock=0.0
        self._last_balanced_position=None

    def refresh(self):
        previous = self._stats_cache
        self._stats_cache = self.progress.snapshot()
        if (previous is not None and level_of(self._stats_cache['player'], 'mental_strength')
                > level_of(previous['player'], 'mental_strength')):
            self.visual_actions.append({'sid': 'mental_strength', 'elapsed': 0.0,
                                        'duration': .7})
        self._stats_age=0.0
        return self._stats_cache

    @property
    def snapshot(self):
        if self._stats_cache is None:return self.refresh()
        return self._stats_cache

    def level(self,sid):
        return level_of(self.snapshot['player'],sid)

    def shortcuts(self):
        class_id = self.snapshot['player']['class_id']
        keys = {'q': 'magic_bolt', **CLASS_SHORTCUTS.get(class_id, {})}
        if class_id == 'balanced_mage' and self.form == 'melee':
            keys['z'] = 'balanced_slash'
        return keys

    def val(self,sid,key):
        return skill_value(self.skills[sid],self.level(sid),key)

    def stats(self):
        if self.equipment_suppressed:
            from systems.character_progression import calculate

            base = calculate(self.snapshot['player'], include_equipment=False)
        else:
            base = dict(self.snapshot['stats'])
        if 'melee_mana_fortify' in self.buffs:
            pct=self.buffs['melee_mana_fortify']['defense_pct']
            for key in ('physical_defense','magic_defense'):base[key]*=1+pct
        if self._adversity_edge_active():
            for key in ('physical_defense', 'magic_defense'):
                base[key] *= 1.25
        player = self.snapshot['player']
        if base.get('last_guard') and 0 < player['hp'] <= base['max_hp'] / 2:
            for key in ('physical_defense', 'magic_defense'):
                base[key] *= 1.1
        if 'melee_defense_conversion' in self.buffs:
            pct=self.buffs['melee_defense_conversion']['convert_pct']; rate=1.2
            for df,attack in (('physical_defense','physical_attack'),('magic_defense','magic_attack')):
                loss=base[df]*pct
                base[df]-=loss
                base[attack]+=loss*rate
        if 'melee_last_stand' in self.buffs:
            atk=self.buffs['melee_last_stand']['attack_pct']
            defense=self.buffs['melee_last_stand']['defense_pct']
            for k in ('physical_attack','magic_attack'):base[k]*=1+atk
            for k in ('physical_defense','magic_defense'):base[k]*=1+defense
        return base

    def _adversity_edge_active(self):
        return (
            self.in_combat > 0 and not self.equipment_suppressed
            and self.snapshot['player']['class_id'] == 'melee_mage'
            and self.snapshot['player']['hp'] > 0
            and self.snapshot['stats'].get('adversity_edge', 0) > 0
        )

    def _update_adversity_edge(self, dt):
        if not self._adversity_edge_active():
            self.adversity_drain_clock = 0.0
            return

        elapsed = self.adversity_drain_clock + min(dt, self.in_combat)
        ticks = math.floor(elapsed + 1e-9)
        self.adversity_drain_clock = max(0.0, elapsed - ticks)
        if not ticks:
            return

        player = self.progress.reload()
        floor = player['max_hp'] / 5
        if player['hp'] > floor:
            player['hp'] = max(floor, player['hp'] - player['max_hp'] * ticks / 10)
            self.progress.save()
            self.refresh()

    def speed_multiplier(self):
        stats = self.stats()
        out = 1 + stats.get('movement_bonus', 0)
        if not self.in_combat and stats.get('trail_stride'):
            out += .08
        if self.snapshot['player']['class_id']=='balanced_mage' and self.in_combat>0:
            out+=self.val('balanced_drive','combat_move_pct')
        return min(1.40, out)

    def enter_combat(self, duration):
        self.in_combat = max(duration, self.in_combat)

    def cast_speed_multiplier(self):
        if self.in_combat > 0 and self.stats().get('lantern_stride'):
            return 1.22
        return 1.0

    def _say(self,msg):
        self.notice=msg;self.notice_time=2.0
        return False

    def _can(self,sid):
        skill=self.skills.get(sid)
        if not skill or skill['scope'] not in ('all',self.snapshot['player']['class_id']):
            return self._say('此職業不能使用這個技能')
        if skill.get('skill_book') and (
                self.snapshot['player'].get('level', 1) < 30 or not self.level(sid)):
            return self._say('30 級研讀守門人技能書後解鎖')
        if self.level(sid) == 0:
            if skill['scope'] == 'all':
                return self._say('完成「古代魔法調查」後解鎖')
            if not self.snapshot['player'].get('skill_quest_flags', {}).get('beginner_complete'):
                return self._say('先完成「古代魔法調查」，再找奧斯卡老師考核')
            return self._say('到魔法教室完成奧斯卡老師的職業突破考核')
        if skill['kind']=='passive':return self._say('被動技能不需施放')
        if self.cooldowns.get(sid,0)>0:return self._say('技能冷卻中')
        if self.action_lock>1e-8:return self._say('正在施放上一個技能')
        if sid in ('balanced_arrow','balanced_burst') and self.form!='ranged':
            return self._say('請先切換至遠程型態')
        if sid=='balanced_slash' and self.form!='melee':
            return self._say('請先切換至近戰型態')
        if sid=='balanced_burst' and self.combo<self.val(sid,'min_combo'):
            return self._say('連擊數不足，無法施放魔力爆發')
        if sid=='melee_last_stand':
            p=self.snapshot['player'];hp=p.get('hp',0);mx=max(1,p.get('max_hp',1))
            if hp/mx>self.val(sid,'hp_threshold'):return self._say('絕地反擊需要 HP 在 20% 以下')
        if self.snapshot['player'].get('mp',0)<self.val(sid,'mp'):
            return self._say('MP 不足')
        return True

    def _pay_mp(self,sid):
        cost=self.val(sid,'mp')
        if cost<=0:return
        d=self.progress.reload();d['mp']=max(0,d['mp']-cost);self.progress.save()
        self.refresh()

    def cast(self,sid,aim=None,position=None,obstacles=None,targets=None):
        if position is not None:self.position=tuple(position)
        if obstacles is not None:self.obstacles=obstacles
        if targets is not None:self.targets=targets
        self.refresh()
        if not self._can(sid):return False
        center=self.position
        if aim is None:direction=self.direction
        else:direction=(aim[0]-center[0],aim[1]-center[1])
        if math.hypot(*direction) <= .001:
            direction = self.direction
        direction = burst_direction(direction)
        self.direction=direction
        skill=self.skills[sid];kind=skill['kind']
        if sid != 'balanced_form' and (kind != 'buff' or sid in MELEE_TIMELINES or sid in RANGED_TIMELINES):
            self.enter_combat(4.0)
        cast_speed = self.cast_speed_multiplier()
        self._pay_mp(sid)
        self.cooldowns[sid]=self.val(sid,'cooldown')
        if sid == 'magic_bolt' and self.snapshot['player']['class_id'] != 'ranged_mage':
            self.visual_actions.append({'sid': 'magic_bolt_cast', 'elapsed': 0.0,
                                        'pos': center, 'anchor': 'player',
                                        'direction': direction, 'duration': .38 / cast_speed})
        if (sid=='magic_bolt' and self.snapshot['player']['class_id']=='ranged_mage'
                and self.level('ranged_arcane_power')>0):
            self.visual_actions.append({'sid':'ranged_arcane_power','elapsed':0.,
                                        'pos':center,'anchor':'player','duration':.55})
        if (sid in ('magic_bolt', 'ranged_explosive_bolt')
                and self.snapshot['player']['class_id'] == 'ranged_mage'):
            self.visual_actions.append({'sid':'ranged_staff_cast','elapsed':0.,
                'pos':center,'anchor':'player','direction':direction,'duration':.26 / cast_speed})
        if sid=='balanced_form':
            self.form='melee' if self.form=='ranged' else 'ranged'
            self.notice='已切換至'+('近戰' if self.form=='melee' else '遠程')+'型態'
            self.notice_time=1.5
            # Gameplay changes form immediately as before; the complete
            # artist-authored weapon assembly plays independently for 0.42s.
            self.visual_actions.append({'sid':'balanced_form_to_'+self.form,
                'elapsed':0.,'pos':center,'anchor':'player','direction':direction,
                'duration':.42 / cast_speed})
            return True
        if sid in BALANCED_TIMELINES:
            spec=BALANCED_TIMELINES[sid]
            haste=(1+passive_value(self.snapshot['player'],'balanced_haste','action_speed_pct')
                   if sid=='balanced_slash' and self.form=='melee' else 1.0)
            haste *= cast_speed
            visual_duration=spec.seconds/haste
            # An action may finish earlier than its release FX; do not extend
            # the user's original 0.35s burst charge to 0.525s unnecessarily.
            recovery=(self.val(sid,'action_time')/haste
                      if sid in ('balanced_burst','balanced_slash') else .30 / cast_speed)
            self.action_lock=max(self.action_lock,recovery)
            if sid=='balanced_burst':
                # Strict user-approved cast cost: both reset immediately on
                # successful cast. Spirit is snapshotted for the damage ray.
                spirit_snapshot=self.spirit
                self.combo=0;self.spirit=0.;self.combo_remaining=0.
                if spirit_snapshot>0:
                    self.spirit_display=max(self.spirit_display,spirit_snapshot)
                    self.spirit_spent_pulse=.55
                    self.visual_actions.append({'sid':'balanced_spirit_spend',
                        'elapsed':0.,'pos':center,'anchor':'player',
                        'direction':direction,'duration':.44})
            else:spirit_snapshot=self.spirit
            self.pending.append({'sid':sid,'center':center,'direction':direction,
                'charge':spec.event_time/haste,'timeline_frame':spec.event_frame,
                'damage_spirit':spirit_snapshot})
            self.visual_actions.append({'sid':sid,'elapsed':0.,'pos':center,
                'anchor':'player','direction':direction,'duration':visual_duration})
            if sid=='balanced_slash' and self.level('balanced_haste'):
                self.visual_actions.append({'sid':'balanced_haste','elapsed':0.,
                    'pos':center,'anchor':'player','direction':direction,
                    'duration':min(.35,visual_duration)})
            return True
        # V9.8.64: a keyframe in the authored 12-frame sheet owns the gameplay
        # event.  Resource cost and cooldown are committed on cast, but the
        # buff/damage is NOT applied until its matching visible animation frame.
        # One pending record is removed on trigger, so a target can only be
        # damaged once by this swing and a buff cannot apply twice.
        timeline=MELEE_TIMELINES.get(sid) or RANGED_TIMELINES.get(sid)
        if timeline:
            self.action_lock=max(self.action_lock,timeline.seconds / cast_speed)
            fire={
                'sid':sid,'center':center,'direction':direction,
                'charge':timeline.event_time / cast_speed,'timeline_frame':timeline.event_frame,
                'damage_spirit':self.spirit,
                'buff_on_hit':kind=='buff',
            }
            if sid=='ranged_meteor':
                distance = self.val(sid,'range')
                target = (center[0]+direction[0]*distance, center[1]+direction[1]*distance)
                fire['target_point']=world_collision_end(center,target,self.obstacles,preserve_clear_range=True,channel='los')
                self.visual_actions.append({'sid':sid,'elapsed':0.,'pos':fire['target_point'],
                                            'anchor':'world', 'direction':direction, 'duration':timeline.seconds / cast_speed})
                # A distinct authored star glyph begins at the real staff tip;
                # target meteors remain vertical and centered on the aimed spot.
                self.visual_actions.append({'sid':'ranged_staff_cast','elapsed':0.,
                                            'pos':center,'anchor':'player',
                                            'direction':direction,'duration':.65 / cast_speed})
                if self.level('ranged_arcane_power')>0:
                    self.visual_actions.append({'sid':'ranged_arcane_power','elapsed':0.,
                                                'pos':center,'anchor':'player','duration':.55})
            elif sid in MELEE_TIMELINES:
                self.visual_actions.append({'sid':sid,'elapsed':0.,'pos':center,
                    'anchor':'player','direction':direction,'duration':timeline.seconds / cast_speed})
            elif sid=='ranged_mana_shield':
                self.visual_actions.append({'sid':sid,'elapsed':0.,'pos':center,'anchor':'player',
                                            'direction':direction,'duration':timeline.seconds / cast_speed})
                self.visual_actions.append({'sid':'ranged_staff_cast','elapsed':0.,
                                            'pos':center,'anchor':'player',
                                            'direction':direction,'duration':.26 / cast_speed})
            self.pending.append(fire)
            return True
        if kind=='buff':
            self._apply_buff(sid,center)
            return True
        haste=1.0
        if self.form=='melee' and sid=='balanced_slash':
            haste=1+passive_value(self.snapshot['player'],'balanced_haste','action_speed_pct')
        wait=self.val(sid,'action_time')/(haste * cast_speed) if 'action_time' in skill['effect'] else 0
        # Never spam a zero-cooldown attack; animation lock is separate.
        self.action_lock=max(self.action_lock,wait)
        fire={'sid':sid,'center':center,'direction':direction,'charge':wait,
              'damage_spirit':self.spirit}
        if kind == 'aoe' and aim is not None:
            distance=min(math.dist(center,aim),self.val(sid,'range'))
            fire['target_point']=world_collision_end(center,(center[0]+direction[0]*distance,center[1]+direction[1]*distance),self.obstacles)
        if sid=='balanced_burst':
            self.combo=0;self.spirit=0;self.combo_remaining=0
        self.pending.append(fire)
        if wait==0:self._resolve_pending(0)
        return True

    def _apply_buff(self,sid,center):
        """Apply a successful defensive action once at its artwork keyframe."""
        skill=self.skills[sid]
        buff={'remaining':self.val(sid,'duration')}
        for field in ('defense_pct','attack_pct','convert_pct'):
            if field in skill['effect']:buff[field]=self.val(sid,field)
        if sid=='melee_last_stand':
            p=self.snapshot['player'];lost=max(0,p['max_hp']-p['hp'])
            self.shield+=lost*self.val(sid,'shield_lost_hp')
        if sid=='ranged_mana_shield':
            self.shield=max(self.shield,self.snapshot['stats']['max_mp']*self.val(sid,'shield_max_mp'))
            self.visual_actions=[a for a in self.visual_actions if a['sid']!='ranged_mana_shield_sustain']
            self.visual_actions.append({'sid':'ranged_mana_shield_sustain',
                'elapsed':0.,'pos':self.position,'anchor':'player',
                'duration':self.val(sid,'duration')})
        self.buffs[sid]=buff
        if sid not in MELEE_TIMELINES and sid not in RANGED_TIMELINES:
            self.effects.append({'kind':'buff','sid':sid,'pos':center,'remaining':.5,'color':(98,183,250)})

    def _deal(self,t,sid,spirit_at_cast=0):
        s=self.stats();skill=self.skills[sid]
        kind=skill['kind']
        curse_multiplier = 1.20 if self.snapshot.get('lantern_wolf_curse') else 1.0
        a = s['physical_attack'] * curse_multiplier
        m = s['magic_attack'] * curse_multiplier
        if sid == 'balanced_burst':
            spirit_bonus = spirit_at_cast * self.val(sid, 'spirit_damage_per_point')
            damage = m * self.val(sid, 'damage') * (1 + spirit_bonus)
            receive_true = getattr(t, 'receive_true_damage', None)
            return receive_true(damage) if receive_true else deal_hp(t, damage)
        if kind=='melee_mixed':
            physical=a*self.val(sid,'physical');magic=m*self.val(sid,'magic')
        elif kind=='melee_physical':physical=a*self.val(sid,'damage');magic=0
        else:
            physical=0;magic=m*self.val(sid,'damage')
        if sid == 'magic_bolt':
            magic *= 1 + s.get('magic_bolt_bonus_pct', 0) / 100
        if self.rng.random() < s['crit_rate']/100:
            physical *= s['crit_damage']/100
            magic *= s['crit_damage']/100
        receive = getattr(t, 'receive_combat_damage', None)
        if receive:
            dealt = receive(physical, magic)
        else:
            value = (mitigation(physical, target_stat(t, 'physical_defense'))
                     + mitigation(magic, target_stat(t, 'magic_defense')))
            dealt = deal_hp(t, value)
        if dealt > 0 and valid_target(t):
            if sid == 'guardian_binding' and hasattr(t, 'slow_until'):
                t.slow_until = max(t.slow_until, t.animation_clock + 2.0)
            if sid == 'ranged_explosive_bolt':
                self.burns[id(t)] = {'target': t, 'ticks': 3, 'until_tick': 1.0,
                                     'damage': m * self.val(sid, 'burn_damage')}
            self._apply_weapon_mark(t, sid, m, receive, s)
        if sid=='balanced_slash' and dealt>0:
            pct=passive_value(self.snapshot['player'],'balanced_lifesteal','lifesteal')
            if pct:
                d=self.progress.reload()
                previous_hp=d['hp']
                d['hp']=min(d['max_hp'],previous_hp+dealt*pct)
                actual_heal=d['hp']-previous_hp
                if actual_heal>0:
                    self.progress.save();self.refresh()
                    # Passive proc is shown ONLY when HP genuinely increases.
                    self.visual_actions.append({'sid':'balanced_lifesteal','elapsed':0.,
                        'pos':self.position,'anchor':'player','direction':self.direction,
                        'duration':.42})
        return dealt

    def _apply_weapon_mark(self, target, skill, magic, receive, stats):
        key = id(target)
        mark = self.weapon_marks.get(key)
        school = self.snapshot['player']['class_id']
        mark_type = None
        if school == 'ranged_mage' and stats.get('star_seed'):
            mark_type = 'star_seed'
        elif school == 'balanced_mage' and stats.get('alternating_resonance'):
            if skill in ('balanced_arrow', 'balanced_slash'):
                mark_type = 'alternating_resonance'
        if mark_type is None:
            return
        if (mark and mark['type'] == mark_type
                and (mark_type == 'star_seed' or mark['skill'] != skill)):
            self.weapon_marks.pop(key)
            vulnerable = key in self.burns or (
                getattr(target, 'slow_until', 0) > getattr(target, 'animation_clock', 0))
            multiplier = .45
            if mark_type == 'star_seed':
                multiplier = .55 if vulnerable else .35
            bonus = magic * multiplier
            if receive:
                receive(0, bonus)
            else:
                deal_hp(target, mitigation(bonus, target_stat(target, 'magic_defense')))
            self.effects.append({'kind':'weapon_proc', 'sid':mark_type,
                                 'pos':target_position(target), 'remaining':.4})
        else:
            self.weapon_marks[key] = {'target':target, 'type':mark_type, 'skill':skill, 'remaining':5.0}

    def _update_burns(self, dt):
        for key, burn in tuple(self.burns.items()):
            target = burn['target']
            if not valid_target(target):
                del self.burns[key]
                continue
            burn['until_tick'] -= dt
            if burn['until_tick'] > 1e-8:
                continue
            burn['until_tick'] += 1.0
            burn['ticks'] -= 1
            receive = getattr(target, 'receive_combat_damage', None)
            damage = burn['damage']
            if receive:
                receive(0, damage)
            else:
                deal_hp(target, mitigation(damage, target_stat(target, 'magic_defense')))
            self.effects.append({'kind': 'burn_tick', 'pos': target_position(target),
                                 'remaining': .35})
            if not burn['ticks'] or not valid_target(target):
                del self.burns[key]

    def _on_attack_hit(self,sid):
        if sid=='balanced_burst':return
        if self.snapshot['player']['class_id']=='balanced_mage':
            if self.combo_remaining<=0:self.combo=0
            self.combo+=1
            self.combo_remaining=2.5
            previous_spirit=self.spirit
            self.spirit=min(50,self.spirit+self.val('balanced_spirit','spirit_on_hit'))
            if self.spirit>previous_spirit:
                self.spirit_gain_pulse=.48
                self.visual_actions.append({'sid':'balanced_spirit_gain','elapsed':0.,
                    'pos':self.position,'anchor':'player','direction':self.direction,
                    'duration':.32})
        self.enter_combat(5.0)

    def _resolve_pending(self,dt):
        for spell in list(self.pending):
            spell['charge']-=dt
            if spell['charge']>1e-8:continue
            self.pending.remove(spell)
            sid=spell['sid'];skill=self.skills[sid];kind=skill['kind']
            if spell.get('buff_on_hit'):
                self._apply_buff(sid,self.position)
                continue
            # A melee actor may move during wind-up; check reach from the
            # current visible character position at the actual impact frame.
            center=(self.position if sid in MELEE_TIMELINES or sid=='balanced_slash'
                    else spell['center'])
            d=spell['direction']
            # Magic Burst now begins at the EXACT portal/core position in
            # its rendered action actor. Collision and art use the same world
            # source, including the shift above the small foot hitbox.
            if sid=='balanced_burst':
                center=burst_muzzle(center,d)
            elif sid=='magic_bolt':
                center=(center[0], center[1]-20)
            reach=self.val(sid,'range')
            end=(center[0]+d[0]*reach,center[1]+d[1]*reach)
            # Burst preserves the complete skill reach when no solid
            # obstacle intersects the ray. Other skills keep their previous
            # 0.002 safety margin behavior unchanged.
            end=world_collision_end(center,end,self.obstacles,
                   preserve_clear_range=(sid=='balanced_burst'),
                   channel=('beam' if kind=='pierce' else 'projectile'))
            if kind in ('projectile','pierce'):
                self.effects.append({'kind':'projectile' if kind=='projectile' else 'beam',
                    'sid':sid,'start':center,'end':end,'position':center,'direction':d,
                    'speed':self.val(sid,'speed') if kind=='projectile' else 0,
                    'remaining':2.0 if kind=='projectile' else .3,'elapsed':0.0,'hits':set(),
                    'width':self.val(sid,'width') if kind=='pierce' else 14,
                    'damage_spirit':spell['damage_spirit']})
                if kind=='pierce':
                    hits=False
                    for t in self.targets:
                        pos=target_position(t)
                        if not valid_target(t) or pos is None:continue
                        body=getattr(t,'hurtbox',None)
                        if body is not None:
                            half_width=self.val(sid,'width')/2
                            if first_rect_fraction(center,end,body,
                                                   abs(d[1])*half_width,
                                                   abs(d[0])*half_width) is not None:
                                self._deal(t,sid,spell['damage_spirit'])
                            continue
                        # A clamped point-to-segment distance alone creates a
                        # round end cap: targets up to width/2 BEYOND 650px
                        # would take damage even though the beam ends at 650.
                        # Enforce the actual longitudinal attack interval.
                        bx=end[0]-center[0];by=end[1]-center[1]
                        segment=math.hypot(bx,by)
                        if segment<1e-8:continue
                        forward=((pos[0]-center[0])*bx+(pos[1]-center[1])*by)/segment
                        if forward<0 or forward>segment:continue
                        if squared_distance_line(pos,center,end)<=((self.val(sid,'width')/2)+target_radius(t))**2:
                            if self._deal(t,sid,spell['damage_spirit'])>0:hits=True
                    # Burst never generates combo; spent at cast time.
            elif kind=='aoe':
                center_hit=(center[0]+d[0]*min(reach,250),center[1]+d[1]*min(reach,250))
                # If an explicit aim point is used it is the target location, clipped to range.
                if 'target_point' in spell:
                    center_hit = spell['target_point']
                else:
                    center_hit = world_collision_end(center,center_hit,self.obstacles,channel='los')
                # V9.8.94: ranged_meteor's complete four-facing source atlas
                # already shows the impact on its timeline damage frame.
                if sid not in RANGED_TIMELINES:
                    self.effects.append({'kind':'aoe','pos':center_hit,'radius':self.val(sid,'radius'),
                                         'remaining':.55,'sid':sid,'direction':d})
                hits=False
                for t in self.targets:
                    pos,radius=attack_point(t,center_hit)
                    if not valid_target(t) or pos is None:continue
                    if math.dist(pos,center_hit)<=self.val(sid,'radius')+radius:
                        from systems.enemy_collision import line_clear
                        if line_clear(center_hit,pos,self.obstacles,'aoe'):
                            if self._deal(t,sid)>0:hits=True
                if hits:self._on_attack_hit(sid)
            elif kind.startswith('melee'):
                if sid not in MELEE_TIMELINES and sid not in RANGED_TIMELINES and sid not in BALANCED_TIMELINES:
                    self.effects.append({'kind':'slash','pos':center,'direction':d,
                                         'remaining':.25,'sid':sid,'range':reach,'arc':self.val(sid,'arc_degrees')})
                hits=False
                for t in self.targets:
                    pos,radius=attack_point(t,center)
                    if (valid_target(t) and pos is not None
                            and hit_slash(pos,center,d,reach,self.val(sid,'arc_degrees'),radius)
                            and math.dist(world_collision_end(center,pos,self.obstacles,channel='melee'),pos)<=1.5):
                        if self._deal(t, sid) > 0:
                            hits = True
                            if sid == 'balanced_slash':
                                self.add_directional_burst('balanced_slash_contact',
                                    (pos[0], pos[1] - 18), d, .22, 60)
                if hits:self._on_attack_hit(sid)

    def update(self,dt,position=None,obstacles=None,targets=None):
        dt=max(0,min(float(dt),.1))
        self._update_burns(dt)
        for key, mark in tuple(self.weapon_marks.items()):
            mark['remaining'] -= dt
            if mark['remaining'] <= 0 or not valid_target(mark['target']):
                del self.weapon_marks[key]
        self.spirit_fx_clock+=dt
        self.spirit_gain_pulse=max(0.,self.spirit_gain_pulse-dt)
        self.spirit_spent_pulse=max(0.,self.spirit_spent_pulse-dt)
        self.spirit_decay_fx_cooldown=max(0.,self.spirit_decay_fx_cooldown-dt)
        old_position=self._last_balanced_position
        if position is not None:self.position=tuple(position)
        self._last_balanced_position=self.position
        if obstacles is not None:self.obstacles=obstacles
        if targets is not None:self.targets=targets
        self._balanced_drive_fx_clock=max(0.,self._balanced_drive_fx_clock-dt)
        if (old_position is not None and self._balanced_drive_fx_clock<=0
                and math.dist(old_position,self.position)>2
                and self.snapshot['player']['class_id']=='balanced_mage'
                and self.in_combat>0 and self.level('balanced_drive')>0):
            self.visual_actions.append({'sid':'balanced_drive','elapsed':0.,
                'pos':self.position,'anchor':'player','direction':self.direction,
                'duration':.30})
            self._balanced_drive_fx_clock=.45
        self._stats_age+=dt
        if self._stats_age>=.25:self.refresh()
        self.action_lock=max(0,round(self.action_lock-dt,8))
        self._update_adversity_edge(dt)
        self.in_combat=max(0,self.in_combat-dt)
        if not self.in_combat:
            self.adversity_drain_clock = 0.0
        self.notice_time=max(0,self.notice_time-dt)
        for sid in list(self.cooldowns):
            self.cooldowns[sid]=max(0,self.cooldowns[sid]-dt)
        for sid in list(self.buffs):
            self.buffs[sid]['remaining']-=dt
            if self.buffs[sid]['remaining']<=0:
                del self.buffs[sid]
                if sid=='ranged_mana_shield':self.shield=0
        if self.combo_remaining>0:
            self.combo_remaining=max(0,self.combo_remaining-dt)
            if self.combo_remaining<=0:self.combo=0
        elif self.spirit>0:
            before_decay=self.spirit
            self.spirit=max(0,self.spirit-5*dt)
            if (self.spirit<before_decay and self.spirit_decay_fx_cooldown<=0
                    and self.snapshot['player']['class_id']=='balanced_mage'):
                self.visual_actions.append({'sid':'balanced_spirit_decay',
                    'elapsed':0.,'pos':self.position,'anchor':'player',
                    'direction':self.direction,'duration':.4})
                self.spirit_decay_fx_cooldown=1.1
        # Lerp the visible meter only: the real combat.spirit always changes
        # immediately, including complete consumption when Burst is cast.
        self.spirit_display+= (self.spirit-self.spirit_display)*min(1.,dt*8.)
        if abs(self.spirit-self.spirit_display)<.005:
            self.spirit_display=float(self.spirit)
        self.regen_clock+=dt
        if self.regen_clock>=5:
            cycles=int(self.regen_clock//5);self.regen_clock-=5*cycles
            regen=self.stats().get('mana_regen_per_5s',0)*cycles
            if regen:
                data=self.progress.reload()
                before=data['mp']
                data['mp']=min(data['max_mp'],data['mp']+regen)
                self.progress.save();self.refresh()
                if data['mp']>before:
                    self.visual_actions.append({'sid':'mana_recovery_pulse','elapsed':0.,
                        'pos':self.position,'anchor':'player','direction':self.direction,
                        'duration':.52})
                if (data['mp']>before and self.snapshot['player']['class_id']=='ranged_mage'
                        and self.level('ranged_focus')>0):
                    self.visual_actions.append({'sid':'ranged_focus','elapsed':0.,
                                                'pos':self.position,'anchor':'player','duration':.6})
        self._resolve_pending(dt)
        for action in list(self.visual_actions):
            if (action['sid']=='ranged_mana_shield_sustain'
                    and (self.shield<=0 or 'ranged_mana_shield' not in self.buffs)):
                self.visual_actions.remove(action)
                continue
            action['elapsed']+=dt
            spec=RANGED_TIMELINES.get(action['sid'])
            duration=action.get('duration', spec.seconds if spec else .6)
            if action['elapsed']>=duration:
                self.visual_actions.remove(action)
        for fx in list(self.effects):
            fx['remaining']-=dt
            fx['elapsed']=fx.get('elapsed',0.)+dt
            if fx['kind']=='projectile':
                old=fx['position'];d=fx['direction'];dist=fx['speed']*dt
                end=(old[0]+d[0]*dist,old[1]+d[1]*dist)
                full=fx['end']
                if math.dist(fx['start'],end)>=math.dist(fx['start'],full):end=full
                wall = first_block(old, end, self.obstacles, 'projectile', radius=9)
                candidates = []
                for target in self.targets:
                    if not valid_target(target):
                        continue
                    body = getattr(target, 'hurtbox', None)
                    if body is not None:
                        fraction = first_rect_fraction(old, end, body, 9, 9)
                    else:
                        pos = target_position(target)
                        if pos is None or squared_distance_line(pos, old, end) > (target_radius(target)+9)**2:
                            continue
                        dx, dy = end[0]-old[0], end[1]-old[1]
                        length = math.hypot(dx, dy)
                        fraction = 0
                        if length:
                            vx, vy = pos[0]-old[0], pos[1]-old[1]
                            forward = (vx*dx + vy*dy) / length
                            lateral = (vx*dy - vy*dx) / length
                            contact = forward - math.sqrt(max(0, (target_radius(target)+9)**2-lateral**2))
                            fraction = max(0, min(1, contact/length))
                    if fraction is not None and (wall is None or fraction < wall):
                        candidates.append((fraction, target))
                contact = wall
                if candidates:
                    contact, target = min(candidates, key=lambda candidate: candidate[0])
                    if self._deal(target,fx['sid'])>0:self._on_attack_hit(fx['sid'])
                if contact is not None:
                    fx['remaining'] = 0
                    if fx['sid'] == 'ranged_explosive_bolt':
                        impact = (old[0] + (end[0] - old[0]) * contact,
                                  old[1] + (end[1] - old[1]) * contact)
                        self.add_directional_burst('explosive_impact', impact, d, .38, 140)
                fx['position']=end
                if end==full:fx['remaining']=0
            if fx['remaining']<=0:self.effects.remove(fx)

    def add_directional_burst(self, sid, position, direction, duration, size):
        self.effects.append({'kind': 'directional_burst', 'sid': sid, 'pos': tuple(position),
                             'direction': direction, 'elapsed': 0.0, 'remaining': duration,
                             'duration': duration, 'size': size})

    def receive_hit(self,raw_physical=0,raw_magic=0, *, whole_damage=False):
        """Resolve an incoming attack through defense and shields."""
        if raw_physical > 0 or raw_magic > 0:
            self.enter_combat(5.0)
        s=self.stats()
        damage=mitigation(raw_physical,s['physical_defense'])+mitigation(raw_magic,s['magic_defense'])
        if self.snapshot.get('lantern_wolf_curse'):
            damage *= 1.20
        if whole_damage and damage > 0:
            damage = max(1, round(damage))
        charm = self.buffs.get('dusk_charm')
        absorbed = min(charm['shield'], damage) if charm else 0
        if charm:
            charm['shield'] -= absorbed
        used=min(self.shield,damage-absorbed);self.shield-=used
        used += absorbed
        received=damage-used
        if received:
            data=self.progress.reload();data['hp']=max(0,data['hp']-received)
            self.progress.save();self.refresh()
        return {'shield_absorbed':used,'hp_damage':received}
