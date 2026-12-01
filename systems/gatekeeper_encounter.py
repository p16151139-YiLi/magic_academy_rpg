"""Adapt the Gatekeeper state machine to the live player combat interface."""
import math

import pygame

from systems.gatekeeper_boss import GatekeeperBoss, Player, Wall, first_block


class GatekeeperEncounter:
    radius = 30

    def __init__(self, position, arena, obstacles, balance=None):
        self.boss = GatekeeperBoss(*position, arena=arena,
                                   walls=[Wall(*rect) for rect in obstacles], **(balance or {}))
        self.player = Player(*position, radius=12)
        self.events = ()
        self.movement_sample_at = 0.0
        self.retreat_at = None

    @property
    def hp(self):
        return 0 if self.boss.ultimate_started else self.boss.hp

    @property
    def rect(self):
        rect = pygame.Rect(0, 0, 60, 60)
        rect.center = round(self.boss.x), round(self.boss.y)
        return rect

    @property
    def bound(self):
        return not self.boss.dead and self.boss.elapsed < self.player.bound_until

    @property
    def equipment_suppressed(self):
        return not self.boss.dead and not self.player.armor_numeric_active

    def receive_combat_damage(self, physical, magic):
        boss = self.boss
        if boss.dead or boss.ultimate_started or boss.phase2_ready_at is not None:
            return 0.0
        if boss.core_exposed:
            return boss.strike_core(physical + magic)
        before = boss.hp
        if physical:
            boss.strike_boss(physical, 'physical', keep_phase_two=True)
        if magic and boss.phase2_ready_at is None:
            boss.strike_boss(magic, 'magic', keep_phase_two=True)
        return before - boss.hp

    def receive_true_damage(self, damage):
        boss = self.boss
        if boss.dead or boss.ultimate_started or boss.phase2_ready_at is not None:
            return 0.0
        if boss.core_exposed:
            return boss.strike_core(damage)
        return boss.strike_boss(damage, 'true', keep_phase_two=True)

    def observe_cast(self, skill_id, kind):
        action = ('form_switch' if skill_id == 'balanced_form'
                  else 'defensive' if kind == 'buff'
                  else 'melee' if kind.startswith('melee') else 'ranged')
        self.boss.observe(action)

    def _pursue_player(self, dt):
        boss = self.boss
        if boss.phase2_ready_at is not None or boss.ultimate_started or boss.core_exposed or boss.elapsed < boss.stagger_until:
            return
        # Keep spell and sword wind-ups fixed at their announced origins.
        if boss.scheduled:
            return
        dx, dy = self.player.x - boss.x, self.player.y - boss.y
        distance = math.hypot(dx, dy)
        strike_distance = 110
        if distance <= strike_distance:
            return
        step = min(distance - strike_distance, (205 if boss.phase == 2 else 115)*dt)
        destination = (boss.x + step*dx/distance, boss.y + step*dy/distance)
        if (boss._inside_arena(*destination, margin=self.radius)
                and first_block((boss.x, boss.y), destination, boss.walls,
                                'blocks_move', expand=self.radius) is None):
            boss.x, boss.y = destination

    def update(self, dt, position, combat):
        if self.boss.dead:
            combat.equipment_suppressed = False
            return
        if (math.dist((self.player.x, self.player.y), position) > 1
                and self.boss.elapsed >= self.movement_sample_at):
            self.boss.observe('movement')
            self.movement_sample_at = self.boss.elapsed + .25
        self.player.x, self.player.y = position
        self._pursue_player(dt)
        self.events = self.boss.advance(dt, self.player)
        for event in self.events:
            if event.tag == 'equipment_numeric_suppressed':
                combat.equipment_suppressed = True
            elif event.tag == 'damage_request':
                raw = event.data['raw']
                if event.data['type'] == 'magic':
                    combat.receive_hit(raw_magic=raw)
                else:
                    combat.receive_hit(raw_physical=raw)
            elif event.tag == 'ultimate_full_arena_slash':
                self.retreat_at = event.when + .45
                player = combat.progress.reload()
                player['hp'] = 0
                combat.progress.save()
                combat.refresh()
        combat.equipment_suppressed = self.equipment_suppressed

    def draw_status(self, screen, font):
        boss = self.boss
        state = f'第 {boss.phase} 階段'
        hint = ''
        if boss.ultimate_started:
            state = '極致一刀'
            hint = '強制束縛・無法迴避'
        elif boss.core_exposed:
            remaining = max(0., boss.core_close_at - boss.elapsed)
            state = f'核心暴露 · {remaining:.1f} 秒'
            hint = f'核心耐久 {math.ceil(boss.core_hp)} / {math.ceil(boss.max_core_hp)}'
        elif boss.phase2_ready_at is not None:
            state = '鎧甲變形中'
        elif boss.phase == 2:
            seconds = math.ceil(boss.phase2_countdown_left)
            state += f' · {seconds//60}:{seconds%60:02d}'

        status = []
        if self.bound and not boss.ultimate_started:
            status.append(f'束縛 {self.player.bound_until-boss.elapsed:.1f} 秒')
        if self.equipment_suppressed:
            status.append(f'裝備封鎖 {max(0., self.player.equipment_suppressed_until-boss.elapsed):.1f} 秒')
        if status:
            hint = '　'.join(filter(None, (hint, *status)))
        panel = pygame.Rect((screen.get_width()-500)//2, 65, 500, 90 if hint else 64)
        if boss.phase2_ready_at is not None:
            panel.bottom = screen.get_height() - 145
        from ui.menu_art import draw_etched_panel, draw_meter
        draw_etched_panel(screen, panel)
        label = font.render(f'守門人  |  {state}', True, (247, 220, 168))
        screen.blit(label, label.get_rect(midtop=(panel.centerx, panel.y+5)))
        if hint:
            label = font.render(hint, True, (210, 218, 237))
            screen.blit(label, label.get_rect(midtop=(panel.centerx, panel.y+33)))
        track = pygame.Rect(panel.x+20, panel.bottom-17, panel.width-40, 9)
        draw_meter(screen, track, boss.hp/boss.max_hp)
