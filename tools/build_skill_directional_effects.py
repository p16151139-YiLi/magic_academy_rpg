"""Build transparent, effect-only four-facing atlases for missing skill cues."""
from math import cos, pi, sin
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1] / 'assets/effects/skills/directional'
SIZE = 128
FRAMES = 8
FACES = ((0, 1), (-1, 0), (1, 0), (0, -1))
PALETTES = {
    'explosive_flight': (255, 103, 34),
    'explosive_impact': (255, 126, 44),
    'guardian_slash': (255, 203, 96),
    'guardian_lightning': (145, 200, 255),
    'guardian_binding': (173, 108, 255),
    'mirror_departure': (95, 193, 255),
    'mirror_landing': (146, 234, 255),
    'mental_strength': (120, 215, 255),
    'meteor_target': (255, 177, 100),
    'arrow_wake': (126, 216, 255),
}


def render(name, face, frame):
    image = Image.new('RGBA', (SIZE, SIZE))
    paint = ImageDraw.Draw(image)
    p = frame / (FRAMES - 1)
    opacity = round(245 * (1 - .87 * p))
    color = (*PALETTES[name], opacity)
    light = (255, 244, 213, opacity)
    dx, dy = FACES[face]

    def point(forward, lateral):
        return (round(64 + dx * forward - dy * lateral),
                round(64 + dy * forward + dx * lateral))

    def line(points, fill=color, width=2):
        paint.line([point(*p) for p in points], fill=fill, width=width, joint='curve')

    def shard(forward, lateral, length, width):
        paint.polygon([point(forward + length, lateral),
                       point(forward, lateral + width),
                       point(forward - length, lateral),
                       point(forward, lateral - width)], fill=color)
        line([(forward - length / 2, lateral), (forward + length, lateral)], light)

    if name in ('explosive_flight', 'arrow_wake'):
        flight = name == 'explosive_flight'
        if flight:
            shard(12, 0, 17, 9)
        for i in range(4 if flight else 3):
            side = (-1) ** i * (4 + i * 3)
            trail = -10 - i * 6 - (frame + face * 2 + 3 * i) % 9
            line([(trail - (10 if flight else 16), side * 1.4),
                  (trail, side), (trail + 9, side * .55)], width=3 if i == 0 else 1)
    elif name == 'guardian_slash':
        # Wide crescent forward of the caster, with short directional sparks.
        arc = [(15 + (26 + 12 * p) * cos(a), (28 + 16 * p) * sin(a))
               for a in [(-1.24 + i * .124) for i in range(21)]]
        line(arc, width=7)
        line([(f + 2, s) for f, s in arc], light, 2)
        for i in range(4):
            shard(26 + 16 * p + i * 4, (-1) ** i * (16 + i * 6), 4, 1.5)
    elif name == 'guardian_lightning':
        # Sky-to-ground strike stays vertical. Its floor forks face the cast.
        paint.line([(63, 5), (72, 21), (57, 37), (67, 48), (64, 64)],
                   fill=color, width=7)
        paint.line([(63, 5), (72, 21), (57, 37), (67, 48), (64, 64)],
                   fill=light, width=2)
        for side in (-1, 1):
            line([(0, 0), (11, side * 7), (19, side * 4),
                  (31 + 13 * p, side * 15)], width=3)
        shard(30 + 13 * p, 0, 5, 4)
    elif name == 'guardian_binding':
        # Chain links follow the collision beam from its own origin.
        for f in (-38, -19, 0, 19, 38):
            line([(f - 9, 0), (f - 4, -8), (f + 6, -8),
                  (f + 10, 0), (f + 5, 8), (f - 5, 8), (f - 9, 0)], width=3)
        line([(-53, 0), (53, 0)], light, 1)
        shard(-23 + frame * 6, 0, 6, 3)
    else:
        radius = 14 + 29 * (1 - p if name == 'mirror_landing' else p)
        ring = [(radius * cos(i * pi / 16), radius * sin(i * pi / 16) * .63)
                for i in range(33)]
        line(ring, width=3)
        for i in range(5):
            a = i * 2 * pi / 5
            shard(radius * cos(a) + i * 2, radius * sin(a) * .83, 4 + i % 2, 2)
        if name.startswith('mirror_'):
            sign = -1 if name == 'mirror_departure' else 1
            for i in range(3):
                side = (i - 1) * 11
                line([(sign * 14, side), (sign * (27 + p * 19), side * .9)], light, 3)
        elif name == 'explosive_impact':
            for i in range(7):
                a = i * 2 * pi / 7
                line([(9 * cos(a), 9 * sin(a)),
                      (radius * cos(a) + 12, radius * sin(a))], light, 3)
        else:
            shard(radius + 5, 0, 7, 5)
    glow = image.filter(ImageFilter.GaussianBlur(4))
    return Image.alpha_composite(glow, image)


def main():
    ROOT.mkdir(parents=True, exist_ok=True)
    for name in PALETTES:
        sheet = Image.new('RGBA', (SIZE * FRAMES, SIZE * len(FACES)))
        for row in range(len(FACES)):
            for frame in range(FRAMES):
                sheet.paste(render(name, row, frame), (frame * SIZE, row * SIZE))
        sheet.save(ROOT / f'{name}.png', optimize=True)


if __name__ == '__main__':
    main()
