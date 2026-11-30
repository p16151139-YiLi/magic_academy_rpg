"""V9.8.78 exact original face-source and four-direction slash source regression."""
import unittest,hashlib,json
from pathlib import Path
import numpy as np
from PIL import Image
from systems.skill_animation_timeline import BALANCED_TIMELINES,MELEE_TIMELINES
ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/sprites/balanced_mage'
FX=ROOT/'assets/effects/skills'

class TestOriginalFaceAndSlash(unittest.TestCase):
 def test_original_face_reference_identity(self):
  ref=Image.open(ART/'source/v9878_original_character_face_REFERENCE.png').convert('RGBA')
  assert ref.size==(96,96)
  # Face is unchanged under the hair, with same eyes, nose, mouth and iris geometry.
  # At y35-44 all front actor head pixels inside x37-57 are directly copied.
  re=np.array(ref)
  for form in ('melee','ranged'):
   for fname,cols,rows,w,h,start in (
    (f'combat_ready_{form}.png',1,4,96,96,(0,)),
    (f'combat_action_{form}.png',12,4,160,112,tuple(range(12))),
    (f'combat_cast_{form}.png',8,4,160,112,tuple(range(8))),
   ):
    with Image.open(ART/fname) as sheet:
     for idx in start:
      f=np.array(sheet.crop((idx*w,0,(idx+1)*w,h)).convert('RGBA'))
      x0,y0=(32,16) if w==160 else (0,0)
      for y in range(32,45):
       for x in range(36,56):
        if re[y,x,3]>0:
         self.assertEqual(tuple(f[y0+y,x0+x]),tuple(re[y,x]),(form,fname,idx,x,y))
 def test_orig_face_not_replaced_with_new_eyebrows(self):
  manifest=json.loads((ART/'v9878_motion_manifest.json').read_text(encoding='utf-8'))
  self.assertIn('pre-regeneration',manifest['face_source'])
  self.assertTrue(manifest['combat_mechanics_unchanged'])
 def test_front_back_uses_exact_four_dir_visual_art(self):
  a=Image.open(FX/'balanced_mage/slash_4dir_12_fx.png').convert('RGBA')
  b=Image.open(FX/'melee_mage/melee_horizontal_slash_v9875.png').convert('RGBA')
  self.assertEqual(a.size,(2160,720))
  self.assertEqual(b.size,(2160,360))
  for row,original_row in ((0,0),(1,3)):
   self.assertEqual(a.crop((0,original_row*180,2160,(original_row+1)*180)).tobytes(),
                    b.crop((0,row*180,2160,(row+1)*180)).tobytes())
 def test_orig_melee_actor_remains_dedicated_class_and_direction(self):
  atlas=Image.open(ROOT/'assets/characters/sprites/melee_mage/attack.png').convert('RGBA')
  self.assertEqual(atlas.size,(384,256))
  for row in (0,3):
   cells=[atlas.crop((idx*64,row*64,(idx+1)*64,(row+1)*64)) for idx in range(6)]
   self.assertGreaterEqual(len({c.tobytes() for c in cells}),5)
  self.assertIn('slash_4dir_12_fx.png',(ROOT/'systems/player_skill_art.py').read_text('utf-8'))
 def test_timeline_same_damage_collision_cues(self):
  self.assertEqual(BALANCED_TIMELINES['balanced_slash'].event_frame,7)
  self.assertEqual(BALANCED_TIMELINES['balanced_arrow'].event_frame,9)
  self.assertEqual(MELEE_TIMELINES['melee_empowered_slash'].event_frame,7)
  self.assertAlmostEqual(MELEE_TIMELINES['melee_empowered_slash'].event_time,.70*7/12)
if __name__=='__main__':unittest.main()
