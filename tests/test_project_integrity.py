"""Check that the live opening route and its asset references are complete."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(relative_path):
    return json.loads((ROOT / relative_path).read_text(encoding='utf-8'))


class ProjectIntegrityTests(unittest.TestCase):
    def test_map_exits_have_valid_destinations_and_spawn_points(self):
        maps = {path.stem: read(path.relative_to(ROOT))
                for path in (ROOT / 'data/maps').glob('*.json')}
        self.assertIn('academy_entrance', maps)
        for map_id, map_data in maps.items():
            self.assertEqual(map_id, map_data['id'])
            for exit_data in map_data['exits']:
                with self.subTest(map_id=map_id, exit=exit_data['id']):
                    destination = maps[exit_data['target']]
                    self.assertIn(exit_data.get('target_spawn', 'default'),
                                  destination['spawn_points'])

    def test_playable_classes_have_portraits(self):
        classes = read('data/class_data.json')
        portraits = read('data/player/class_portraits.json')
        self.assertEqual(set(classes), set(read('data/player/mage_classes.json')))
        self.assertEqual(set(classes), set(portraits))
        for class_id, portrait in portraits.items():
            with self.subTest(class_id=class_id):
                self.assertTrue((ROOT / portrait['portrait']).is_file())
