"""V9.8.57 geometry, NPC separation, and no-baked-character regression (no SDL)."""
import json,unittest,hashlib
from pathlib import Path
from PIL import Image
from systems.collision_grid import all_world_rects,load_grid,point_free,reachable_cells,path_to_radius
R=Path(__file__).resolve().parents[1]
class UserShopV9857(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.m=json.loads((R/'data/maps/item_shop.json').read_text(encoding='utf-8'))
  cls.n=next(n for n in cls.m['npcs'] if n['id']=='erin')
  cls.boxes=all_world_rects(cls.m)
 def test_exact_user_source_background_padding(self):
  m=self.m;bg=R/m['background']
  self.assertEqual(m['background'],m['layers']['ground'])
  self.assertIn('v9857_user_approved',m['background'])
  with Image.open(bg) as im:
   self.assertEqual(im.size,(1672,941))
   self.assertEqual(im.crop((1670,0,1671,941)).tobytes(),im.crop((1671,0,1672,941)).tobytes())
 def test_npc_separate_original_png_and_correct_ratio(self):
  a=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text())['sprites'][self.n['sprite']]
  self.assertEqual(a['mode'],'front_static_png')
  with Image.open(R/a['image']) as original:
   self.assertEqual(original.mode,'RGBA')
   self.assertTrue(original.getchannel('A').getextrema()[0]==0)
  self.assertEqual(len([n for n in self.m['npcs'] if n['id']=='erin']),1)
  height=round(94*self.n['sprite_scale'])
  self.assertEqual(height,90)
  self.assertEqual(self.n['position'],[824,275])
  self.assertEqual(self.n['counter_clip_world_y'],321)
  top=self.n['position'][1]+self.n['sprite_visual_offset_y_px']-height
  self.assertEqual(top,269)
  self.assertEqual(self.n['counter_clip_world_y']-top,52)
  self.assertEqual(self.n['shop'],'item_shop')
 def test_furniture_and_walkway_accurate(self):
  self.assertIn([525,306,600,131],self.m['collision_rects'])
  for x,y in [(824,370),(824,400),(310,600),(1300,610),(110,306)]:
   self.assertFalse(point_free(x,y,self.boxes),str((x,y)))
  for x,y in [(824,275),(824,455),(824,500),(824,795),(824,900),(1324,731)]:
   self.assertTrue(point_free(x,y,self.boxes),str((x,y)))
 def test_reachability_and_interaction_anchor(self):
  g=load_grid(self.m,R/'data/collision_grids/item_shop.json')
  cells=reachable_cells(g,*self.m['spawn_points']['default'])
  self.assertGreater(len(cells),1800)
  for x,y,r in [(824,456,65),(824,915,55),(1324,731,75)]:
   self.assertTrue(path_to_radius(cells,(x,y),r))
 def test_hall_removed_npc_still_absent(self):
  hall=json.loads((R/'data/maps/academy_hall.json').read_text(encoding='utf-8'))
  self.assertNotIn('sophie',[n.get('id') for n in hall['npcs']])
  self.assertEqual(len(list((R/'data/maps').glob('*.json'))),6)
if __name__=='__main__':unittest.main()
