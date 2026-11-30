"""V9.8.21 no-SDL regression tests for every independent object."""
import unittest,json
from pathlib import Path
from systems.object_occlusion_contract import furniture_fade_cutoff,chair_fade_cutoff,player_behind_upper_art
from systems.collision_grid import load_grid,collision_cells,all_world_rects
from systems.chair_geometry import chair_walking_obstacles
from systems.furniture_geometry import furniture_world_rects
ROOT=Path(__file__).resolve().parents[1]
class GroundObjectTests(unittest.TestCase):
 def test_academy_maps_have_upper_visual_policy(self):
  academy=('academy_classroom','academy_entrance','academy_hall','academy_library','item_shop','weapon_shop')
  maps=[ROOT/'data/maps'/f'{name}.json' for name in academy]
  for p in maps:
   m=json.loads(p.read_text('utf8'))
   self.assertTrue(m['independent_upper_occlusion_v9821'])
   for f in m.get('furniture',[]):
    self.assertTrue(0<=furniture_fade_cutoff(f)<=f['height'])
    furniture_world_rects(f)
   for c in m.get('chairs',[]):
    self.assertTrue(0<chair_fade_cutoff(c)<c['height'])
    chair_walking_obstacles(c)
   grid=ROOT/'data/collision_grids'/f"{m['id']}.json"
   cell_size=json.loads(grid.read_text('utf8'))['cell_size']
   with self.subTest(map=m['id']):
    self.assertEqual(load_grid(m,grid),collision_cells(m,cell_size))
 def test_behind_upper_fades_but_front_does_not(self):
  self.assertTrue(player_behind_upper_art((370,480,24,18),306,326,136,242,595))
  self.assertFalse(player_behind_upper_art((370,620,24,18),306,326,136,242,595))
  self.assertFalse(player_behind_upper_art((900,480,24,18),306,326,136,242,595))
 def test_shelf_does_not_collide_with_transparent_bottom(self):
  m=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf8'))
  for f in m['furniture']:
   if f['id'].startswith('lib13_stack_'):
    self.assertEqual(f['collision_rects'],[[15,242,106,17]])
    rect=furniture_world_rects(f)[0]
    self.assertEqual(rect[1]+rect[3],f['y']+259)
 def test_shop_display_collision_does_not_occupy_transparent_lower_png(self):
  m=json.loads((ROOT/'data/maps/item_shop.json').read_text('utf8'))
  for f in m['furniture']:
   if 'herb_display' in f['id']:
    self.assertEqual(f['collision_rects'],[[8,124,174,10],[9,134,14,9]])
   if f['id']=='item_shop_center_display':
    self.assertEqual(f['collision_rects'],[[8,124,174,10],[9,134,14,9],[84,133,40,5]])
 def test_reserve_occupied_seat_and_side_supports(self):
  m=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf8'))
  self.assertEqual({(c['width'],c['height']) for c in m['chairs']},{(82,88)})
  for c in m['chairs']:
   if c.get('occupied_by') in ('selena','nina'):
    self.assertEqual(len(chair_walking_obstacles(c)),5)
    self.assertEqual(len(c['occupied_side_foot_blocks']),2)
if __name__=='__main__':unittest.main()
