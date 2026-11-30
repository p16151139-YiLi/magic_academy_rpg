"""Generated backdrop shared by the academy's secondary menus."""
from functools import lru_cache
from pathlib import Path

import pygame

ART = Path(__file__).resolve().parents[1] / 'assets/ui/menu'


@lru_cache(maxsize=4)
def _backdrop(size):
    image = pygame.image.load(str(ART / 'academy_backdrop.jpg')).convert()
    return pygame.transform.smoothscale(image, size)


def draw_academy_backdrop(screen):
    screen.blit(_backdrop(screen.get_size()), (0, 0))


@lru_cache(maxsize=16)
def _star(size):
    image = pygame.image.load(str(ART / 'arcane_star.png')).convert_alpha()
    return pygame.transform.smoothscale(image, (size, size))


def draw_arcane_star(screen, center, size):
    image = _star(size)
    screen.blit(image, image.get_rect(center=center))


@lru_cache(maxsize=4)
def _slider_knob(size):
    image = pygame.image.load(str(ART / 'slider_knob.png')).convert_alpha()
    return pygame.transform.smoothscale(image, (size, size))


def draw_slider_knob(screen, center, size):
    image = _slider_knob(size)
    screen.blit(image, image.get_rect(center=center))


@lru_cache(maxsize=24)
def _etched_panel(size, selected, edge):
    image = pygame.image.load(str(ART / 'etched_panel.png')).convert_alpha()
    source = image
    width, height = size
    image = pygame.Surface(size, pygame.SRCALPHA)
    source_border = 28
    border = min(edge, width // 3, height // 3)
    sx = (0, source_border, source.get_width() - source_border, source.get_width())
    sy = (0, source_border, source.get_height() - source_border, source.get_height())
    dx = (0, border, width - border, width)
    dy = (0, border, height - border, height)
    for x in range(3):
        for y in range(3):
            src = pygame.Rect(sx[x], sy[y], sx[x+1]-sx[x], sy[y+1]-sy[y])
            target = pygame.Rect(dx[x], dy[y], dx[x+1]-dx[x], dy[y+1]-dy[y])
            if target.width and target.height:
                piece = pygame.transform.smoothscale(source.subsurface(src), target.size)
                image.blit(piece, target)
    if not selected:
        image.fill((194, 194, 214, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return image


def draw_etched_panel(screen, rect, *, selected=True, edge=28):
    screen.blit(_etched_panel(rect.size, selected, edge), rect)


@lru_cache(maxsize=48)
def _meter(size, color):
    image = pygame.image.load(str(ART / 'enamel_meter.png')).convert_alpha()
    image = pygame.transform.smoothscale(image, size)
    image.fill((*color, 255), special_flags=pygame.BLEND_RGBA_MULT)
    return image


def draw_meter(screen, rect, fraction, color=(255, 255, 255)):
    if rect.width <= 0 or rect.height <= 0:
        return
    screen.blit(_meter(rect.size, (65, 65, 80)), rect)
    width = round(rect.width * max(0.0, min(1.0, fraction)))
    if width:
        image = _meter(rect.size, color)
        screen.blit(image, rect, (0, 0, width, rect.height))
