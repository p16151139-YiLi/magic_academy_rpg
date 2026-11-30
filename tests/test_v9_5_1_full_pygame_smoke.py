"""Run in Colab before build: draw all seven maps, NPCs, every player UI tab.

Requires pygame-ce; a failure must stop deployment, not be silently skipped.
Standing/roaming sprites use the 15 audited four-direction atlases. Seated
placements use their dedicated full-body seated PNGs and chair-facing contract.
"""
import os, sys, json
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
pygame.init()
screen = pygame.display.set_mode((1280, 720))

try:
    font_path = ROOT / "assets/fonts/NotoSansTC-Regular.ttf"
    small = pygame.font.Font(str(font_path), 20)
    medium = pygame.font.Font(str(font_path), 28)
    large = pygame.font.Font(str(font_path), 42)

    def draw_text(value, font, color, x, y, center=True):
        surf = font.render(str(value), True, color)
        dst = surf.get_rect()
        if center:
            dst.center = (x, y)
        else:
            dst.topleft = (x, y)
        screen.blit(surf, dst)

    ctx = SimpleNamespace(
        screen=screen, font_small=small, font_medium=medium,
        font_large=large, draw_text=draw_text,
        selected_class_id="balanced_mage"
    )

    from scenes.game_scene import GameScene
    from systems.npc_sprite_library import (
        NPCSpriteLibrary, TARGET_VISIBLE_HEIGHT, DIRECTION_MANIFEST
    )

    scene = GameScene(ctx)
    sprite_lib = NPCSpriteLibrary()

    npc_specs = {}
    for path in (ROOT / "data/maps").glob("*.json"):
        data = json.loads(path.read_text(encoding="utf-8"))
        for npc in data.get("npcs", []):
            sprite = npc["sprite"]
            pose = npc.get("pose", "stand")
            direction = npc.get("facing", "down")
            previous = npc_specs.get(sprite)
            spec = (pose, direction)
            assert previous in (None, spec), (sprite, previous, spec)
            npc_specs[sprite] = spec

    assert len(npc_specs) == 16, len(npc_specs)
    atlas_names = {
        name for name, entry in DIRECTION_MANIFEST["sprites"].items()
        if entry.get("mode") == "four_direction_atlas"
    }
    seated_only_names = {
        name for name, entry in DIRECTION_MANIFEST["sprites"].items()
        if entry.get("mode") == "seated_only"
    }
    assert len(atlas_names) == 15, atlas_names
    assert seated_only_names == {"npc_selena"}, seated_only_names

    # Validate every one of the 15 four-direction atlases, including the
    # original atlases retained for Cora/Leo as standing classroom students.
    for sprite in sorted(atlas_names):
        atlas = sprite_lib.frames(sprite)
        assert len(atlas) == 4 and all(len(row) == 4 for row in atlas)
        for facing in ("down", "left", "right", "up"):
            stage = pygame.Surface((180, 180), pygame.SRCALPHA)
            sprite_lib.render(stage, sprite, facing, True, 2, 90, 145)
            bbox = stage.get_bounding_rect(min_alpha=25)
            assert bbox.height >= 55 and bbox.width > 0, (sprite, facing, bbox)

    seated_placements = 0
    standing_placements = 0
    for sprite, (pose, direction) in sorted(npc_specs.items()):
        sprite_lib.preload(sprite, pose, direction)
        if pose == "sit":
            seated_placements += 1
            stage = pygame.Surface((200, 180), pygame.SRCALPHA)
            sprite_lib.render(
                stage, sprite, direction, False, 0, 100, 150,
                pose="sit"
            )
            bbox = stage.get_bounding_rect(min_alpha=25)
            assert TARGET_VISIBLE_HEIGHT - 2 <= bbox.height <= TARGET_VISIBLE_HEIGHT + 2, (
                sprite, "seated visible height", bbox, TARGET_VISIBLE_HEIGHT
            )
            assert bbox.width > 0, (sprite, "empty seated sprite")
        else:
            standing_placements += 1
            assert sprite_lib.frames(sprite), (sprite, "standing atlas missing")

    assert seated_placements == 1, seated_placements
    assert standing_placements == 15, standing_placements
    print(
        "PASS NPC contract:",
        len(atlas_names), "direction atlases;",
        len(seated_only_names), "seated-only profile;",
        seated_placements, "seated placements;",
        standing_placements, "standing/roaming placements"
    )

    for map_id in (
        "academy_entrance", "academy_hall", "academy_library",
        "academy_classroom", "item_shop", "weapon_shop"
    ):
        scene.map_id = map_id
        scene.map_data = scene.map_manager.load_map(map_id)
        scene.map_loaded = False
        scene._load_error = ""
        scene._draw_error = ""
        scene._loading_map_ref = None
        scene._loading_npc_queue = []
        spawn = scene.map_manager.get_spawn()
        scene.player.controller.teleport(*spawn)
        scene.player_world.update_camera()

        for _ in range(125):
            scene.update(1 / 60)
            scene.draw()
            assert not scene._load_error, (map_id, "load", scene._load_error)
            assert not scene._draw_error, (map_id, "draw", scene._draw_error)
            if scene.map_loaded:
                break

        assert scene.map_loaded, f"{map_id}: loading timed out"
        scene.draw()
        assert not scene._draw_error, (map_id, scene._draw_error)

        for tab in range(len(scene.player_menu.TABS)):
            scene.player_menu.open(tab)
            scene.draw()
            assert not scene._draw_error, (map_id, "player tab", tab, scene._draw_error)

        scene.player_menu.close()
        if scene.npc_shop.npcs():
            npc = scene.npc_shop.npcs()[0]
            scene.player.controller.teleport(*npc["position"])
            scene.npc_shop.interact()
            if scene.npc_shop.dialogue:
                scene.draw()
                assert not scene._draw_error, (map_id, "NPC overlay", scene._draw_error)
                scene.npc_shop.dialogue = None
            if npc.get("shop"):
                scene.npc_shop.shop = npc["shop"]
                scene.draw()
                assert not scene._draw_error, (map_id, "shop overlay", scene._draw_error)
                scene.npc_shop.shop = None

        print("PASS Pygame draw and all player menu pages:", map_id)

    # A draw failure should show a functional recovery screen, not freeze forever.
    scene._draw_error = "Synthetic drawing problem"
    scene.draw()
    scene.handle_event(pygame.event.Event(
        pygame.KEYDOWN, {"key": pygame.K_r, "unicode": "r"}
    ))
    assert not scene._draw_error

finally:
    pygame.quit()

print(
    "PASS Pygame runtime: seven maps, all NPC pose contracts, "
    "all menu pages, overlays and recovery"
)
