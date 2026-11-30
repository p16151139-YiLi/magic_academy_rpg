"""Check data-referenced assets and decode the game's image files with SDL."""
import json
import os
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
import pygame

ROOT = Path(__file__).resolve().parents[1]


def references(value):
    if isinstance(value, dict):
        for item in value.values():
            yield from references(item)
    elif isinstance(value, list):
        for item in value:
            yield from references(item)
    elif isinstance(value, str) and value.startswith('assets/'):
        yield value


def main():
    pygame.display.init()
    try:
        data = [json.loads(p.read_text(encoding='utf-8')) for p in (ROOT / 'data').rglob('*.json')]
        paths = {path for value in data for path in references(value)}
        missing = sorted(path for path in paths if not (ROOT / path).is_file())
        if missing:
            raise SystemExit('Missing assets:\n' + '\n'.join(missing))

        images = sorted(p for p in (ROOT / 'assets').rglob('*')
                        if p.suffix.lower() in ('.png', '.jpg', '.jpeg', '.webp'))
        for path in images:
            pygame.image.load(str(path))
        print(f'PASS: {len(paths)} asset references and {len(images)} decoded image files')
    finally:
        pygame.display.quit()


if __name__ == '__main__':
    main()
