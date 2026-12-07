"""Render candidate Gatekeeper actors and independent effects in world space."""
from pathlib import Path
import math

import pygame

from systems.gatekeeper_boss import DIRECTIONS, TRANSFORMATION_DURATION

PROJECT = Path(__file__).resolve().parents[1]
CANDIDATES = PROJECT / 'gatekeeper_qa/assets/characters/gatekeeper/phase1'
ASSETS = PROJECT / 'assets/enemies/gatekeeper'


class GatekeeperArt:
    def __init__(self):
        self.images = {}
        self.cast = None
        self.impacts = []
        self.walk_distance = 0.0
        self.walking = False
        self.previous_position = None
        self.ultimate_impact = None
        self.cast_facing = 'down'
        self.transform_facing = None

    def _image(self, path):
        if path not in self.images:
            self.images[path] = pygame.image.load(str(path)).convert_alpha()
        return self.images[path]

    @staticmethod
    def _blit(screen, camera, image, position, size, *, anchor='center', opacity=255):
        sprite = pygame.transform.scale(image, size)
        if opacity < 255:
            sprite.set_alpha(opacity)
        point = tuple(round(coord - offset) for coord, offset in zip(position, (camera.x, camera.y)))
        screen.blit(sprite, sprite.get_rect(**{anchor:point}))

    @staticmethod
    def _face(encounter):
        boss, player = encounter.boss, encounter.player
        dx, dy = player.x-boss.x, player.y-boss.y
        if abs(dx) > abs(dy):
            return 'right' if dx > 0 else 'left'
        return 'down' if dy > 0 else 'up'

    def update(self, encounter):
        boss = encounter.boss
        position = (boss.x, boss.y)
        step = math.dist(position, self.previous_position) if self.previous_position else 0.0
        self.walk_distance += step
        self.walking = step > .01
        self.previous_position = position
        if boss.phase2_ready_at is not None and self.transform_facing is None:
            self.cast = None
            self.transform_facing = self._face(encounter)
        casts = [event for event in encounter.events if event.tag == 'cast_begin']
        if casts:
            self.cast = next((event for event in casts if event.data['actor_track'] in
                              ('sword', 'body_cast')), casts[0])
            self.cast_facing = self._face(encounter)
        for event in encounter.events:
            if event.tag == 'ground_impact':
                self.impacts.append(event)
            elif event.tag == 'ultimate_start':
                self.cast_facing = self._face(encounter)
            elif event.tag == 'ultimate_full_arena_slash':
                self.ultimate_impact = event.when
        self.impacts = [event for event in self.impacts if boss.elapsed-event.when < .35]

    def _draw_phase_two(self, screen, camera, boss, facing, age, opacity):
        atlas = self._image(ASSETS/'phase_two_atlas.png')
        cell_width = atlas.get_width() // 4
        cell_height = atlas.get_height() // 4
        frame = 0
        if boss.ultimate_started or (boss.phase2_ready_at is None and self.cast
                                     and self.cast.data['skill'] == 'charged_slash' and age < 1.15):
            frame = 3
        elif self.walking:
            frame = 1 + int(self.walk_distance/22) % 2
        image = atlas.subsurface((frame*cell_width, DIRECTIONS.index(facing)*cell_height,
                                  cell_width, cell_height))
        self._blit(screen,camera,image,(boss.x,boss.y-40),(186,186),opacity=opacity)

    def _draw_transformation(self, screen, camera, boss, facing, progress):
        if progress < .10:
            old = self._phase_one_cell('charged_slash', 0, facing)
            self._blit(screen, camera, old, (boss.x, boss.y-29), (200, 200))
            return
        if progress >= .92:
            self._draw_phase_two(screen, camera, boss, facing, float('inf'), 255)
            return
        atlas = self._image(ASSETS / 'transform_sequence.png')
        frame = min(3, int((progress - .10) / .82 * 4))
        sprite = atlas.subsurface((frame * 192, 0, 192, 192))
        if facing == 'left':
            sprite = pygame.transform.flip(sprite, True, False)
        self._blit(screen, camera, sprite, (boss.x, boss.y+14), (152, 152), anchor='midbottom')

    def _phase_one_cell(self, action, frame, facing):
        sheet = self._image(CANDIDATES/f'{action}_4dir_6f_rgba.png')
        return sheet.subsurface((frame*320, DIRECTIONS.index(facing)*320, 320, 320))

    def _draw_actor(self, screen, camera, encounter):
        boss = encounter.boss
        age = boss.elapsed - self.cast.when if self.cast else float('inf')
        facing = self.cast_facing if age < 1.6 or boss.ultimate_started else self._face(encounter)
        if boss.phase == 2:
            if boss.phase2_ready_at is not None:
                remaining = max(0., boss.phase2_ready_at-boss.elapsed)
                progress = 1 - min(1., remaining / TRANSFORMATION_DURATION)
                self._draw_transformation(screen, camera, boss, self.transform_facing or self._face(encounter),
                                          progress)
            else:
                self._draw_phase_two(screen, camera, boss, facing, age, 255)
            return
        if self.cast and age < 1.6:
            action = self.cast.data['skill']
            if action == 'charged_slash':
                frame = min(3, int(age*4)) if age < 1.3 else (4 if age < 1.48 else 5)
            else:
                frame = min(5, int(age*4))
        elif boss.core_exposed:
            action, frame = 'core_cycle', 2
        else:
            action, frame = 'charged_slash', 0
        cell = self._phase_one_cell(action, frame, facing)
        self._blit(screen,camera,cell,(boss.x,boss.y-29),(200,200))

    def draw(self, screen, camera, encounter):
        boss = encounter.boss
        for mark in boss.marks:
            warning = self._image(ASSETS/'warning.png')
            side = round(2*mark.radius)
            self._blit(screen,camera,warning,(mark.x,mark.y),(side,side))
        self._draw_actor(screen,camera,encounter)
        if boss.ultimate_started:
            if self.ultimate_impact is None:
                self._blit(screen,camera,self._image(ASSETS/'ultimate_charge.png'),
                           (boss.x-24,boss.y-42),(115,115))
            else:
                age = min(.45, max(0.,boss.elapsed-self.ultimate_impact))
                size = round(screen.get_width()*(.72+age)), 210
                self._blit(screen,camera,self._image(ASSETS/'ultimate_slash.png'),
                           (camera.x+screen.get_width()/2,encounter.player.y),
                           size,opacity=round(255*(1-age/.45)))
        for bolt in boss.projectiles:
            image = self._image(ASSETS/'binding.png')
            sprite = pygame.transform.scale(image,(52,32))
            sprite = pygame.transform.rotate(sprite,-math.degrees(math.atan2(bolt.dy,bolt.dx)))
            position = (round(bolt.x-camera.x),round(bolt.y-camera.y))
            screen.blit(sprite,sprite.get_rect(center=position))
        for event in self.impacts:
            kind = event.data['kind']
            image = self._image(ASSETS/f'{kind}.png')
            size = (105,174) if kind == 'lightning' else (round(event.data.get("radius", 42)*2.26),
                                                                  round(event.data.get("radius", 42)*2.05))
            remaining = 1 - max(0,boss.elapsed-event.when)/.35
            self._blit(screen,camera,image,event.data['at'],size,
                       anchor='midbottom',opacity=round(255*remaining))
