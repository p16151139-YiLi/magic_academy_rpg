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
from systems.directional_skill_art import AI_ATLASES, DirectionalSkillArtwork, FACES
from tools.build_skill_directional_effects import PALETTES
from systems.quest_journal import RUINS_WARDS, ruins_ward_status


class OpeningSDLTests(unittest.TestCase):
    def test_new_effect_atlases_have_four_distinct_visible_rows(self):
        pygame.display.init()
        pygame.display.set_mode((32, 32))
        self.addCleanup(pygame.display.quit)
        art = DirectionalSkillArtwork()
        for name in PALETTES:
            with self.subTest(name=name):
                rows = art._load(name)
                self.assertEqual(len(rows), len(FACES))
                if name in AI_ATLASES:
                    self.assertEqual(AI_ATLASES[name]['source'], 'OpenAI ImageGen')
                    self.assertTrue(all(len(row) == 4 for row in rows))
                self.assertTrue(all(frame.get_bounding_rect(min_alpha=20).width
                                    for row in rows for frame in row))
                self.assertEqual(len({
                    b''.join(pygame.image.tobytes(frame, 'RGBA') for frame in row)
                    for row in rows
                }), 4)


    def test_new_game_quest_and_continue(self):
        root = Path(__file__).resolve().parents[1]
        original_draw = SceneManager.draw
        steps = iter(('title', 'save_slots', 'class_selection', 'academy_entrance',
                      'academy_hall', 'academy_library', 'academy_hall',
                      'title', 'save_slots', 'academy_hall', 'academy_entrance',
                      'runestone_meadow', 'ancient_ruins', 'runestone_meadow', 'ancient_ruins'))
        step = next(steps)
        frames = 0
        saved_position = None
        ruins_visits = 0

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
            nonlocal frames, step, saved_position, ruins_visits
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
            elif name == 'academy_entrance' and saved_position is not None:
                combat = scene.combat_skills
                player = combat.progress.reload()
                player['hidden_skills'].append('star_resonance')
                combat.progress.save()
                origin = scene.player.rect.center
                for face in ('down', 'left', 'right', 'up'):
                    scene.player.controller.teleport(*origin)
                    scene.player.controller.direction = face
                    combat.cooldowns.pop('mirror_step', None)
                    combat.effects.clear()
                    with (patch.object(scene.player_world, 'get_obstacles', return_value=[]),
                          patch.object(scene.player_world, 'get_extra_movement_obstacles', return_value=[]),
                          patch.object(scene.npc_shop, 'npc_obstacles', return_value=[])):
                        scene._cast_mirror_step()
                    self.assertNotEqual(scene.player.rect.center, origin)
                    self.assertEqual([(fx['sid'], fx['direction']) for fx in combat.effects],
                                     [('mirror_departure', face), ('mirror_landing', face)])
                    scene.draw()
                    self.assertFalse(scene._draw_error)
                player = combat.progress.reload()
                player['skill_levels']['ranged_explosive_bolt'] = 1
                combat.progress.save()
                for dx, dy in ((0, 1), (-1, 0), (1, 0), (0, -1)):
                    player = combat.progress.reload()
                    player['mp'] = player['max_mp']
                    combat.progress.save()
                    combat.refresh()
                    combat.cooldowns.clear()
                    combat.action_lock = 0
                    combat.effects.clear()
                    target_pos = (origin[0] + dx * 75, origin[1] + dy * 75)
                    target = {'hp': 1000, 'position': target_pos, 'radius': 18}
                    self.assertTrue(combat.cast('ranged_explosive_bolt', aim=target_pos,
                                                position=origin, obstacles=[], targets=[target]))
                    for _ in range(30):
                        combat.update(1 / 60, position=origin, obstacles=[], targets=[target])
                        impact = next((fx for fx in combat.effects
                                       if fx['sid'] == 'explosive_impact'), None)
                        if impact:
                            break
                    self.assertIsNotNone(impact)
                    self.assertEqual(impact['direction'], (dx, dy))
                    self.assertLess(target['hp'], 1000)
                scene.player_world.transition('ancient_ruins_path')
            elif name == 'runestone_meadow':
                self.assertEqual(len(scene.enemies), 12)
                scene.player_world.transition('to_ruins')
            elif name == 'ancient_ruins':
                ruins_visits += 1
                self.assertEqual(len(scene.enemies), 14)
                wards = {enemy.ruins_ward: enemy for enemy in scene.enemies if enemy.ruins_ward}
                self.assertEqual(set(wards), set(RUINS_WARDS))
                door = next(exit for exit in scene.map_data['exits'] if exit['target'] == 'gatekeeper_vault')
                self.assertFalse(scene.player_world.is_exit_unlocked(door))
                if ruins_visits == 1:
                    self.assertEqual(ruins_ward_status(scene.npc_shop.quests)[0], 0)
                    targets = ['west']
                else:
                    self.assertEqual(ruins_ward_status(scene.npc_shop.quests)[0], 1)
                    targets = ['west', 'east', 'north']
                for target in targets:
                    enemy = wards[target]
                    enemy.hp = 0
                    scene.enemy_system._record_death(enemy)
                if ruins_visits == 1:
                    self.assertFalse(scene.player_world.is_exit_unlocked(door))
                    scene.player_world.transition('to_meadow')
                else:
                    self.assertTrue(scene.player_world.is_exit_unlocked(door))
                    self.assertEqual(ruins_ward_status(scene.npc_shop.quests)[0], 3)
                    pygame.event.post(pygame.event.Event(pygame.QUIT))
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
                scene.player_world.transition('to_entrance')
            elif scene.npc_shop.quests.get('ancient_record_clue'):
                converse(scene, 'edwin')
                self.assertEqual(investigation_step(scene.npc_shop.quests)[0], '已完成')
                self.assertTrue(scene.combat_skills.level('magic_bolt'))
                self.assertTrue(any(action['sid'] == 'mental_strength'
                                    for action in scene.combat_skills.visual_actions))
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
