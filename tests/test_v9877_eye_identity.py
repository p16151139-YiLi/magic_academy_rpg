"""Regression from V9.8.77, updated for the corrected original sprite identity.

V9.8.77 used iris coordinates of the *wrong regenerated head*; enforcing those
pixel locations after restoring the original face would reintroduce the bug.
The test remains and now checks the original sprite head pixel identity.
"""
import unittest
from pathlib import Path
from PIL import Image
import numpy as np
from systems.skill_animation_timeline import BALANCED_TIMELINES,MELEE_TIMELINES
ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/sprites/balanced_mage'

class TestFrontEyes(unittest.TestCase):
 def test_all_twelve_action_frames_have_original_head_face(self):
  old=np.array(Image.open(ART/'source/v9878_original_character_face_REFERENCE.png').convert('RGBA'))
  for form in ('melee','ranged'):
   with Image.open(ART/f'combat_action_{form}.png') as atlas:
    self.assertEqual(atlas.size,(1920,448))
    for idx in range(12):
     fig=np.array(atlas.crop((idx*160+32,16,(idx*160)+128,112)).convert('RGBA'))
     self.assertTrue(np.array_equal(fig[32:45,36:56],old[32:45,36:56]),(form,idx))
 def test_ready_and_action_edges_use_identical_face(self):
  for form in ('melee','ranged'):
   with Image.open(ART/f'combat_ready_{form}.png') as r, Image.open(ART/f'combat_action_{form}.png') as a:
    pad=Image.new('RGBA',(160,112));pad.alpha_composite(r.crop((0,0,96,96)),(32,16))
    for i in (0,11):
     self.assertEqual(pad.tobytes(),a.crop((i*160,0,(i+1)*160,112)).tobytes())
 def test_eye_fix_is_non_gameplay(self):
  self.assertEqual(BALANCED_TIMELINES['balanced_slash'].event_frame,7)
  self.assertEqual(BALANCED_TIMELINES['balanced_arrow'].event_frame,9)
  self.assertEqual(MELEE_TIMELINES['melee_empowered_slash'].event_frame,7)
if __name__=='__main__':unittest.main()
