"""V9.6.1 regression: chair PNG alpha works before/after display creation.

This intentionally first tests the state that previously triggered
pygame.error: cannot convert without pygame.display initialized.
"""
import os, sys, json
from pathlib import Path
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
import pygame
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from systems.chair_system import ChairSystem

pygame.quit()
assert not pygame.display.get_init()
chairs = ChairSystem(ROOT)
entries = []
for mid, expected in (("academy_classroom", 12), ("academy_library", 8)):
    data = json.loads((ROOT / "data/maps" / f"{mid}.json").read_text(encoding="utf-8"))
    assert len(data["chairs"]) == expected
    entries += data["chairs"]

# No screen: PNG transparency must remain intact, and no convert_alpha error.
for chair in entries:
    image = chairs.image(chair)
    assert image.get_size() == (int(chair["width"]), int(chair["height"]))
    assert image.get_at((0, 0)).a == 0
    assert image.get_bounding_rect(min_alpha=10).width > 0
assert len(chairs.cache) > 0

# Dummy screen: a new display-converted copy should be cached and rendered.
pygame.init()
screen = pygame.display.set_mode((320, 240))
for chair in entries:
    image = chairs.image(chair)
    assert image.get_at((0, 0)).a == 0
    assert image.get_bounding_rect(min_alpha=10).width > 0
    screen.blit(image, (0, 0))
assert any(key[-1] for key in chairs.cache)
assert any(not key[-1] for key in chairs.cache)
pygame.quit()

# Closing display and loading again must also be supported.
image = ChairSystem(ROOT).image(entries[0])
assert image.get_at((0,0)).a == 0
print("PASS V9.6.1: 16 chair images, alpha and draw before/after display lifecycle")
