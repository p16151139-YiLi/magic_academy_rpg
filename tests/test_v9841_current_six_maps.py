"""Current world collision + fade policy contract (no pygame required)."""
import json,unittest
from pathlib import Path
from systems.collision_grid import load_grid,collision_cells,all_world_rects
from systems.map_manager import MapManager
ROOT=Path(__file__).resolve().parents[1]

class SixMapCollisionTests(unittest.TestCase):
 def test_active_maps_and_forest_deleted(self):
  maps={p.stem for p in (ROOT/'data/maps').glob('*.json')}
  self.assertEqual(maps,{'academy_entrance','academy_hall','academy_library','academy_classroom',
                         'item_shop','weapon_shop','runestone_meadow','ancient_ruins',
                         'gatekeeper_vault','trial_tower','trial_observatory'})
  self.assertFalse((ROOT/'data/maps/forest_outskirts.json').exists())
  self.assertFalse((ROOT/'data/collision_grids/forest_outskirts.json').exists())
  manifest=json.loads((ROOT/'data/portals/portal_destinations.json').read_text('utf8'))
  self.assertFalse(any(v.get('target')=='forest_outskirts' for v in manifest['portals']))
 def test_saved_8px_grids_match_runtime_rects(self):
  manager=MapManager(ROOT)
  for path in (ROOT/'data/maps').glob('*.json'):
   m=manager.load_map(path.stem)
   self.assertEqual(load_grid(m,ROOT/'data/collision_grids'/path.name),collision_cells(m,8),m['id'])
 def test_library_globes_shelves_and_entrance_pillars_fade(self):
  library=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf8'))
  ent=json.loads((ROOT/'data/maps/academy_entrance.json').read_text('utf8'))
  hall=json.loads((ROOT/'data/maps/academy_hall.json').read_text('utf8'))
  fade=lambda m:{f['id'] for f in m['furniture'] if f.get('fade_when_overlapping')}
  self.assertEqual(fade(library),{'lib13_stack_L1','lib13_stack_L2','lib13_stack_L3','lib13_stack_R1','lib13_stack_R2','lib13_stack_R3','lib13_globe_L','lib13_globe_R'})
  self.assertEqual(fade(ent),{'entrance_pillar_left','entrance_pillar_right'})
  self.assertEqual(fade(hall),set())
  for m in (ent,hall,library):
   for f in m['furniture']:
    if f.get('fade_when_overlapping'):
     self.assertTrue(f['collision_rects'],f['id'])
 def test_exits_have_existing_destination_spawns(self):
  manager=MapManager(ROOT)
  for src in (ROOT/'data/maps').glob('*.json'):
   m=manager.load_map(src.stem)
   for ex in m['exits']:
    target=manager.load_map(ex['target'])
    self.assertIn(ex.get('target_spawn','default'),target['spawn_points'])
if __name__=='__main__':unittest.main()
