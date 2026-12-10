"""Regression checks for a new player and existing source/browser saves."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from settings import read_settings
from systems import save_store
from systems.academy_objective import investigation_step
from systems.character_progression import calculate
from systems.player_class_manager import PlayerClassManager
from systems.quest_journal import journal_entries, npc_quest_markers


class BrowserStorage:
    def __init__(self):
        self.items = {}

    def getItem(self, key):
        return self.items.get(key)

    def setItem(self, key, value):
        self.items[key] = value


class PlayerExperienceTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        player_dir = Path(directory.name) / 'data/player'
        player_dir.mkdir(parents=True)
        self.player_dir = player_dir
        self.player = player_dir / 'player_data.json'
        source = Path(__file__).resolve().parents[1] / 'data/player'
        for name in ('player_data.json', 'inventory.json', 'hotbar.json'):
            (player_dir / name).write_bytes((source / name).read_bytes())
        self.addCleanup(patch.stopall)
        patch.object(save_store, 'PLAYER_DIR', player_dir).start()
        patch.object(save_store, '_storage', return_value=None).start()
        patch.object(save_store, '_active_slot', 1).start()

    def test_bundled_samples_leave_three_empty_slots(self):
        self.assertFalse(any(map(save_store.slot_has_data, save_store.SAVE_SLOTS)))
        save_store.write_json(self.player, {'class_id': 'ranged_mage'})
        self.assertEqual(save_store.slot_player(1)['class_id'], 'ranged_mage')
        self.assertFalse(save_store.slot_has_data(2))

    def test_reads_and_updates_legacy_desktop_slot(self):
        self.player.write_text('{"class_id":"melee_mage","level":12}', encoding='utf-8')
        self.assertEqual(save_store.slot_player(1)['level'], 12)
        save_store.write_json(self.player, {'class_id': 'melee_mage', 'level': 13})
        self.assertEqual(save_store.slot_player(1)['level'], 13)
        self.assertFalse((self.player_dir / 'slots').exists())

    def test_browser_legacy_and_new_slots(self):
        storage = BrowserStorage()
        save_store._storage.return_value = storage
        self.assertFalse(save_store.slot_has_data(1))
        storage.setItem(save_store._key(self.player), '{"class_id":"balanced_mage","level":8}')
        self.assertEqual(save_store.slot_player(1)['level'], 8)
        save_store.activate_slot(2)
        save_store.write_json(self.player, {'class_id': 'ranged_mage'})
        self.assertEqual(save_store.slot_player(2)['class_id'], 'ranged_mage')
        self.assertEqual(save_store.slot_player(1)['level'], 8)

    def test_malformed_settings_preserve_valid_fields(self):
        path = self.player_dir / 'settings.json'
        path.write_text('{"music_volume": null, "sfx_volume": 0.2, "fullscreen":"false"}')
        self.assertEqual(read_settings(path),
                         {'music_volume': 0.5, 'sfx_volume': 0.2, 'fullscreen': False})
        path.write_text('[]')
        self.assertEqual(read_settings(path)['sfx_volume'], 0.7)

    def test_class_preview_matches_starting_resources(self):
        from systems import character_progression
        with patch.object(character_progression, 'INV', self.player_dir / 'inventory.json'):
            manager = PlayerClassManager()
            manager.player_path = self.player
            for slot, class_id in enumerate(manager.classes, start=1):
                save_store.activate_slot(slot)
                fresh = manager.apply_class(class_id)
                preview = calculate({'class_id': class_id}, include_equipment=False)
                self.assertEqual((fresh['hp'], fresh['mp']),
                                 (preview['max_hp'], preview['max_mp']))

    def test_opening_objective_tracks_every_step(self):
        quests = {}
        for expected, flag in [('未接取', 'ancient_record'), ('進行中', 'ancient_record_clue'),
                               ('待回報', 'ancient_record_complete'), ('已完成', None)]:
            self.assertEqual(investigation_step(quests)[0], expected)
            if flag:
                quests[flag] = True

    def test_journal_only_lists_accepted_quests(self):
        player = {'class_id': 'ranged_mage', 'hunter_kills': 30}
        self.assertEqual(journal_entries(player, {}), [])
        self.assertEqual(journal_entries(player, {'breakthrough_started_melee_mage': True}), [])
        self.assertEqual([row[:2] for row in journal_entries(player, {'ancient_record': True})],
                         [('古代魔法調查', '進行中')])
        player['side_quests'] = {'reading_notes': 'recovered'}
        self.assertEqual([row[:2] for row in journal_entries(player, {
            'ancient_record_complete': True, 'breakthrough_started_ranged_mage': True,
        })], [
            ('米菈的練習筆記', '待回報'), ('職業突破', '進行中'),
            ('遺跡調查', '進行中'), ('古代魔法調查', '已完成'),
        ])

    def test_npc_markers_follow_offers_objectives_and_turn_ins(self):
        player = {'class_id': 'ranged_mage'}
        self.assertEqual(npc_quest_markers(player, {}), {'edwin': 'available', 'mira': 'available'})
        player['side_quests'] = {'reading_notes': 'accepted'}
        world = {'ancient_record': True}
        self.assertEqual(npc_quest_markers(player, world), {'isaac': 'objective', 'selena': 'objective'})
        player['side_quests']['reading_notes'] = 'recovered'
        world['ancient_record_clue'] = True
        self.assertEqual(npc_quest_markers(player, world), {'edwin': 'turn_in', 'mira': 'turn_in'})
        player['side_quests']['reading_notes'] = 'complete'
        player['skill_quest_flags'] = {'beginner_complete': True}
        world['ancient_record_complete'] = True
        self.assertEqual(npc_quest_markers(player, world), {'oscar': 'available'})
        world['breakthrough_started_ranged_mage'] = True
        self.assertEqual(npc_quest_markers(player, world), {'oscar': 'objective'})
        player['skill_quest_flags']['breakthrough'] = {'ranged_mage': True}
        self.assertEqual(npc_quest_markers(player, world), {})
