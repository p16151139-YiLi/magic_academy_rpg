"""Without SDL: ground-contact and upper-occlusion regression for V9.8.22."""
import unittest,json
from pathlib import Path
from PIL import Image
from systems.collision_grid import all_world_rects,point_free,load_grid,collision_cells
from systems.chair_geometry import chair_walking_obstacles
from systems.object_occlusion_contract import player_behind_upper_art
R=Path(__file__).resolve().parents[1]
class VisualCollisionContract(unittest.TestCase):
 def m(self,id):return json.loads((R/'data/maps'/f'{id}.json').read_text('utf8'))
 def test_all_grids_still_match(self):
  for p in (R/'data/maps').glob('*.json'):
   m=json.loads(p.read_text('utf8'))
   self.assertEqual(load_grid(m,R/'data/collision_grids'/f"{m['id']}.json"),collision_cells(m,8))
 def test_tables_and_counters_cannot_be_crossed_at_visible_center(self):
  for mid,ids in {'academy_library':['lib13_reading_left','lib13_table_upper_L','lib13_table_upper_R','lib13_librarian_counter'],
                  'academy_classroom':['classroom_teacher_desk'],
                  'item_shop':['item_shop_counter']}.items():
   m=self.m(mid);obstacles=all_world_rects(m)
   for f in m['furniture']:
    if f['id'] in ids:
     self.assertFalse(point_free(f['x']+f['width']//2,f['y']+f['height']//2,obstacles),f['id'])
     self.assertFalse(f.get('fade_when_overlapping',False),f['id'])
 def test_shelves_and_globes_keep_physical_base_and_visual_upper(self):
  m=self.m('academy_library')
  for f in m['furniture']:
   if 'stack_' in f['id'] or 'globe_' in f['id']:
    self.assertTrue(f.get('fade_when_overlapping'),f['id'])
    self.assertTrue(f['collision_rects'],f['id'])
    self.assertGreater(min(r[1] for r in f['collision_rects']),f['height']*.6)
 def test_no_extra_solid_head_for_seated_npc(self):
  m=self.m('academy_library')
  for c in m['chairs']:
   if c.get('occupied_by'):
    self.assertEqual(len(c.get('occupied_side_foot_blocks',[])),2)
    self.assertEqual(len(chair_walking_obstacles(c)),5)
    self.assertTrue(all(abs(y-c['seat_anchor'][1])<=24 for x,y,w,h in c['occupied_side_foot_blocks']))
 def test_active_contact_rects_are_on_visible_pixels(self):
  for p in (R/'data/maps').glob('*.json'):
   m=json.loads(p.read_text('utf8'))
   for f in m['furniture']:
    if m.get('background_baked_furniture') and not f.get('render_over_baked_background'):continue
    if not f.get('collision_rects'):continue
    im=Image.open(R/f['image']).convert('RGBA').resize((f['width'],f['height']))
    alpha=im.getchannel('A')
    for x,y,w,h in f['collision_rects']:
     cut=alpha.crop((x,y,x+w,y+h))
     coverage=sum(v>=65 for v in cut.getdata())/(w*h)
     self.assertGreaterEqual(coverage,.78,f'{m["id"]}:{f["id"]}:{[x,y,w,h]}')
if __name__=='__main__':unittest.main()
