"""V9.8.48: no normalization of seated bodies or upper-body PNGs to standing player height."""
from pathlib import Path
from PIL import Image
import unittest,json
ROOT=Path(__file__).resolve().parents[1]
AUDIT=json.loads((ROOT/'V9_8_48_POSE_AND_BUST_SCALE_FIX.json').read_text('utf8'))
MANIFEST=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
class PoseFormScale(unittest.TestCase):
 def test_real_player_alpha_is_90_not_a_sitting_target(self):
  image=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA').crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
  b=image.getchannel('A').point(lambda z:255 if z>=25 else 0).getbbox()
  self.assertEqual(b[3]-b[1],90)
 def test_active_25_and_each_form(self):
  alln=[];diff=[]
  for file in sorted((ROOT/'data/maps').glob('*.json')):
   d=json.loads(file.read_text('utf8'))
   for n in d['npcs']:
    mark=n['scale_check_v9848'];form=mark['artwork_form'];height=mark['target_art_visible_height_px']
    if n['id']=='erin' and 'scale_check_v9854' in n:
     self.assertAlmostEqual(94*n['sprite_scale'],72,delta=0.0001)
     self.assertEqual(n['scale_check_v9854']['actual_shown_height_px'],70)
    elif n['id']=='erin' and 'scale_check_v9851' in n:
     self.assertAlmostEqual(94*n['sprite_scale'],84,delta=0.0001)
     self.assertEqual(n['scale_check_v9852']['exposed_pixels_above_counter'],80)
    else:
     self.assertAlmostEqual(94*n['sprite_scale'],height,delta=0.00002)
    if form!='standing_full_body':
     self.assertIn(form,('seated_full_body','seated_upper_body','counter_upper_body'))
     self.assertLess(height,90, (d['id'],n['id']))
     self.assertLessEqual(height,72,(d['id'],n['id']))
     diff.append(n['id'])
     if form=='counter_upper_body': self.assertEqual(n['pose'],'stand')
     else:
      self.assertEqual(n['pose'],'sit')
      chair=next(ch for ch in d['chairs'] if ch['id']==n['seat_id'])
      self.assertEqual(chair['occupied_by'],n['id'])
      self.assertEqual(chair['seat_anchor'],n['position'])
      self.assertTrue((ROOT/MANIFEST[n['sprite']]['seated_assets'][chair['facing']]).is_file())
    alln.append(n['id'])
  self.assertEqual(len(alln),25)
  self.assertEqual(len(diff),13)
  self.assertEqual(len(set(alln)),25)
 def test_only_art_meta_and_render_offsets_changed(self):
  self.assertEqual(AUDIT['modified_count'],13)
  self.assertTrue(AUDIT['no_new_images'])
  # The sit offset is an additive render-only value, anchored in the chair.
  src=(ROOT/'systems/npc_shop_system.py').read_text('utf8')
  self.assertIn("int(chair.get('seated_foot_offset_y', 0)) + int(npc.get('sprite_pose_adjust_y_px', 0))",src)
  self.assertIn("npc.get('sprite_scale', 1.0)",src)
 def test_new_capture_uses_new_contract(self):
  src=(ROOT/'tools/capture_npc_scale_v9848_real_sdl.py').read_text('utf8')
  self.assertIn('scale_check_v9848',src)
  self.assertIn('artwork_form',src)
  self.assertIn('scene.draw()',src)
if __name__=='__main__':unittest.main()
