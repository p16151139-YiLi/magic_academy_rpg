"""Runtime skill VFX layers: approved actor animations + V9.8.94 transparent art."""
import math
from functools import lru_cache
from pathlib import Path

import pygame
from ui.menu_art import draw_etched_panel
from systems.ranged_skill_art import RangedSkillArtwork
from systems.balanced_skill_art import BalancedSkillArtwork
from systems.remaining_skill_art import RemainingSkillArtwork
from systems.spirit_hud_art import SpiritHUDArt

class CombatSkillRenderer:
    def __init__(self):
        self.ranged_art=RangedSkillArtwork()
        self.balanced_art=BalancedSkillArtwork()
        self.remaining_art=RemainingSkillArtwork()
        self.spirit_hud=SpiritHUDArt()

    @staticmethod
    @lru_cache(maxsize=12)
    def _generated_effect(name, size):
        path = Path(__file__).resolve().parents[1] / 'assets/items/effects' / f'{name}.png'
        image = pygame.image.load(str(path)).convert_alpha()
        scale = size / max(image.get_size())
        dimensions = tuple(max(1, round(length * scale)) for length in image.get_size())
        return pygame.transform.smoothscale(image, dimensions)

    def draw_generated_effect(self, screen, camera, name, position, size, *, feet=False):
        image = self._generated_effect(name, size)
        point = camera.world_to_screen(*position)
        anchor = {'midbottom':point} if feet else {'center':point}
        screen.blit(image, image.get_rect(**anchor))

    @staticmethod
    @lru_cache(maxsize=16)
    def _fire_sprite(name, size):
        path = Path(__file__).resolve().parents[1] / 'assets/effects/fire' / f'{name}.png'
        image = pygame.image.load(str(path)).convert_alpha()
        scale = size / max(image.get_size())
        return pygame.transform.smoothscale(image, tuple(round(v * scale) for v in image.get_size()))

    def draw_underlay(self,screen,camera,visual_actions=None,player_pos=None,active_buffs=None,
                      player_direction='down',actor_visual=None):
        """Behind-character effects are rendered before the original actor, not over its face."""
        self.remaining_art.draw_actions(screen,camera,visual_actions or [],player_pos,
                                        layer='under',actor_visual=actor_visual)
        self.remaining_art.draw_buffs(screen,camera,active_buffs or {},player_pos,
                                      player_direction,visual_actions or ())

    def draw_effects(self,screen,camera,effects,visual_actions=None,player_pos=None,active_buffs=None,player_direction='down',actor_visual=None):
        # Authored skill sprite sheets are rendered as real game particles; the
        # player model is still drawn by PlayerSpriteLoader, never duplicated.
        self.ranged_art.draw(screen,camera,visual_actions or [],player_pos)
        self.balanced_art.draw_actions(screen,camera,visual_actions or [],player_pos)
        self.remaining_art.draw_actions(screen,camera,visual_actions or [],player_pos,
                                        layer='front',actor_visual=actor_visual)
        for fx in effects:
            sid = fx.get('sid')
            kind = fx.get('kind')
            if kind == 'weapon_proc':
                self.draw_generated_effect(screen, camera, sid, fx['pos'], 82)
            elif sid == 'guardian_lightning' and kind == 'aoe':
                self.draw_generated_effect(screen, camera, sid, fx['pos'], 154, feet=True)
            elif sid == 'guardian_slash' and kind == 'slash':
                sprite = self._generated_effect(sid, 118)
                dx, dy = fx['direction']
                sprite = pygame.transform.rotate(sprite, -math.degrees(math.atan2(dy, dx)))
                x, y = fx['pos']
                point = camera.world_to_screen(x + dx * 65, y + dy * 65)
                screen.blit(sprite, sprite.get_rect(center=point))
            elif sid == 'guardian_binding' and kind == 'beam':
                self.balanced_art.draw_projectile_or_beam(
                    screen, camera, {**fx, 'sid': 'balanced_burst'})
            elif kind == 'burn_tick':
                size = 35 + round(25 * max(0, fx['remaining']))
                sprite = self._fire_sprite('burn_flame', size)
                x, y = camera.world_to_screen(*fx['pos'])
                screen.blit(sprite, sprite.get_rect(midbottom=(x, y)))
            elif sid == 'ranged_explosive_bolt' and kind == 'projectile':
                sprite = self._fire_sprite('explosive_bolt', 56)
                dx, dy = fx['direction']
                sprite = pygame.transform.rotate(sprite, -math.degrees(math.atan2(dy, dx)))
                point = camera.world_to_screen(*fx['position'])
                screen.blit(sprite, sprite.get_rect(center=point))
            elif sid == 'magic_bolt' and kind == 'projectile':
                self.remaining_art.draw_magic_bolt(screen,camera,fx)
            elif ((sid == 'balanced_arrow' and kind == 'projectile')
                  or (sid == 'balanced_burst' and kind == 'beam')):
                self.balanced_art.draw_projectile_or_beam(screen,camera,fx)

    def draw_hud(self,screen,combat,font):
        p=combat.snapshot['player'];stats=combat.stats()
        class_id = p.get('class_id')
        is_balanced = class_id == 'balanced_mage'
        hotkeys = {
            'melee_mage': 'Q 魔法彈 · Z 斬擊 · X 強化 · V 防禦 · B 反擊',
            'ranged_mage': 'Q 魔法彈 · Z 流星雨 · X 魔力盾 · V 爆裂彈',
            'balanced_mage': 'Q 魔法彈 · Z 魔力箭／斬 · X 魔力爆發 · V 切換',
        }
        width=460
        panel_h=124 if is_balanced else 99
        top=screen.get_height()-panel_h-15
        background=pygame.Rect(16,top,width,panel_h)
        draw_etched_panel(screen, background)
        hp=p.get('hp',0);mp=p.get('mp',0)
        shield = combat.shield + combat.buffs.get('dusk_charm', {}).get('shield', 0)
        lines=[f"HP {hp:.0f}/{stats['max_hp']:.0f}  MP {mp:.0f}/{stats['max_mp']:.0f}  護盾 {shield:.0f}",
               hotkeys.get(class_id, 'Q 魔法彈')]
        if is_balanced:
            lines.append(f"{('近戰' if combat.form=='melee' else '遠程')}型態 · {combat.combo} Combo · 戰意 {combat.spirit:.0f}/50")
        else:
            flags = p.get('skill_quest_flags', {})
            if combat.notice_time > 0:
                lines.append(combat.notice)
            elif not flags.get('beginner_complete'):
                lines.append('找艾德溫院長接取古代魔法調查')
            elif not flags.get('breakthrough', {}).get(class_id):
                lines.append('職業技能尚未解鎖')
        for i,line in enumerate(lines):
            if font.size(line)[0]>width-20:
                while line and font.size(line)[0]>width-20:line=line[:-1]
            screen.blit(font.render(line,True,(244,221,182)),(26,top+9+i*29))
        if is_balanced:
            # The only spirit bar is the sprite-driven one. The old text still
            # reports the real value; gain, decay and spend animate by event.
            self.spirit_hud.draw(screen,combat,26,top+87)
