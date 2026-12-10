"""Runtime skill VFX layers: approved actor animations + V9.8.94 transparent art."""
from functools import lru_cache
from pathlib import Path

import pygame
from ui.menu_art import draw_etched_panel
from systems.academy_objective import investigation_step
from systems.ranged_skill_art import RangedSkillArtwork
from systems.balanced_skill_art import BalancedSkillArtwork
from systems.remaining_skill_art import RemainingSkillArtwork
from systems.spirit_hud_art import SpiritHUDArt
from systems.directional_skill_art import DirectionalSkillArtwork

class CombatSkillRenderer:
    def __init__(self):
        self.ranged_art=RangedSkillArtwork()
        self.balanced_art=BalancedSkillArtwork()
        self.remaining_art=RemainingSkillArtwork()
        self.spirit_hud=SpiritHUDArt()
        self.directional_art = DirectionalSkillArtwork()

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
        for action in visual_actions or ():
            sid = action['sid']
            if sid == 'ranged_meteor':
                self.directional_art.draw(screen, camera, 'meteor_target', action['pos'],
                                          action['direction'], action['elapsed'], action['duration'], 185)
            elif sid == 'mental_strength' and player_pos is not None:
                self.directional_art.draw(screen, camera, sid, (player_pos[0], player_pos[1] - 27),
                                          player_direction, action['elapsed'], action['duration'], 98)

        for fx in effects:
            sid = fx.get('sid')
            kind = fx.get('kind')
            direction = fx.get('direction', (0, 1))
            elapsed = fx.get('elapsed', 0.0)
            if kind == 'weapon_proc':
                self.draw_generated_effect(screen, camera, sid, fx['pos'], 82)
            elif sid == 'guardian_lightning' and kind == 'aoe':
                self.directional_art.draw(screen, camera, sid, fx['pos'], direction, elapsed, .55, 154)
            elif sid == 'guardian_slash' and kind == 'slash':
                x, y = fx['pos']
                dx, dy = direction
                self.directional_art.draw(screen, camera, sid, (x + dx * 28, y + dy * 28),
                                          direction, elapsed, .24, 148)
            elif sid == 'guardian_binding' and kind == 'beam':
                self.directional_art.draw_binding(screen, camera, fx)
            elif kind == 'directional_burst':
                self.directional_art.draw(screen, camera, sid, fx['pos'], direction,
                                          elapsed, fx['duration'], fx['size'])
            elif kind == 'burn_tick':
                size = 35 + round(25 * max(0, fx['remaining']))
                sprite = self._fire_sprite('burn_flame', size)
                x, y = camera.world_to_screen(*fx['pos'])
                screen.blit(sprite, sprite.get_rect(midbottom=(x, y)))
            elif sid == 'ranged_explosive_bolt' and kind == 'projectile':
                self.directional_art.draw(screen, camera, 'explosive_flight', fx['position'],
                                          direction, elapsed, .32, 82, loop=True)
            elif sid == 'magic_bolt' and kind == 'projectile':
                self.remaining_art.draw_magic_bolt(screen,camera,fx)
            elif sid == 'balanced_arrow' and kind == 'projectile':
                # Let the bow release and the arrow silhouette read before
                # the projectile's trailing effect appears.
                if elapsed >= .075:
                    arrow_pos = self.balanced_art.arrow_draw_position(fx)
                    self.directional_art.draw(screen, camera, 'arrow_wake', arrow_pos,
                                              direction, elapsed - .075, .32, 72, loop=True)
                self.balanced_art.draw_projectile_or_beam(screen,camera,fx)
            elif sid == 'balanced_burst' and kind == 'beam':
                self.balanced_art.draw_projectile_or_beam(screen,camera,fx)

    def draw_hud(self, screen, combat, font, quests=None):
        player = combat.snapshot['player']
        stats = combat.stats()
        balanced = player.get('class_id') == 'balanced_mage'
        height = font.get_height()
        stride = height + 4
        panel_height = 24 + 3 * stride
        if balanced:
            panel_height += stride + 24
        panel = pygame.Rect(16, screen.get_height() - panel_height - 15, 455, panel_height)
        draw_etched_panel(screen, panel)

        gold = (244, 221, 182)
        dim = (173, 175, 192)
        left, top = panel.x + 14, panel.y + 12

        def paint(text, x, y, color=gold):
            rendered = font.render(text, True, color)
            screen.blit(rendered, (x, y))
            return rendered.get_width()

        shield = combat.shield + combat.buffs.get('dusk_charm', {}).get('shield', 0)
        paint(f"HP {player.get('hp', 0):.0f}/{stats['max_hp']:.0f}  "
              f"MP {player.get('mp', 0):.0f}/{stats['max_mp']:.0f}  護盾 {shield:.0f}", left, top)

        names = {
            'melee_empowered_slash': '斬擊', 'melee_mana_fortify': '強化',
            'melee_defense_conversion': '防禦', 'melee_last_stand': '反擊',
            'ranged_mana_shield': '魔力盾', 'ranged_explosive_bolt': '爆裂彈',
            'balanced_form': '切換', 'balanced_burst': '爆發',
        }
        x = left
        locked = False
        for key, skill_id in combat.shortcuts().items():
            if key == 'g':
                continue
            available = bool(combat.level(skill_id))
            locked |= not available
            label = names.get(skill_id, combat.skills[skill_id]['name'])
            x += paint(f'{key.upper()} {label}', x, top + stride, gold if available else dim) + 12
        if locked and x + font.size('灰色：未解鎖')[0] <= panel.right - 14:
            paint('灰色：未解鎖', x, top + stride, dim)

        status, objective = investigation_step(quests or {})
        if status == '已完成' and player.get('skill_quest_flags', {}).get('breakthrough', {}).get(player['class_id']):
            objective = ''
        if objective:
            paint(objective, left, top + 2 * stride)

        if balanced:
            form = '近戰' if combat.form == 'melee' else '遠程'
            paint(f'{form}型態 · {combat.combo} Combo · 戰意 {combat.spirit:.0f}/50',
                  left, top + 3 * stride)
            self.spirit_hud.draw(screen, combat, left, top + 4 * stride)
