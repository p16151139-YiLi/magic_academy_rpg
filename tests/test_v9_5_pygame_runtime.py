"""Run in Colab before deploy: real SDL sprite rendering and current foot collisions.

The former hard-coded T-shelf coordinate belonged to a superseded library map.
This test now measures the actual V9.7 modular furniture footprint from JSON,
checks that the player stops at a real table collider, and verifies the open
lower passage remains traversable.
"""
import os, sys
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
pygame.init()
screen = pygame.display.set_mode((1280, 720))

try:
    from systems.npc_sprite_library import NPCSpriteLibrary, TARGET_VISIBLE_HEIGHT
    from systems.player_controller import PlayerController
    from systems.map_manager import MapManager
    from systems.furniture_geometry import furniture_world_rects
    from systems.npc_ai.ai_controller import Agent

    sprites = NPCSpriteLibrary()
    for sprite in (
        "npc_erin_wavy", "npc_guard_cap",
        "npc_rain_tousled", "npc_mira_teal_waves"
    ):
        sheet = sprites.frames(sprite)
        assert len(sheet) == 4 and all(len(row) == 4 for row in sheet)
        assert all(
            row[0].get_bounding_rect(min_alpha=25).height >= 55
            for row in sheet
        )
        for direction in ("down", "left", "right", "up"):
            stage = pygame.Surface((200, 170), pygame.SRCALPHA)
            sprites.render(stage, sprite, direction, True, 1, 100, 147, 1.0)
            bbox = stage.get_bounding_rect(min_alpha=25)
            assert TARGET_VISIBLE_HEIGHT - 2 <= bbox.height <= TARGET_VISIBLE_HEIGHT + 2, (
                sprite, direction, bbox, TARGET_VISIBLE_HEIGHT
            )
            assert abs(bbox.bottom - 147) <= 2, (sprite, direction, bbox)

    manager = MapManager(ROOT)
    library = manager.load_map("academy_library")
    collisions = [pygame.Rect(*r) for r in manager.get_collisions()]

    # Use the current independent reading table, not an obsolete T-shelf.
    table = next(
        item for item in library["furniture"]
        if item["id"] == "library_reading_table_left"
    )
    table_colliders = [
        pygame.Rect(*rect) for rect in furniture_world_rects(table)
    ]
    assert table_colliders, ("table has no segmented collision", table["id"])
    obstacle = table_colliders[0]
    assert obstacle in collisions, ("table collider missing from live map", obstacle)

    class Keys:
        def __init__(self, *pressed):
            self.pressed = set(pressed)

        def __getitem__(self, key):
            return key in self.pressed

    # Approach the real first segmented collider from its left side.
    controller = PlayerController(obstacle.left - 20, obstacle.centery)
    assert not controller.rect.colliderect(obstacle)
    for _ in range(45):
        controller.update(1 / 60, collisions, Keys(pygame.K_d))
    assert controller.rect.right <= obstacle.left, controller.rect
    assert obstacle.left - controller.rect.right <= 1, (
        "Player should stop at the actual table footprint",
        controller.rect, obstacle
    )

    # The lower passage below the reading tables remains walkable.
    controller.teleport(835, 780)
    for _ in range(10):
        controller.update(1 / 60, collisions, Keys(pygame.K_d))
    assert controller.rect.centerx >= 850, controller.rect

    # The library entrance approach remains free for the player's foot collider.
    controller.teleport(838, 752)
    assert not any(controller.rect.colliderect(r) for r in collisions)

    npc = {
        "id": "direction_test", "role": "visitor",
        "position": [500, 500], "area": [400, 400, 620, 620],
        "speed": 60
    }
    agent = Agent(npc, "academy_hall", [500, 500])
    agent.route = [pygame.Vector2(550, 500)]
    agent.update(1 / 30, [], pygame.Rect(0, 0, 1300, 900))
    assert agent.moving and agent.direction == "right", agent.direction
    agent.route = [pygame.Vector2(450, 500)]
    agent.update(1 / 30, [], pygame.Rect(0, 0, 1300, 900))
    assert agent.moving and agent.direction == "left", agent.direction

finally:
    pygame.quit()

print(
    f"PASS current modular library: four NPC atlases at {TARGET_VISIBLE_HEIGHT}px, "
    "real segmented table collision, open lower passage, free entrance and AI facing"
)
