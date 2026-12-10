"""Exercise the real title, opening maps, quest, and continue flow with SDL."""
from pathlib import Path
import runpy
import tempfile
import unittest
from unittest.mock import patch

import pygame
import settings
from scenes.scene_manager import SceneManager
from systems import save_store
from systems.academy_objective import investigation_step


class OpeningSDLTests(unittest.TestCase):
    def test_new_game_quest_and_continue(self):
        root = Path(__file__).resolve().parents[1]
        original_draw = SceneManager.draw
        steps = iter(('title', 'save_slots', 'class_selection', 'academy_entrance',
                      'academy_hall', 'academy_library', 'academy_hall',
                      'title', 'save_slots', 'academy_hall'))
        step = next(steps)
        frames = 0
        saved_position = None

        def key(code):
            pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=code))

        def click(point):
            pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=point))

        def converse(game, npc_id):
            shop = game.npc_shop
            npc = next(npc for npc in shop.npcs() if npc['id'] == npc_id)
            x, y = shop.pos(npc)
            game.player.controller.teleport(int(x), int(y) + 28)
            game.player_world.update_camera()
            self.assertTrue(shop.interact())
            self.assertEqual(shop.dialogue['npc']['id'], npc_id)
            for _ in shop.dialogue['lines']:
                shop.handle_key(pygame.K_RETURN)
            shop.handle_key(pygame.K_RETURN)
            self.assertEqual(shop.dialogue['mode'], 'reply')
            shop.handle_key(pygame.K_ESCAPE)

        def render_journal(scene):
            scene.player_menu.open(tab=3)
            scene.draw()
            self.assertFalse(scene._draw_error)
            scene.player_menu.close()

        def draw(manager):
            nonlocal frames, step, saved_position
            frames += 1
            self.assertLess(frames, 420, f'Opening stalled at {step}')
            original_draw(manager)
            name = manager.current_scene_name
            scene = manager.current_scene
            if name == 'game':
                self.assertFalse(scene._load_error or scene._draw_error)
                if not scene.map_loaded:
                    return
                name = scene.map_id
            if name != step:
                return
            if name == 'title':
                if saved_position is None:
                    key(pygame.K_RETURN)
                else:
                    click(scene.buttons['continue'].center)
            elif name == 'save_slots':
                if saved_position is None:
                    self.assertEqual(scene.occupied, [False] * 3)
                key(pygame.K_RETURN)
            elif name == 'class_selection':
                key(pygame.K_RETURN)
            elif name == 'academy_entrance':
                render_journal(scene)
                self.assertEqual(scene.combat_skills.snapshot['player']['class_id'], 'ranged_mage')
                self.assertEqual(scene.combat_skills.stats()['max_mp'], 80)
                self.assertFalse(scene.combat_skills._can('ranged_meteor'))
                self.assertIn('古代魔法調查', scene.combat_skills.notice)
                scene.player_world.transition('to_hall')
            elif name == 'academy_library':
                converse(scene, 'isaac')
                self.assertEqual(investigation_step(scene.npc_shop.quests)[0], '待回報')
                scene.player_world.transition('to_hall')
            elif saved_position is not None:
                self.assertEqual(scene.player.rect.center, saved_position)
                self.assertTrue(scene.combat_skills.level('magic_bolt'))
                self.assertEqual(investigation_step(scene.npc_shop.quests)[0], '已完成')
                pygame.event.post(pygame.event.Event(pygame.QUIT))
            elif scene.npc_shop.quests.get('ancient_record_clue'):
                converse(scene, 'edwin')
                self.assertEqual(investigation_step(scene.npc_shop.quests)[0], '已完成')
                self.assertTrue(scene.combat_skills.level('magic_bolt'))
                saved_position = scene.player.rect.center
                click(scene.back_button.center)
            else:
                converse(scene, 'edwin')
                self.assertEqual(investigation_step(scene.npc_shop.quests)[0], '進行中')
                render_journal(scene)
                scene.player_world.transition('library_portal')
            step = next(steps, None)

        with tempfile.TemporaryDirectory() as directory:
            save_dir = Path(directory)
            settings_file = save_dir / 'user_settings.json'
            settings_file.write_text('{"music_volume": null}', encoding='utf-8')
            with (patch.object(save_store, 'desktop_data_dir', return_value=save_dir),
                  patch.object(save_store, '_active_slot', 1),
                  patch.object(settings, 'USER_SETTINGS_PATH', settings_file),
                  patch.object(SceneManager, 'draw', draw)):
                runpy.run_path(str(root / 'main.py'), run_name='__main__')
        self.assertIsNone(step)
