import pygame
from scenes.scene_base import BaseScene
from ui.menu_art import draw_academy_backdrop, draw_arcane_star, draw_slider_knob, draw_etched_panel


class SettingsScene(BaseScene):

    PANEL = pygame.Rect(270, 90, 740, 550)

    SLIDER_X = 450
    SLIDER_WIDTH = 380
    MUSIC_Y = 300
    SFX_Y = 415

    def __init__(self, ctx):
        super().__init__(ctx)
        self.back_button = pygame.Rect(475, 515, 330, 62)

        self.dragging = None

        self.gold = (235, 190, 95)
        self.bright_gold = (255, 230, 120)
        self.white = (245, 240, 255)
        self.muted = (170, 175, 205)

    def draw_background(self):
        screen = self.ctx.screen
        draw_academy_backdrop(screen)

        draw_etched_panel(screen, self.PANEL)
        draw_arcane_star(screen, (640, 205), 16)

    def draw_slider(self, y, value, active=False):
        screen = self.ctx.screen

        value = max(0.0, min(1.0, float(value)))
        start = self.SLIDER_X
        knob_x = start + round(self.SLIDER_WIDTH * value)

        track = pygame.Rect(start, y-8, self.SLIDER_WIDTH, 16)
        draw_etched_panel(screen, track, selected=active)
        draw_slider_knob(screen, (knob_x, y), 34 if active else 27)

    def draw_button(self, rect, label, mouse):
        screen = self.ctx.screen
        hovered = rect.collidepoint(mouse)

        text_color = self.bright_gold if hovered else self.white
        draw_etched_panel(screen, rect, selected=hovered)

        self.ctx.draw_text(
            label,
            self.ctx.font_medium,
            text_color,
            rect.centerx,
            rect.centery
        )

    def draw(self):
        ctx = self.ctx
        mouse = pygame.mouse.get_pos()

        self.draw_background()

        ctx.draw_text(
            "遊戲設定",
            ctx.font_large,
            self.bright_gold,
            640, 155
        )

        ctx.draw_text(
            "音樂音量",
            ctx.font_medium,
            self.white,
            510, 250
        )

        ctx.draw_text(
            f"{round(ctx.music_volume * 100)}%",
            ctx.font_small,
            self.bright_gold,
            795, 250
        )

        music_hover = (
            self.dragging == "music"
            or (
                self.SLIDER_X - 20 <= mouse[0]
                <= self.SLIDER_X + self.SLIDER_WIDTH + 20
                and abs(mouse[1] - self.MUSIC_Y) <= 20
            )
        )

        self.draw_slider(
            self.MUSIC_Y,
            ctx.music_volume,
            music_hover
        )

        ctx.draw_text(
            "音效音量",
            ctx.font_medium,
            self.white,
            510, 365
        )

        ctx.draw_text(
            f"{round(ctx.sfx_volume * 100)}%",
            ctx.font_small,
            self.bright_gold,
            795, 365
        )

        sfx_hover = (
            self.dragging == "sfx"
            or (
                self.SLIDER_X - 20 <= mouse[0]
                <= self.SLIDER_X + self.SLIDER_WIDTH + 20
                and abs(mouse[1] - self.SFX_Y) <= 20
            )
        )

        self.draw_slider(
            self.SFX_Y,
            ctx.sfx_volume,
            sfx_hover
        )


        self.draw_button(
            self.back_button,
            "返回主選單",
            mouse
        )

    def slider_at(self, pos):
        x, y = pos

        if not (
            self.SLIDER_X - 20 <= x
            <= self.SLIDER_X + self.SLIDER_WIDTH + 20
        ):
            return None

        if abs(y - self.MUSIC_Y) <= 20:
            return "music"

        if abs(y - self.SFX_Y) <= 20:
            return "sfx"

        return None

    def update_slider(self, pos, slider):
        value = (pos[0] - self.SLIDER_X) / self.SLIDER_WIDTH
        value = max(0.0, min(1.0, value))

        if slider == "music":
            self.ctx.music_volume = value
            self.ctx.audio.set_music_volume(value)

        elif slider == "sfx":
            self.ctx.sfx_volume = value
            self.ctx.audio.set_sfx_volume(value)

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            self.ctx.save_settings()
            self.dragging = None
            return "title"



        if event.type == pygame.MOUSEBUTTONDOWN:
            if event.button != 1:
                return None

            slider = self.slider_at(event.pos)

            if slider is not None:
                self.dragging = slider
                self.update_slider(event.pos, slider)
                return None


            if self.back_button.collidepoint(event.pos):
                self.ctx.save_settings()
                return "title"

        elif event.type == pygame.MOUSEMOTION:
            if self.dragging and event.buttons[0]:
                self.update_slider(event.pos, self.dragging)

        elif event.type == pygame.MOUSEBUTTONUP:
            if event.button == 1 and self.dragging:
                self.update_slider(event.pos, self.dragging)
                self.dragging = None
                self.ctx.save_settings()

        return None
