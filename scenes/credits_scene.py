import pygame
from scenes.scene_base import BaseScene
from ui.menu_art import draw_academy_backdrop, draw_etched_panel, draw_arcane_star


class CreditsScene(BaseScene):

    def __init__(self, ctx):
        super().__init__(ctx)

        self.panel = pygame.Rect(280, 95, 720, 540)
        self.back_button = pygame.Rect(475, 545, 330, 58)

        self.gold = (235, 190, 95)
        self.bright_gold = (255, 225, 110)
        self.white = (245, 240, 255)
        self.gray = (170, 180, 205)

    def draw(self):
        ctx = self.ctx
        screen = ctx.screen
        mouse = pygame.mouse.get_pos()

        draw_academy_backdrop(screen)

        draw_etched_panel(screen, self.panel)

        ctx.draw_text(
            "製作團隊",
            ctx.font_large,
            self.bright_gold,
            640, 165
        )

        draw_arcane_star(screen, (640, 220), 22)

        ctx.draw_text(
            "Magic Academy",
            ctx.font_large,
            self.white,
            640, 285
        )

        ctx.draw_text(
            "The Lost Ancient Magic",
            ctx.font_medium,
            self.bright_gold,
            640, 332
        )

        ctx.draw_text(
            "魔法學院 RPG",
            ctx.font_medium,
            self.white,
            640, 395
        )

        ctx.draw_text(
            "Version 0.1.0",
            ctx.font_small,
            self.gray,
            640, 455
        )

        hovered = self.back_button.collidepoint(mouse)

        draw_etched_panel(screen, self.back_button, selected=hovered)

        ctx.draw_text(
            "返回主選單",
            ctx.font_medium,
            self.bright_gold if hovered else self.white,
            self.back_button.centerx,
            self.back_button.centery
        )

    def handle_event(self, event):
        if event.type == pygame.KEYDOWN and event.key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
            return "title"
        if (
            event.type == pygame.MOUSEBUTTONDOWN
            and event.button == 1
        ):
            if self.back_button.collidepoint(event.pos):
                return "title"

        return None
