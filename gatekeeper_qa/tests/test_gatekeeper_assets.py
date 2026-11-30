import unittest,json
from pathlib import Path
from PIL import Image
import numpy as np
ROOT=Path(__file__).parents[1]
MAN=json.loads((ROOT/'gatekeeper_assets_manifest.json').read_text(encoding='utf8'))
DIRS=['down','left','right','up']
class TestArt(unittest.TestCase):
 def test_direction_order(self):self.assertEqual(MAN['actor_direction_order'],DIRS)
 def test_all_seven_action_sheets_have_four_six(self):
  self.assertEqual(len(MAN['actor_sheets']),7)
  for kind,rel in MAN['actor_sheets'].items():
   im=Image.open(ROOT/rel)
   im.load();im.close()
   with self.subTest(kind=kind):
    self.assertEqual(im.mode,'RGBA')
    self.assertEqual(im.size,(1920,1280))
 def test_no_empty_actor_frames(self):
  for kind,rel in MAN['actor_sheets'].items():
   im=Image.open(ROOT/rel).convert('RGBA')
   for d in range(4):
    for f in range(6):
     alpha=np.asarray(im.crop((f*320,d*320,(f+1)*320,(d+1)*320)).getchannel('A'))
     with self.subTest(kind=kind,dir=d,frame=f):
      self.assertGreater(np.count_nonzero(alpha>96),450)
 def test_true_transparency_and_safe_cell_margins(self):
  for kind,rel in MAN['actor_sheets'].items():
   im=Image.open(ROOT/rel).convert('RGBA')
   for d in range(4):
    for f in range(6):
     arr=np.asarray(im.crop((f*320,d*320,(f+1)*320,(d+1)*320)).getchannel('A'))
     border=np.r_[arr[:22,:].flatten(),arr[-22:,:].flatten(),arr[:,:22].flatten(),arr[:,-22:].flatten()]
     with self.subTest(kind=kind,dir=d,frame=f):
      self.assertEqual(int(border.max()),0)
 def test_fx_atlas_alpha_and_counts(self):
  self.assertEqual(len(MAN['separate_effects']),8)
  for name,info in MAN['separate_effects'].items():
   im=Image.open(ROOT/info['file']).convert('RGBA')
   with self.subTest(fx=name):
    self.assertEqual(im.mode,'RGBA')
    self.assertEqual(im.size,(info['frame_width']*8,info['frame_height']))
    self.assertEqual(im.getpixel((0,0))[3],0)
    self.assertGreater(int(np.asarray(im.getchannel('A')).max()),150)
 def test_correct_binding_cast_art(self):
  qa=json.loads((ROOT/'gatekeeper_asset_qa_report.json').read_text(encoding='utf8'))
  self.assertIn('RANGED_CAST',qa['approved']['binding_strike']['status'])
  self.assertTrue(qa['approved']['binding_strike']['checks']['all_nonempty'])
 def test_qa_does_not_claim_game_scene(self):
  self.assertIn('not actual GameScene.draw',MAN['qa'])
  self.assertIn('not_game_visual_approved',MAN['status'])
if __name__=='__main__':unittest.main()
