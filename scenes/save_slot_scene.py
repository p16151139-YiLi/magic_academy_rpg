import pygame

from scenes.scene_base import BaseScene
from ui.menu_art import draw_academy_backdrop, draw_etched_panel
from systems.save_store import SAVE_SLOTS, activate_slot, slot_has_data, slot_player


class SaveSlotScene(BaseScene):
    def __init__(self, ctx):
        super().__init__(ctx)
        self.rows = [pygame.Rect(330, 225 + i*84, 620, 66) for i in range(len(SAVE_SLOTS))]
        self.back = pygame.Rect(330, 495, 160, 48)
        self.show(creating=False)

    def show(self, creating):
        self.creating = creating
        self.players = [slot_player(slot) for slot in SAVE_SLOTS]
        self.occupied = [slot_has_data(slot) for slot in SAVE_SLOTS]
        self.selected = next((i for i in range(len(self.rows)) if self._available(i)), 0)

    def _available(self, index):
        return not self.occupied[index] if self.creating else self.players[index] is not None

    def _select(self):
        if not self._available(self.selected):
            return None
        activate_slot(SAVE_SLOTS[self.selected])
        if self.creating:
            self.ctx.selected_class = 0
            return 'class_selection'
        return 'continue'

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                return 'title'
            if event.key in (pygame.K_UP, pygame.K_DOWN):
                step = -1 if event.key == pygame.K_UP else 1
                self.selected = (self.selected + step) % len(self.rows)
            elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                return self._select()
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.back.collidepoint(event.pos):
                return 'title'
            for index, row in enumerate(self.rows):
                if row.collidepoint(event.pos):
                    self.selected = index
                    return self._select()
        return None

    def draw(self):
        ctx = self.ctx
        screen = ctx.screen
        draw_academy_backdrop(screen)
        ctx.draw_text('選擇新遊戲存檔槽' if self.creating else '選擇要繼續的存檔',
                      ctx.font_large, (247, 213, 150), 640, 150)
        for i, row in enumerate(self.rows):
            draw_etched_panel(screen, row, selected=i == self.selected)
            player = self.players[i]
            if player:
                name = player.get('class_name', player['class_id'])
                detail = f"{name}    Lv.{player.get('level', 1)}"
            else:
                detail = '無法讀取' if self.occupied[i] else '空白'
            color = (245, 236, 219) if self._available(i) else (161, 164, 187)
            ctx.draw_text(f'存檔 {SAVE_SLOTS[i]}　{detail}', ctx.font_medium, color, *row.center)
        draw_etched_panel(screen, self.back)
        ctx.draw_text('返回', ctx.font_small, (245, 236, 219), *self.back.center)
