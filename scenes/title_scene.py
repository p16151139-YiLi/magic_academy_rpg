import pygame
from ui.menu_art import draw_etched_panel
from scenes.scene_base import BaseScene


class TitleScene(BaseScene):

    def __init__(self, ctx):
        super().__init__(ctx)

        # 依照 1280 × 720 畫面校準
        self.buttons = {
            "start": pygame.Rect(158, 348, 275, 64),
            "settings": pygame.Rect(170, 424, 254, 54),
            "credits": pygame.Rect(170, 487, 254, 54),
            "quit": pygame.Rect(170, 550, 254, 54),
            "continue": pygame.Rect(170, 615, 254, 48),
        }

        self.labels = {
            "start": "開始遊戲",
            "settings": "設定",
            "credits": "製作團隊",
            "quit": "離開遊戲",
            "continue": "繼續遊戲",
        }

        self.keyboard_index = 0
        self.normal_color = (245, 240, 255)
        self.hover_color = (255, 225, 90)

    def draw(self):
        ctx = self.ctx
        screen = ctx.screen

        # 背景圖片已包含遊戲標題，不重複繪製
        if ctx.title_background is not None:
            screen.blit(ctx.title_background, (0, 0))
        else:
            screen.fill(ctx.colors["background"])

            ctx.draw_text(
                "Magic Academy",
                ctx.font_large,
                ctx.colors["gold"],
                350, 170
            )

        mouse_pos = pygame.mouse.get_pos()

        for name, rect in self.buttons.items():

            hovered = rect.collidepoint(mouse_pos) or name == tuple(self.buttons)[self.keyboard_index]

            if name == "continue":
                draw_etched_panel(screen, rect, selected=hovered)
            color = self.hover_color if hovered else self.normal_color

            # 文字置中於圖片按鈕外框
            ctx.draw_text(
                self.labels[name],
                ctx.font_medium,
                color,
                rect.centerx,
                rect.centery
            )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN:
            keys = tuple(self.buttons)
            if event.key in (pygame.K_UP, pygame.K_w):
                self.keyboard_index = (self.keyboard_index - 1) % len(keys)
                return None
            if event.key in (pygame.K_DOWN, pygame.K_s):
                self.keyboard_index = (self.keyboard_index + 1) % len(keys)
                return None
            if event.key in (pygame.K_RETURN, pygame.K_SPACE):
                selected = keys[self.keyboard_index]
                if selected == "continue":
                    return "load_slots"
                return "quit" if selected == "quit" else {
                    "start": "new_slots", "settings": "settings",
                    "credits": "credits",
                }[selected]
            if event.key == pygame.K_ESCAPE:
                return None  # Never abruptly quit from the title screen.
        if (
            event.type != pygame.MOUSEBUTTONDOWN
            or event.button != 1
        ):
            return None

        for index, (name, rect) in enumerate(self.buttons.items()):

            if rect.collidepoint(event.pos):
                self.keyboard_index = index

                if name == "quit":
                    return "quit"
                if name == "continue":
                    return "load_slots"

                return {
                    "start": "new_slots",
                    "settings": "settings",
                    "credits": "credits",
                }[name]

        return None
