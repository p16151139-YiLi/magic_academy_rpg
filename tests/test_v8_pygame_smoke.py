"""Actual Pygame dummy-display smoke test for current modular map contracts.

Exercises UI hit targets, equipment slots, quickbar, map layer loading and
pose-aware NPC rendering. The library intentionally has no occluder sprites:
its furniture is rendered through the independent furniture layer.
"""
import os, sys
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

pygame.init()
screen = pygame.display.set_mode((1280, 720))

try:
    from ui.player_menu import PlayerMenu
    from systems.quickbar import Quickbar
    from systems.map_manager import MapManager
    from systems.map_renderer import MapRenderer
    from systems.npc_sprite_library import NPCSpriteLibrary, TARGET_VISIBLE_HEIGHT

    menu = PlayerMenu(screen)
    bar = Quickbar()
    menu.inventory_panel.quickbar = bar
    menu.open(1)
    menu.draw()
    inv = menu.inventory_panel
    rect = menu.inventory_rect()

    # The visible back target MUST be the actual clickable back target.
    back = inv.areas[("back", None)]
    pt = (
        round(rect.x + (back.centerx * rect.width / inv.BASE_W)),
        round(rect.y + (back.centery * rect.height / inv.BASE_H)),
    )
    assert inv.get_hit(pt) == ("back", None)
    menu.handle_event(pygame.event.Event(
        pygame.MOUSEBUTTONDOWN, {"pos": pt, "button": 1}
    ))
    assert menu.tab == -1 and menu.opened, "背包返回要回到主選單，不能關掉遊戲"

    menu.open(1)
    menu.handle_key(pygame.K_ESCAPE)
    assert menu.tab == -1 and menu.opened, "Esc from inventory must return to menu"

    # Five graphical equipment slots must all be independently clickable.
    menu.open(1)
    menu.draw()
    for slot in ("weapon", "armor", "shoes", "ring", "medal"):
        q = inv.areas[("equipment", slot)]
        point = (
            round(rect.x + q.centerx * rect.width / inv.BASE_W),
            round(rect.y + q.centery * rect.height / inv.BASE_H),
        )
        assert inv.get_hit(point) == ("equipment", slot)

    # Runtime image load for the two stores and the modular library.
    manager = MapManager(ROOT)
    renderer = MapRenderer(ROOT)
    sprites = NPCSpriteLibrary()

    for mid in ("item_shop", "weapon_shop", "academy_library"):
        data = manager.load_map(mid)
        renderer.load(data)

        assert renderer.ground.get_size() == (data["width"], data["height"])
        assert len(renderer.occluders) == len(data.get("occluders", [])), mid
        assert len(renderer.furniture) == len(data.get("furniture", [])), mid
        assert len(renderer.decals) == len(data.get("decals", [])), mid

        # A map must expose its current foreground contract. The library uses
        # independent furniture/chairs rather than legacy occluder sprites.
        assert (
            renderer.occluders or renderer.furniture or renderer.decals
        ), (mid, "no foreground/furniture assets loaded")

        for npc in data["npcs"]:
            pose = npc.get("pose", "stand")
            direction = npc.get("facing", "down")
            sprites.preload(npc["sprite"], pose, direction)

            if pose == "sit":
                stage = pygame.Surface((180, 180), pygame.SRCALPHA)
                sprites.render(
                    stage, npc["sprite"], direction, False, 0,
                    90, 150, pose="sit"
                )
                bbox = stage.get_bounding_rect(min_alpha=25)
                assert TARGET_VISIBLE_HEIGHT - 2 <= bbox.height <= TARGET_VISIBLE_HEIGHT + 2, (
                    mid, npc["id"], bbox, TARGET_VISIBLE_HEIGHT
                )
            else:
                atlas = sprites.frames(npc["sprite"])
                assert len(atlas) == 4 and all(len(row) == 4 for row in atlas)

    bar.draw(screen)
    assert len(bar.rects) == 6
finally:
    pygame.quit()

print(
    "PASS: Pygame UI back/Esc, five clickable slots, quickbar, "
    "store occluders, modular library furniture, pose-aware NPC assets"
)
