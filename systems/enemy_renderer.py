"""Pygame enemy renderer: 11 original-model-consistent AI atlases (V9.9.04).

Reads assets/enemies/v9904/manifest.json for all normal and elite foes.
Only the enemy art routing changes; world collision and hit timing remain owned
by EnemySystem rather than by opaque sprite pixels.
"""
from pathlib import Path
import json
import math
import pygame
from systems.enemy_system import ATTACK_KINDS, DIRECTIONS
from systems.enemy_collision import first_block
from systems.enemy_animation import choose_enemy_frame
from ui.menu_art import draw_meter

ROOT = Path(__file__).resolve().parents[1] / 'assets/enemies/v9904'
ASSETS = ROOT.parent
EFFECTS = {
    'warning': ASSETS / 'gatekeeper/warning.png',
    'trace': ASSETS / 'effects/attack_trace.png',
    'bolt': ASSETS / 'effects/arcane_missile.png',
}

class EnemyRenderer:
    def __init__(self):
        self.manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))
        if len(self.manifest)!=11:
            raise ValueError('expected 8 normal and 3 elite sprite entries')
        self.sheets={}
        self.effects = {}

    def _load(self,kind,anim):
        key=(kind,anim)
        if key not in self.sheets:
            meta=self.manifest[kind]
            if anim not in meta:
                raise KeyError(f'missing {kind} animation: {anim}')
            path=ROOT/meta[anim]
            sheet=pygame.image.load(str(path)).convert_alpha()
            self.sheets[key]=(sheet,meta)
        return self.sheets[key]

    def draw(self,screen,camera,enemy_system):
        # Painter's sort uses ground position; sprite dimensions do not set the
        # physical hitbox or influence gameplay collision.
        for e in sorted(enemy_system.enemies,key=lambda mob:mob.y):
            death_age = e.animation_clock - e.defeated_at if e.defeated_at is not None else None
            if not e.alive and (death_age is None or death_age >= .5):
                continue
            meta=self.manifest[e.kind]
            state,index=choose_enemy_frame(e,meta)
            visual_action=state
            if state=='attack' and e.current_move is not None:
                variants=meta.get('attack_variants',{})
                if e.current_move['id'] in variants:
                    visual_action=e.current_move['id']
            if visual_action in meta.get('attack_variants',{}):
                # Non-standard skill atlases still share one frame timeline.
                key=(e.kind,visual_action)
                if key not in self.sheets:
                    path=ROOT/meta['attack_variants'][visual_action]
                    self.sheets[key]=(pygame.image.load(str(path)).convert_alpha(),meta)
                sheet,meta=self.sheets[key]
            else:
                sheet,meta=self._load(e.kind,visual_action)
            cell_w,cell_h=meta['cell']
            face=DIRECTIONS.index(e.facing) if e.facing in DIRECTIONS else 0
            src=pygame.Rect(index*cell_w,face*cell_h,cell_w,cell_h)
            ground_y=e.y+e.rect.height/2
            foot_x,foot_y=meta['foot_anchor']
            px=round(e.x-foot_x-camera.x)
            py=round(ground_y-foot_y-camera.y)
            if not e.alive:
                fraction = min(1., death_age / .5)
                frame = sheet.subsurface(src).copy()
                frame.set_alpha(round(255*(1-fraction)))
                screen.blit(frame,(px,py))
                self._draw_reaction(screen,camera,e.kind,
                                    (e.x,ground_y-25-18*fraction),
                                    round(50+48*fraction), round(255*(1-fraction)))
                continue
            hurt_age = e.animation_clock - e.hurt_at if e.hurt_at is not None else None
            if hurt_age is not None and hurt_age < .18:
                fraction = hurt_age / .18
                py -= round(4*(1-fraction))
                screen.blit(sheet,(px,py),src)
                self._draw_reaction(screen,camera,e.kind,(e.x,ground_y-25),
                                    round(31+21*fraction),round(255*(1-fraction)))
            else:
                screen.blit(sheet,(px,py),src)
            if e.hp<e.max_hp:
                width=round(cell_w*.55)
                x=round(e.x-camera.x-width/2)
                y=py-5
                draw_meter(screen, pygame.Rect(x,y,width,4), e.hp/e.max_hp, (150,255,220))
        for bullet in enemy_system.projectiles:
            source = self._effect('bolt')
            width = max(24, round(bullet.radius*6))
            height = max(10, round(width*source.get_height()/source.get_width()))
            sprite = pygame.transform.scale(source, (width,height))
            angle = -math.degrees(math.atan2(bullet.dy,bullet.dx))
            self._blit(screen, camera, pygame.transform.rotate(sprite,angle), (bullet.x,bullet.y))

    def _draw_reaction(self, screen, camera, name, center, width, opacity):
        if name not in self.effects:
            path = ASSETS / 'effects' / 'reactions' / f'{name}.png'
            self.effects[name] = pygame.image.load(str(path)).convert_alpha()
        source = self.effects[name]
        height = max(1, round(width*source.get_height()/source.get_width()))
        sprite = pygame.transform.scale(source,(width,height))
        sprite.set_alpha(opacity)
        self._blit(screen,camera,sprite,center)

    def _effect(self, name):
        if name not in self.effects:
            self.effects[name] = pygame.image.load(str(EFFECTS[name])).convert_alpha()
        return self.effects[name]

    @staticmethod
    def _blit(screen, camera, sprite, center):
        point = (round(center[0]-camera.x),round(center[1]-camera.y))
        screen.blit(sprite,sprite.get_rect(center=point))

    def _draw_trace(self, screen, camera, enemy_system, enemy, angle, distance, channel):
        start = enemy.position
        if channel == 'projectile':
            start = (start[0]+math.cos(angle)*(enemy.radius+3),
                     start[1]+math.sin(angle)*(enemy.radius+3))
        end = (start[0]+math.cos(angle)*distance, start[1]+math.sin(angle)*distance)
        if channel == 'dash':
            radius, margin_y = (v/2 for v in enemy.config['hitbox'])
        else:
            radius = margin_y = 6
        blocked = first_block(start, end, enemy_system.terrain, channel, radius, margin_y)
        length = distance * (1. if blocked is None else blocked)
        if length < 2:
            return
        midpoint = (start[0]+math.cos(angle)*length/2, start[1]+math.sin(angle)*length/2)
        sprite = pygame.transform.scale(self._effect('trace'),(round(length),15))
        self._blit(screen, camera, pygame.transform.rotate(sprite,-math.degrees(angle)), midpoint)

    def draw_telegraphs(self, screen, camera, enemy_system):
        for enemy in enemy_system.enemies:
            move = enemy.current_move
            if not enemy.alive or move is None or enemy.phase != 'telegraph':
                continue
            kind = ATTACK_KINDS[move['id']]
            reach = float(move['range'])
            if kind in ('pulse', 'ground', 'contact', 'melee', 'combo'):
                center = enemy.target_at_cast if kind == 'ground' else enemy.position
                radius = 53 if kind == 'ground' else reach
                side = max(1, round(2*radius))
                sprite = pygame.transform.scale(self._effect('warning'),(side,side))
                self._blit(screen, camera, sprite, center)
            elif kind in ('projectile', 'beam', 'fan', 'dash', 'double_dash'):
                direction = math.atan2(enemy.aim[1],enemy.aim[0])
                channel = {'fan':'projectile', 'double_dash':'dash'}.get(kind, kind)
                offsets = (-.25, 0., .25) if kind == 'fan' else (0.,)
                for offset in offsets:
                    self._draw_trace(screen,camera,enemy_system,enemy,
                                     direction+offset,reach,channel)
