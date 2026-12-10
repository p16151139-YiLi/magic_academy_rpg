"""V9.9.01 enemy runtime: geometry-driven attacks, safe spawn, AI and death events.

No Boss definitions and no implicit spawns. Academy maps remain safe; future
battle-map authors explicitly add ``enemies`` entries to their map JSON.
Works without SDL so its collision correctness can be unit tested in CI.
"""
from __future__ import annotations
from dataclasses import dataclass, field
import json
from math import atan2, cos, hypot, sin, pi
from pathlib import Path
from typing import Callable

from systems.enemy_collision import (RectF, aoe_reaches, first_block,
    first_rect_fraction, in_cone, line_clear, point_clear, rect_of, swept_move,
    terrain_from, terrain_list)

CONFIG_FILE = Path(__file__).resolve().parents[1] / 'data/enemies/enemy_design_v1.json'
STATS_FILE = Path(__file__).resolve().parents[1] / 'data/enemies/enemy_stats_v1.json'
# Data-driven animation direction uses the same row order as the existing player.
DIRECTIONS = ('down', 'left', 'right', 'up')

# A special move's physical meaning is explicitly declared rather than guessed
# from its Chinese display name. All 18 proposed moves are accounted for.
ATTACK_KINDS = {
    'slime_bump': 'contact',
    'doll_sweep': 'melee',
    'book_arcane_bolt': 'projectile',
    'wisp_dash': 'dash',
    'sentinel_hammer': 'melee',
    'sentinel_pulse': 'pulse',
    'shadow_orb': 'projectile',
    'shadow_mark': 'ground',
    'shadow_blink': 'blink',
    'hound_bite': 'melee',
    'hound_pounce': 'dash',
    'construct_beam': 'beam',
    'construct_pulse': 'pulse',
    'construct_barrier': 'barrier',
    'elite_doll_combo': 'combo',
    'elite_rune_double_dash': 'double_dash',
    'elite_fan_bolts': 'fan',
    'elite_forbidden_seal': 'ground',
}
RANGED_TYPES = {'projectile', 'ground', 'beam', 'fan'}
PHYSICAL_TYPES = {'contact', 'melee', 'dash', 'double_dash', 'combo'}
AREA_TYPES = {'pulse', 'ground'}


@dataclass
class Enemy:
    kind: str
    config: dict
    x: float
    y: float
    level: int
    uid: int
    facing: str = 'down'
    phase: str = 'idle'
    phase_elapsed: float = 0.0
    current_move: dict | None = None
    target_at_cast: tuple | None = None
    aim: tuple = (0.0, 1.0)
    last_dash_aim: tuple = (0.0, 1.0)
    cooldowns: dict = field(default_factory=dict)
    impact_ticks: set = field(default_factory=set)
    barrier_remaining: float = 0.0
    return_point: tuple | None = None
    health: float = 0.0
    dead_recorded: bool = False
    animation_clock: float = 0.0
    walk_distance: float = 0.0
    patrol_goal: tuple | None = None
    patrol_index: int = 0
    patrol_resume_at: float = 0.4
    active_count: int = 0
    hurt_at: float | None = None
    defeated_at: float | None = None
    ruins_ward: str | None = None

    def __post_init__(self):
        if self.return_point is None:
            self.return_point = (self.x, self.y)
        stats = self.config['stats']
        difference = max(0, self.level - self.config['level'][0])
        def scaled(field):
            return max(0.0, float(stats[f'{field}_base']) +
                       float(stats[f'{field}_per_level']) * difference)
        # Per-family stats replace the old uniform HP/attack-by-level shortcut.
        self.max_hp = round(scaled('hp') * 1.22, 2)
        self.health = self.max_hp
        self.physical_attack = round(scaled('physical_attack') * 1.15, 2)
        self.magic_attack = round(scaled('magic_attack') * 1.15, 2)
        self.attack_power = max(self.physical_attack, self.magic_attack)
        self._physical_defense = round(scaled('physical_defense'), 2)
        self._magic_defense = round(scaled('magic_defense'), 2)
        self.exp_reward = max(1, int(round(scaled('exp'))))
        self.slow_until = 0.0
        self.speed = float(self.config['speed']) * float(stats.get('combat_speed_multiplier',1.0))
        self.radius = min(self.config['hitbox']) / 2

    def power_for(self, damage_type):
        return self.physical_attack if damage_type == 'physical' else self.magic_attack

    @property
    def hp(self): return self.health

    @hp.setter
    def hp(self, value):
        # Player CombatSkills writes to .hp; the NPC shield still needs to have
        # a real effect, handled through its dynamic defense properties below.
        previous = self.health
        self.health = max(0.0, float(value))
        if self.health < previous:
            if self.health > 0:
                self.hurt_at = self.animation_clock
            else:
                self.defeated_at = self.animation_clock
        if self.health <= 0:
            self.phase = 'dead'
            self.current_move = None

    @property
    def physical_defense(self):
        return self._physical_defense + (60.0 if self.barrier_remaining > 0 else 0.0)

    @property
    def magic_defense(self):
        return self._magic_defense + (60.0 if self.barrier_remaining > 0 else 0.0)

    @property
    def rect(self):
        w, h = self.config['hitbox']
        return RectF(self.x - w/2, self.y - h/2, w, h)

    @property
    def hurtbox(self):
        x, y, width, height = self.config['body_bounds']
        return RectF(self.x + x, self.rect.bottom + y, width, height)

    @property
    def position(self): return (self.x, self.y)

    @property
    def alive(self): return self.hp > 0

    def set_pos(self, pos): self.x, self.y = map(float, pos)

    def face(self, vector):
        dx, dy = vector
        if abs(dx) + abs(dy) < 1e-8: return
        self.facing = ('right' if dx > 0 else 'left') if abs(dx) >= abs(dy) else ('down' if dy > 0 else 'up')


@dataclass
class EnemyProjectile:
    owner_uid: int
    x: float
    y: float
    dx: float
    dy: float
    speed: float
    max_distance: float
    damage: float
    radius: float = 7.0
    traveled: float = 0.0
    finished: bool = False

    def update(self, dt, player_center, player_rect, terrain, on_hit, *, decoy=None):
        if self.finished: return
        segment = min(self.speed * dt, max(0.0, self.max_distance - self.traveled))
        if segment <= 1e-8:
            self.finished = True
            return
        a = (self.x, self.y)
        b = (self.x + self.dx * segment, self.y + self.dy * segment)
        wall = first_block(a, b, terrain, 'projectile', self.radius)
        player = first_rect_fraction(a, b, player_rect, self.radius, self.radius)
        if decoy and decoy.active:
            decoy_rect = RectF(decoy.x-12, decoy.y-9, 24, 18)
            decoy_hit = first_rect_fraction(a, b, decoy_rect, self.radius, self.radius)
            if decoy_hit is not None and (player is None or decoy_hit < player):
                player = decoy_hit
                on_hit = decoy.take_hit
        # Wall wins ties. A thin wall must not be shot through on slow frames.
        if wall is not None and (player is None or wall <= player + 1e-7):
            self.x = a[0] + (b[0] - a[0]) * wall
            self.y = a[1] + (b[1] - a[1]) * wall
            self.finished = True
            return
        if player is not None:
            self.x = a[0] + (b[0] - a[0]) * player
            self.y = a[1] + (b[1] - a[1]) * player
            on_hit(self.damage, 'magic', self.owner_uid)
            self.finished = True
            return
        self.x, self.y = b
        self.traveled += segment
        if self.traveled >= self.max_distance - 1e-8: self.finished = True


class EnemySystem:
    def __init__(self, config_path=CONFIG_FILE, on_player_hit=None, on_death=None, stats_path=STATS_FILE):
        data = json.loads(Path(config_path).read_text(encoding='utf8'))
        stats_file = json.loads(Path(stats_path).read_text(encoding='utf8'))
        all_stats = stats_file['enemies']
        definitions = {entry['id']:dict(entry) for entry in data['enemies']}
        if set(definitions) != set(all_stats):
            raise ValueError('enemy stats missing or extra kinds: '+str(set(definitions)^set(all_stats)))
        self.definitions = {key:dict(spec,stats=dict(all_stats[key])) for key,spec in definitions.items()}
        self._validate()
        self.enemies: list[Enemy] = []
        self.projectiles: list[EnemyProjectile] = []
        self.terrain = []
        self.bounds = RectF(0, 0, 1280, 720)
        self.map_id = None
        self.sequence = 0
        self.time = 0.0
        self.events = []
        self.on_player_hit = on_player_hit
        self.on_death = on_death

    def _validate(self):
        assert len(self.definitions) == 11, 'Expected 8 normal + 3 elite types'
        actual_moves = {m['id'] for d in self.definitions.values() for m in d['moves']}
        assert actual_moves == set(ATTACK_KINDS), (actual_moves - set(ATTACK_KIN),
                                                  set(ATTACK_KIN) - actual_moves)
        assert all(d['tier'] in ('normal','elite') for d in self.definitions.values())
        assert sum(d['tier']=='elite' for d in self.definitions.values()) == 3
        for d in self.definitions.values():
            assert all(float(d['stats'][key])>=0 for key in (
                'hp_base','hp_per_level','physical_attack_base','magic_attack_base',
                'physical_defense_base','magic_defense_base','exp_base','exp_per_level'))
            assert d['stats']['hp_base']>0 and d['stats']['exp_base']>0
            for m in d['moves']:
                assert all(float(m[k]) >= 0 for k in ('range','windup','active','recovery','cooldown'))

    def load_map(self, map_data, obstacles=()):
        """Fresh scene state. No monsters unless the map explicitly lists them."""
        self.map_id = map_data['id']
        self.bounds = RectF(0, 0, float(map_data['width']), float(map_data['height']))
        self.terrain = terrain_list(obstacles, map_data.get('terrain_policies', []))
        self.enemies.clear()
        self.projectiles.clear()
        self.events.clear()
        # Spawns must be authored later with battle maps; no boss auto-spawn.
        for entry in map_data.get('enemies', []):
            if not isinstance(entry, dict): raise TypeError('enemy spawn must be a dict')
            id_ = entry.get('type', entry.get('enemy_id', entry.get('id')))
            if id_ not in self.definitions:
                raise ValueError('unknown enemy type (Boss not defined): '+str(id_))
            pos = entry.get('position', entry.get('pos'))
            if not isinstance(pos, (list, tuple)) or len(pos) != 2:
                raise ValueError('enemy spawn requires 2D position')
            enemy = self.spawn(id_, pos, int(entry.get('level', self.definitions[id_]['level'][0])))
            enemy.ruins_ward = entry.get('ruins_ward')

    def set_obstacles(self, obstacles, extra=()):
        self.terrain = terrain_list(obstacles, extra)

    def spawn(self, kind, position, level=None):
        if kind not in self.definitions:
            raise KeyError('enemy kind not configured: ' + kind)
        spec = self.definitions[kind]
        if level is None: level = spec['level'][0]
        if not spec['level'][0] <= level <= spec['level'][1]:
            raise ValueError('enemy level outside authored design bounds')
        if not point_clear(position, spec['hitbox'], self.terrain, self.bounds,
                           [TerrainForActor(other.rect) for other in self.enemies if other.alive]):
            raise ValueError('enemy spawn overlaps wall, another enemy, or world boundary')
        self.sequence += 1
        entity = Enemy(kind, spec, float(position[0]), float(position[1]), int(level), self.sequence)
        self.enemies.append(entity)
        return entity

    def _damage_player(self, amount, kind, enemy_uid):
        decoy = getattr(self, '_attack_decoy', None)
        if decoy and decoy.active:
            decoy.take_hit()
            return
        self.events.append({'event':'player_hit','source':enemy_uid, 'amount':round(amount,2), 'type':kind})
        if self.on_player_hit is not None:
            self.on_player_hit(amount,kind,enemy_uid)

    def _record_death(self, e):
        if e.hp > 0 or e.dead_recorded: return
        e.dead_recorded = True
        e.phase = 'dead'
        self.events.append({'event':'enemy_death','uid':e.uid,'type':e.kind,
                            'level':e.level,'exp':e.exp_reward})
        if self.on_death is not None:
            self.on_death(e)

    def _can_reach(self, e, player_pos, move):
        kind = ATTACK_KINDS[move['id']]
        if kind == 'barrier':
            return e.hp < e.max_hp * 0.65 and e.barrier_remaining <= 0
        if kind == 'blink':
            return hypot(e.x-player_pos[0], e.y-player_pos[1]) < 135
        d = hypot(e.x-player_pos[0], e.y-player_pos[1])
        r = float(move['range'])
        if d > r + e.radius + 12: return False
        if kind in RANGED_TYPES or kind in PHYSICAL_TYPES:
            if kind in RANGED_TYPES:
                channel = 'los'  # prevent attacking through an opaque barrier
            else:
                channel = 'melee' if kind in ('melee','combo','contact') else 'dash'
            return line_clear(e.position, player_pos, self.terrain, channel)
        return True

    def _choose_move(self, e, player_pos):
        for move in e.config['moves']:
            if e.cooldowns.get(move['id'], 0) > 0: continue
            if self._can_reach(e, player_pos, move): return move
        return None

    def _start_move(self, e, move, player_pos):
        e.current_move = move
        e.phase = 'telegraph'
        e.phase_elapsed = 0.0
        e.target_at_cast = tuple(player_pos)
        dx, dy = player_pos[0] - e.x, player_pos[1] - e.y
        norm = hypot(dx, dy)
        e.aim = (dx / norm, dy / norm) if norm > 1e-8 else (0., 1.)
        e.face(e.aim)
        e.impact_ticks = set()
        e.cooldowns[move['id']] = float(move['cooldown'])
        self.events.append({'event':'telegraph','uid':e.uid,'move':move['id'],
                            'pos':e.position,'target':e.target_at_cast})

    def _others(self, e, player_rect=None):
        out = [TerrainForActor(other.rect) for other in self.enemies
               if other.uid != e.uid and other.alive]
        if player_rect is not None: out.append(TerrainForActor(player_rect))
        return out

    def _move_towards(self, e, dest, dt, player_rect, away=False, speed_factor=1.0):
        vx, vy = dest[0] - e.x, dest[1] - e.y
        length = hypot(vx, vy)
        if length < 0.5: return
        scale = (-1 if away else 1) * min(e.speed * speed_factor * (.65 if e.animation_clock < e.slow_until else 1) * dt, length) / length
        delta = (vx*scale,vy*scale)
        before = e.position
        e.set_pos(swept_move(before, delta, e.config['hitbox'], self.terrain,
                             self.bounds, self._others(e,player_rect)))
        # A blocked ranged enemy chooses a lateral maneuver on its next tick.
        moved=hypot(e.x-before[0],e.y-before[1])
        if moved > 0.05:
            e.walk_distance += moved
            e.face((e.x-before[0], e.y-before[1]))

    def _patrol(self, e, dt, player_rect):
        e.phase = 'idle'
        if e.animation_clock < e.patrol_resume_at:
            return
        if e.patrol_goal is None:
            angle = (e.uid + e.patrol_index * 3) * pi / 4
            radius = min(65, e.config['leash'] * .25)
            x, y = e.return_point
            e.patrol_goal = (x + cos(angle) * radius, y + sin(angle) * radius)
            e.patrol_index += 1
        before = e.position
        self._move_towards(e, e.patrol_goal, dt, player_rect, speed_factor=.45)
        if hypot(e.x - before[0], e.y - before[1]) > .01:
            e.phase = 'patrol'
        if hypot(e.x - e.patrol_goal[0], e.y - e.patrol_goal[1]) < 1 or e.phase == 'idle':
            e.patrol_goal = None
            e.patrol_resume_at = e.animation_clock + .5 + (e.uid % 4) * .17

    def _reposition(self, e, player_pos, dt, player_rect):
        pref_lo, pref_hi = e.config['preferred_range']
        distance = hypot(player_pos[0]-e.x, player_pos[1]-e.y)
        has_los = line_clear(e.position, player_pos, self.terrain, 'los')
        if not has_los and any(ATTACK_KINDS[m['id']] in RANGED_TYPES for m in e.config['moves']):
            vx, vy = player_pos[0]-e.x, player_pos[1]-e.y
            perp = (-vy, vx) if e.uid % 2 else (vy, -vx)
            self._move_towards(e, (e.x+perp[0], e.y+perp[1]), dt, player_rect)
            e.phase = 'reposition'
        elif distance > pref_hi:
            self._move_towards(e, player_pos, dt, player_rect)
            e.phase = 'approach'
        elif distance < pref_lo and pref_lo > 60:
            self._move_towards(e, player_pos, dt, player_rect, away=True)
            e.phase = 'reposition'
        else:
            e.phase = 'idle'

    def _melee_hit(self, e, player_pos, move, tag, half_angle=65, radius=None, element='physical'):
        if tag in e.impact_ticks: return
        e.impact_ticks.add(tag)
        reach = float(move['range']) if radius is None else float(radius)
        if (in_cone(e.position, e.aim, player_pos, reach, half_angle, 12)
            and line_clear(e.position, player_pos, self.terrain, 'melee')):
            self._damage_player(e.power_for(element),element,e.uid)

    def _pulse_hit(self, e, player_pos, move, tag, center=None, radius=None):
        if tag in e.impact_ticks: return
        e.impact_ticks.add(tag)
        center = center or e.position
        radius = float(move['range']) if radius is None else float(radius)
        if aoe_reaches(center, player_pos, radius, 12, self.terrain):
            self._damage_player(e.magic_attack*0.8,'magic',e.uid)

    def _shoot(self, e, move, offsets=(0,)):
        direction = atan2(e.aim[1],e.aim[0])
        for offset in offsets:
            angle = direction + offset
            dx, dy = cos(angle), sin(angle)
            source = (e.x + dx * (e.radius+3), e.y + dy * (e.radius+3))
            # Only spawn if muzzle isn't already embedded in blocking terrain.
            if first_block(e.position, source, self.terrain, 'projectile') is not None:
                continue
            self.projectiles.append(EnemyProjectile(e.uid, source[0],source[1],
                                    dx,dy, 225, float(move['range']),
                                    e.magic_attack*0.85, radius=6))

    def _beam(self, e, player_pos, move):
        source = e.position
        length = float(move['range'])
        end = (source[0]+e.aim[0]*length, source[1]+e.aim[1]*length)
        wall_t = first_block(source,end,self.terrain,'beam',radius=6)
        hit_t = first_rect_fraction(source,end,RectF(player_pos[0]-12,player_pos[1]-10,24,20),6,6)
        if hit_t is not None and (wall_t is None or hit_t < wall_t - 1e-7):
            self._damage_player(e.magic_attack*1.3,'magic',e.uid)
        self.events.append({'event':'beam','uid':e.uid,'start':source,
           'end':(end if wall_t is None else (source[0]+(end[0]-source[0])*wall_t,
                                                source[1]+(end[1]-source[1])*wall_t))})

    def _blink(self, e, player_pos, player_rect):
        # A teleport never crosses an opaque wall, even when the target is empty.
        # All candidate points also must have a full collision-box footprint.
        candidates = []
        dx,dy=e.aim
        for delta in ((-dy,dx),(dy,-dx),(-dx,-dy)):
            new = (e.x+delta[0]*75,e.y+delta[1]*75)
            if (line_clear(e.position,new,self.terrain,'los') and
                    point_clear(new,e.config['hitbox'],self.terrain,self.bounds,self._others(e,player_rect))):
                candidates.append(new)
        if candidates:
            e.set_pos(candidates[0])
            self.events.append({'event':'blink','uid':e.uid,'position':e.position})

    def _dash_step(self, e, move, dt, player_pos, player_rect, speed_scale=1.0, tag='dash'):
        if tag not in e.impact_ticks:
            # Dash 2 keeps its new lock, selected between the two sweeps.
            if tag != 'dash_2': e.last_dash_aim=e.aim
            e.impact_ticks.add(tag)
        before = e.position
        distance = e.speed * (.65 if e.animation_clock < e.slow_until else 1) * 3 * speed_scale * dt
        delta = (e.last_dash_aim[0]*distance, e.last_dash_aim[1]*distance)
        target_end = (before[0]+delta[0],before[1]+delta[1])
        px,py=(v/2 for v in e.config['hitbox'])
        player_t = first_rect_fraction(before,target_end,player_rect,px,py)
        wall_t = first_block(before,target_end,self.terrain,'dash',px,py)
        # A wall wins ties; only a player reached BEFORE cover takes damage.
        if (player_t is not None and (wall_t is None or player_t < wall_t-1e-7)
                and tag+'_hit' not in e.impact_ticks):
            e.impact_ticks.add(tag+'_hit')
            self._damage_player(e.physical_attack,'physical',e.uid)
        # The charging body must never overlap the player or another monster.
        e.set_pos(swept_move(before,delta,e.config['hitbox'],self.terrain,
                              self.bounds,self._others(e,player_rect)))
        if wall_t is not None:
            self.events.append({'event':'dash_blocked','uid':e.uid,'move':move['id']})
            e.phase = 'recover'
            e.phase_elapsed = 0.0

    def _impact(self, e, move, player_pos, player_rect, tag='main'):
        kind = ATTACK_KINDS[move['id']]
        if kind in ('melee','contact','combo'):
            self._melee_hit(e,player_pos,move,tag,
                    half_angle=85 if kind=='contact' else 65)
        elif kind == 'pulse':
            self._pulse_hit(e,player_pos,move,tag)
        elif kind == 'ground':
            # Ground attacks lock their target position when telegraphed; the
            # player can move OUT before the impact, regardless of frame rate.
            center=e.target_at_cast
            if (line_clear(e.position,center,self.terrain,'los')
                    and point_clear(center,(4,4),self.terrain,self.bounds)):
                self._pulse_hit(e,player_pos,move,tag,center=center,radius=53)
        elif kind == 'projectile': self._shoot(e,move)
        elif kind == 'fan': self._shoot(e,move,(-0.25,0,0.25))
        elif kind == 'beam': self._beam(e,player_pos,move)
        elif kind == 'blink': self._blink(e,player_pos,player_rect)
        elif kind == 'barrier':
            e.barrier_remaining=1.8
            self.events.append({'event':'barrier','uid':e.uid,'duration':1.8})

    def _tick_attack(self, e,dt,player_pos,player_rect):
        move=e.current_move
        if move is None: return
        kind=ATTACK_KINDS[move['id']]
        e.phase_elapsed += dt
        if e.phase=='telegraph' and e.phase_elapsed >= move['windup']:
            e.phase='active'
            e.phase_elapsed -= move['windup']
            if kind not in ('dash','double_dash','combo'):
                self._impact(e,move,player_pos,player_rect)
        if e.phase=='active':
            if kind=='dash': self._dash_step(e,move,dt,player_pos,player_rect)
            elif kind=='double_dash':
                # Two sweeps with a ~0.35s pause; re-lock the second only
                # after that pause. This mirrors the authored enemy design.
                if e.phase_elapsed < .12:
                    self._dash_step(e,move,dt,player_pos,player_rect,tag='dash_1')
                elif e.phase_elapsed >= .47:
                    if 'second_lock' not in e.impact_ticks:
                        dx,dy=player_pos[0]-e.x,player_pos[1]-e.y
                        n=hypot(dx,dy)
                        e.last_dash_aim=(dx/n,dy/n) if n else e.aim
                        e.impact_ticks.add('second_lock')
                    self._dash_step(e,move,dt,player_pos,player_rect,tag='dash_2')
            elif kind=='combo':
                for k,fraction in enumerate((.10,.46,.82),start=1):
                    if e.phase_elapsed >= move['active']*fraction:
                        self._melee_hit(e,player_pos,move,'combo_'+str(k))
            if e.phase=='active' and e.phase_elapsed >= move['active']:
                if kind=='double_dash':
                    self._pulse_hit(e,player_pos,move,'dash_final_pulse',radius=50)
                e.phase='recover'
                e.phase_elapsed -= move['active']
        if e.phase=='recover' and e.phase_elapsed >= move['recovery']:
            e.phase='idle';e.current_move=None;e.phase_elapsed=0.0

    def _tick(self,dt,player_pos,player_rect,player_alive):
        real_pos, real_rect = player_pos, player_rect
        decoy = getattr(self, 'decoy', None)
        for e in self.enemies:
            player_pos, player_rect = real_pos, real_rect
            self._attack_decoy = None
            if (decoy and decoy.active and hypot(e.x-decoy.x, e.y-decoy.y) <= 235
                    and line_clear(e.position, decoy.position, self.terrain)):
                player_pos = decoy.position
                player_rect = RectF(decoy.x-12, decoy.y-9, 24, 18)
                self._attack_decoy = decoy
            e.animation_clock += dt
            e.barrier_remaining = max(0.0,e.barrier_remaining-dt)
            for sid in list(e.cooldowns):e.cooldowns[sid]=max(0.0,e.cooldowns[sid]-dt)
            if not e.alive:
                self._record_death(e)
                continue
            distance_from_origin=hypot(e.x-e.return_point[0],e.y-e.return_point[1])
            if distance_from_origin > e.config['leash']:
                e.phase='return';e.current_move=None
            if e.phase=='return':
                self._move_towards(e,e.return_point,dt,player_rect)
                if hypot(e.x-e.return_point[0],e.y-e.return_point[1])<3:
                    e.phase='idle'
                continue
            if e.current_move is not None:
                self._tick_attack(e,dt,player_pos,player_rect)
                continue
            distance=hypot(e.x-player_pos[0],e.y-player_pos[1])
            if not player_alive or (self._attack_decoy is None and distance > e.config['aggro']):
                self._patrol(e, dt, player_rect)
                continue
            e.face((player_pos[0]-e.x,player_pos[1]-e.y))
            move=self._choose_move(e,player_pos)
            if move is not None:
                self._start_move(e,move,player_pos)
            else:
                self._reposition(e,player_pos,dt,player_rect)
        self._attack_decoy = None
        for bullet in self.projectiles:
            bullet.update(dt,real_pos,real_rect,self.terrain,self._damage_player,decoy=decoy)
        self.projectiles=[b for b in self.projectiles if not b.finished]

    def update(self,dt,player_pos,player_rect=None,obstacles=None,player_alive=True):
        """Advance with ≤20ms fixed substeps; deterministic across FPS.

        ``obstacles`` is normally None because the scene refreshes policy data
        through set_obstacles; map collision should not change each frame.
        """
        dt=max(0.0,min(float(dt),0.1))
        if obstacles is not None:self.set_obstacles(obstacles)
        if player_rect is None:
            player_rect=RectF(player_pos[0]-12,player_pos[1]-9,24,18)
        else: player_rect=rect_of(player_rect)
        steps=max(1,int(__import__('math').ceil(dt/.02)))
        step=dt/steps
        self.events.clear()
        for _ in range(steps):
            self.time+=step
            self._tick(step,player_pos,player_rect,player_alive)
        return tuple(self.events)


# Dynamic body used only as a movement obstacle. Attack blocking always uses
# terrain, never treats another enemy/player as a wall.
class TerrainForActor:
    blocks_move = True
    blocks_dash = True
    def __init__(self, rect):
        self.rect=rect_of(rect)
    def blocks(self, channel):
        return channel in ('move','movement','dash')
