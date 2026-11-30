"""The optional Lantern Wolf encounter and its locked attack telegraphs."""
from collections import deque
from dataclasses import dataclass
from math import atan2, degrees, dist, hypot
from pathlib import Path

import pygame

from systems.combat_skills import mitigation, squared_distance_line
from systems.enemy_collision import first_block, in_cone, line_clear, point_clear, swept_move
from systems.story_database import scene_pages
from ui.menu_art import draw_meter

ART = Path(__file__).resolve().parents[1] / 'assets/enemies/lantern_wolf'
NAME = '守燈之狼・赫洛'
STORY = scene_pages('last_lantern_memory')


@dataclass
class Strike:
    origin: tuple
    aim: tuple
    due: float


class LanternWolf:
    level = 50
    max_hp = 1850
    physical_defense = 195
    magic_defense = 185
    physical_attack = 120
    magic_attack = 115
    size = (58, 32)
    radius = 28

    @classmethod
    def roll(cls, scene):
        if not scene.map_data.get('enemies'):
            return None
        inventory = scene.get_item_service().inventory
        inventory.reload()
        if inventory.data.get('lantern_wolf_defeated'):
            return None
        combat = scene.combat_skills
        luck = combat.refresh()['player']['base_stats']['luk']
        rng = combat.rng
        if rng.random() >= min(.25, .01 + max(0, luck) * .002):
            return None
        system = scene.enemy_system
        player = scene.player.rect.center
        blockers = [enemy.rect for enemy in scene.enemies if enemy.alive]
        points = [(x, y) for y in range(128, scene.map_data['height'] - 100, 64)
                  for x in range(128, scene.map_data['width'] - 100, 64)
                  if 240 <= dist((x, y), player) <= 500
                  and line_clear(player, (x, y), system.terrain)
                  and point_clear((x, y), cls.size, system.terrain, system.bounds, blockers)]
        return cls(rng.choice(points), rng) if points else None

    def __init__(self, position, rng):
        self.position = tuple(position)
        self.rng = rng
        self.hp = self.max_hp
        self.time = 0.0
        self.ready = .65
        self.cooldowns = {}
        self.move = None
        self.strikes = []
        self.face = (1, 0)
        self.hit_player = False
        self.habits = deque()
        self.casts = deque()
        self.sample_at = 0
        self.dodge_window = None
        self.quick_dodges = 0
        self.engaged = False
        self.flashes = []
        self.art = {}

    @property
    def rect(self):
        box = pygame.Rect(0, 0, *self.size)
        box.center = tuple(map(round, self.position))
        return box

    def receive_true_damage(self, damage):
        self.engaged = True
        dealt = min(self.hp, max(0, damage))
        self.hp -= dealt
        return dealt

    def receive_combat_damage(self, physical, magic):
        return self.receive_true_damage(mitigation(physical, self.physical_defense)
                                        + mitigation(magic, self.magic_defense))

    def observe_cast(self):
        self.casts.append(self.time)

    @staticmethod
    def direction(origin, target):
        dx, dy = target[0] - origin[0], target[1] - origin[1]
        length = hypot(dx, dy)
        return (dx / length, dy / length) if length else (1, 0)

    def _choose(self, distance):
        close = sum(d < 140 for _, d in self.habits)
        far = sum(d > 210 for _, d in self.habits)
        weights = {'sweep': 1 + close * .32, 'night': 1 + far * .32,
                   'fear': 1 + len(self.casts) * .75, 'clones': 2.0}
        reach = {'sweep': 150, 'night': 275, 'fear': 160, 'clones': 306}
        choices = [move for move in weights if distance <= reach[move]
                   and self.time >= self.cooldowns.get(move, 0)]
        if choices:
            return self.rng.choices(choices, [weights[move] for move in choices])[0]
        return None

    def _start(self, move, target, scene):
        self.move = move
        self.face = self.direction(self.position, target)
        delay = {'sweep': .72, 'night': 1.05, 'fear': .90, 'clones': .82}[move]
        self.cooldowns[move] = self.time + {'sweep': 2.4, 'night': 5.5,
                                            'fear': 10.0, 'clones': 7.0}[move]
        self.strikes = [Strike(self.position, self.face, self.time + delay)]
        if move == 'clones':
            terrain = scene.enemy_system.terrain
            dx, dy = self.face
            interval = self.rng.choice((.65, .95, 1.28) if self.quick_dodges < 2 else (.95, 1.28, 1.48))
            self.strikes = []
            for index, side in enumerate((-1, 1)):
                origin = swept_move(self.position, (-dy * side * 86, dx * side * 86),
                                    self.size, terrain, scene.enemy_system.bounds)
                self.strikes.append(Strike(origin, self.direction(origin, target),
                                           self.time + delay + index * interval))
        scene._play_game_sound('boss_warning.wav')

    def _pounce_end(self, strike, terrain, bounds):
        dx, dy = strike.aim
        x, y = strike.origin
        half_width, half_height = (value / 2 for value in self.size)
        distance = 270 if self.move == 'night' else 320
        if dx:
            edge = bounds.right - half_width if dx > 0 else bounds.left + half_width
            distance = min(distance, (edge - x) / dx)
        if dy:
            edge = bounds.bottom - half_height if dy > 0 else bounds.top + half_height
            distance = min(distance, (edge - y) / dy)
        end = (x + dx * distance, y + dy * distance)
        blocked = first_block(strike.origin, end, terrain, 'move', half_width, half_height)
        if blocked is not None:
            distance *= max(0, blocked - .001)
            end = (x + dx * distance, y + dy * distance)
        return end

    def _impact(self, strike, scene, target):
        terrain = scene.enemy_system.terrain
        move = self.move
        origin = strike.origin
        end = origin
        hit = False
        if move == 'fear':
            hit = dist(origin, target) <= 155 and line_clear(origin, target, terrain, 'aoe')
        elif move == 'sweep':
            hit = in_cone(origin, strike.aim, target, 137, 55, 10) and line_clear(origin, target, terrain, 'melee')
        else:
            end = self._pounce_end(strike, terrain, scene.enemy_system.bounds)
            hit = squared_distance_line(target, origin, end) <= 27 ** 2 and line_clear(origin, target, terrain, 'melee')
            if move == 'night':
                self.position = end
            elif self.strikes:
                self.dodge_window = (self.time + .4, target)
        self.flashes.append((self.time + .25, move, strike, end))
        if not hit:
            decoy = scene.mirror_decoy
            if decoy and decoy.active and decoy.remaining > 1.5:
                if move == 'sweep':
                    reached_decoy = in_cone(origin, strike.aim, decoy.position, 137, 55, 10)
                elif move == 'fear':
                    reached_decoy = dist(origin, decoy.position) <= 155
                else:
                    reached_decoy = squared_distance_line(decoy.position, origin, end) <= 27 ** 2
                if reached_decoy and line_clear(origin, decoy.position, terrain):
                    decoy.take_hit()
            return
        self.hit_player = True
        if move == 'fear':
            scene.wolf_fear = 5.0
            scene._enemy_hit_player(self.magic_attack * .28, 'magic', 'lantern_wolf')
            scene.player_world.show_message('恐懼：5 秒內無法施放技能', 2.5)
        else:
            reach_damage = {'sweep': .64, 'night': .74, 'clones': .43}
            scene._enemy_hit_player(self.physical_attack * reach_damage[move], 'physical', 'lantern_wolf')

    def update(self, dt, scene):
        target = scene.player.rect.center
        distance = dist(self.position, target)
        if not self.engaged:
            if distance > 315 or not line_clear(self.position, target, scene.enemy_system.terrain):
                return
            self.engaged = True
            scene.player_world.show_message('守燈之狼・赫洛：無傷取勝會留下永久詛咒', 4)
        self.time += dt
        if self.time >= self.sample_at:
            self.habits.append((self.time, distance))
            self.sample_at = self.time + .3
        while self.habits and self.time - self.habits[0][0] > 6:
            self.habits.popleft()
        while self.casts and self.time - self.casts[0] > 6:
            self.casts.popleft()
        self.flashes[:] = [flash for flash in self.flashes if flash[0] > self.time]
        if self.dodge_window:
            expires, previous = self.dodge_window
            if dist(previous, target) > 45 and self.time <= expires:
                self.quick_dodges = min(3, self.quick_dodges + 1)
                self.dodge_window = None
            elif self.time > expires:
                self.quick_dodges = max(0, self.quick_dodges - 1)
                self.dodge_window = None
        if self.move:
            if self.strikes and self.time >= self.strikes[0].due:
                self._impact(self.strikes.pop(0), scene, target)
            if not self.strikes:
                self.move = None
                self.ready = self.time + 1.05
            return
        if self.time < self.ready:
            return
        self.face = self.direction(self.position, target)
        move = self._choose(distance) if line_clear(self.position, target, scene.enemy_system.terrain) else None
        if move:
            decoy = scene.mirror_decoy
            if decoy and decoy.active and decoy.remaining > 1.5:
                target = decoy.position
            self._start(move, target, scene)
        elif distance > 92:
            self.position = swept_move(self.position, tuple(v * 148 * dt for v in self.face),
                                       self.size, scene.enemy_system.terrain, scene.enemy_system.bounds)

    def _sprite(self, screen, camera, name, pos, size, aim=None):
        key = name, size
        if key not in self.art:
            if len(self.art) >= 64:
                self.art.pop(next(iter(self.art)))
            sprite = pygame.image.load(str(ART / f'{name}.png')).convert_alpha()
            if name.startswith(('idle_', 'ready_', 'clone')):
                scale = min(bound / side for bound, side in zip(size, sprite.get_size()))
                size = tuple(max(1, round(side * scale)) for side in sprite.get_size())
            self.art[key] = pygame.transform.smoothscale(sprite, size)
        sprite = self.art[key]
        if aim:
            sprite = pygame.transform.rotate(sprite, -degrees(atan2(aim[1], aim[0])))
        screen.blit(sprite, sprite.get_rect(center=camera.world_to_screen(*pos)))

    def draw(self, screen, camera, draw_text, font, enemy_system):
        if self.move != 'night':
            dx, dy = self.face
            face = ('right' if dx >= 0 else 'left') if abs(dx) > abs(dy) else ('down' if dy >= 0 else 'up')
            pose = 'ready' if self.move else 'idle'
            self._sprite(screen, camera, f'{pose}_{face}', (self.position[0], self.position[1] - 37), (126, 100))
            x, y = camera.world_to_screen(*self.position)
            draw_text(f'Lv.{self.level} {NAME}', font, (249, 218, 151), x, y - 107)
            draw_meter(screen, pygame.Rect(x - 62, y - 93, 124, 8), self.hp / self.max_hp)
        for strike in self.strikes:
            if strike.due - self.time > .67:
                continue
            x, y = strike.origin
            dx, dy = strike.aim
            if self.move == 'fear':
                self._sprite(screen, camera, 'ring', (x, y), (310, 310))
            elif self.move == 'clones':
                self._sprite(screen, camera, 'clone', (x, y - 26), (96, 72), strike.aim)
                self._draw_tracks(screen, camera, strike, enemy_system)
            elif self.move == 'night':
                self._draw_tracks(screen, camera, strike, enemy_system)
            else:
                self._sprite(screen, camera, 'slash', (x + dx * 72, y + dy * 72), (114, 146), strike.aim)
        for expires, move, strike, end in self.flashes:
            if move == 'sweep':
                x, y = strike.origin
                dx, dy = strike.aim
                self._sprite(screen, camera, 'slash', (x + dx * 72, y + dy * 72), (114, 146), strike.aim)
            elif move == 'clones':
                fraction = min(1.0, 1 - (expires - self.time) / .25)
                pos = tuple(a + (b - a) * fraction for a, b in zip(strike.origin, end))
                self._sprite(screen, camera, 'clone', (pos[0], pos[1] - 26), (110, 80), strike.aim)

    def _draw_tracks(self, screen, camera, strike, enemy_system):
        end = self._pounce_end(strike, enemy_system.terrain, enemy_system.bounds)
        length = round(dist(strike.origin, end))
        if length > 4:
            midpoint = tuple((a + b) / 2 for a, b in zip(strike.origin, end))
            self._sprite(screen, camera, 'tracks', midpoint, (length, 27), strike.aim)
