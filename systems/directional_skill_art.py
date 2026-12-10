"""Draw transparent four-facing skill atlases at their gameplay anchors."""
from functools import lru_cache
import json
import math
from pathlib import Path

import pygame

from systems.remaining_skill_art import FACES, RemainingSkillArtwork

ROOT = Path(__file__).resolve().parents[1] / 'assets/effects/skills/directional'
CELL = 128
FRAMES = 8
AI_ROOT = ROOT / 'ai'
AI_ATLASES = json.loads((AI_ROOT / 'manifest.json').read_text(encoding='utf-8'))


class DirectionalSkillArtwork:
    @staticmethod
    @lru_cache(maxsize=12)
    def _load(name):
        metadata = AI_ATLASES.get(name)
        folder = AI_ROOT if metadata else ROOT
        count = metadata['frames_per_direction'] if metadata else FRAMES
        path = folder / f'{name}.png'
        sheet = pygame.image.load(str(path)).convert_alpha()
        if sheet.get_size() != (count * CELL, len(FACES) * CELL):
            raise ValueError(f'Invalid four-direction skill atlas: {path}')
        return tuple(
            tuple(sheet.subsurface((frame * CELL, row * CELL, CELL, CELL))
                  for frame in range(count))
            for row in range(len(FACES))
        )

    def frame(self, name, direction, elapsed, duration, *, loop=False):
        face = RemainingSkillArtwork.cardinal(direction)
        frames = self._load(name)[FACES.index(face)]
        count = len(frames)
        index = max(0, int(elapsed / duration * count))
        index = index % count if loop else min(count - 1, index)
        return frames[index]

    def draw(self, screen, camera, name, position, direction, elapsed, duration, size, *, loop=False):
        frame = self.frame(name, direction, elapsed, duration, loop=loop)
        frame = pygame.transform.smoothscale(frame, (size, size))
        point = camera.world_to_screen(*position)
        screen.blit(frame, frame.get_rect(center=point))

    def draw_binding(self, screen, camera, effect):
        start, end = effect['start'], effect['end']
        direction = effect['direction']
        dx, dy = end[0] - start[0], end[1] - start[1]
        length = math.hypot(dx, dy)
        if length < 1:
            return
        face = RemainingSkillArtwork.cardinal(direction)
        image = self.frame('guardian_binding', direction, effect['elapsed'], .30)
        # Rotate the selected cardinal row back to horizontal before sizing the
        # chain to the hit segment, then point it along the actual collision ray.
        angle = {'right': 0, 'down': 90, 'left': 180, 'up': -90}[face]
        image = pygame.transform.rotate(image, angle)
        image = image.subsurface(image.get_bounding_rect(min_alpha=25))
        width = max(8, round(effect['width'] * .7))
        span = round(length)
        native_span = max(1, round(image.get_width() * width / image.get_height()))
        count = max(1, round(span / native_span))
        segment = pygame.transform.smoothscale(image, (math.ceil(span / count), width))
        chain = pygame.Surface((span, width), pygame.SRCALPHA)
        for index in range(count):
            chain.blit(segment, (round(index * span / count), 0))
        image = pygame.transform.rotate(chain, -math.degrees(math.atan2(dy, dx)))
        point = camera.world_to_screen((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        screen.blit(image, image.get_rect(center=point))
