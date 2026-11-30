"""V9.8.76 front/back actor visual structure and unchanged combat mechanics.
Pure Pillow/static: does not replace real Pygame GameScene visual acceptance.
"""
import json
from pathlib import Path
import unittest
import numpy as np
from PIL import Image
from systems.skill_animation_timeline import BALANCED_TIMELINES,MELEE_TIMELINES
ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/sprites/balanced_mage'
MELEE=ROOT/'assets/characters/sprites/melee_mage'

def blue_center(frame):
    arr=np.array(frame.convert('RGBA'))
    blue=(arr[:,:,3]>60)&(arr[:,:,2]>160)&(arr[:,:,2].astype(int)>arr[:,:,0].astype(int)+50)
    ys,xs=np.where(blue)
    if not len(xs):raise AssertionError('Sword arc not visible')
    return float(xs.mean())

class TestVisualContract(unittest.TestCase):
    def test_four_row_atlas_and_same_start_end_identity(self):
        for form in ('melee','ranged'):
            sheet=Image.open(ART/f'combat_action_{form}.png').convert('RGBA')
            ready=Image.open(ART/f'combat_ready_{form}.png').convert('RGBA')
            self.assertEqual(sheet.size,(1920,448))
            self.assertEqual(ready.size,(96,384))
            for row in (0,3):
                pad=Image.new('RGBA',(160,112));pad.alpha_composite(ready.crop((0,96*row,96,96*(row+1))),(32,16))
                for idx in (0,11):
                    self.assertEqual(sheet.crop((idx*160,row*112,(idx+1)*160,(row+1)*112)).tobytes(),pad.tobytes())
                # First and last pose keep identical boots/ground contact.
                boots=pad.crop((32,99,128,112)).tobytes()
                for idx in range(12):
                    fr=sheet.crop((idx*160,row*112,(idx+1)*160,(row+1)*112))
                    self.assertEqual(fr.crop((32,99,128,112)).tobytes(),boots)

    def test_both_front_back_slash_moves_visibly_left_to_right(self):
        with Image.open(ART/'combat_action_melee.png') as sh:
            for row in (0,3):
                initial=sh.crop((4*160,row*112,5*160,(row+1)*112))
                contact=sh.crop((7*160,row*112,8*160,(row+1)*112))
                self.assertGreater(blue_center(contact)-blue_center(initial),22)

    def test_bow_front_back_and_release_only_on_event_frame(self):
        with Image.open(ART/'combat_action_ranged.png') as sh:
            self.assertEqual(sh.size,(1920,448))
            for row in (0,3):
                before=sh.crop((8*160,row*112,9*160,(row+1)*112))
                release=sh.crop((9*160,row*112,10*160,(row+1)*112))
                self.assertNotEqual(before.tobytes(),release.tobytes())
                self.assertTrue(release.getchannel('A').getbbox())

    def test_melee_mage_is_its_own_64px_identity(self):
        with Image.open(MELEE/'attack.png') as im:
            self.assertEqual(im.size,(384,256))
            for row in (0,3):
                frames=[im.crop((i*64,row*64,(i+1)*64,(row+1)*64)) for i in range(6)]
                self.assertGreaterEqual(len({f.tobytes() for f in frames}),5)
                self.assertTrue(all(f.getchannel('A').getbbox() for f in frames))

    def test_mechanics_and_skill_timing_unchanged(self):
        self.assertEqual(BALANCED_TIMELINES['balanced_arrow'].event_frame,9)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)
        self.assertEqual(BALANCED_TIMELINES['balanced_slash'].event_frame,7)
        self.assertEqual(MELEE_TIMELINES['melee_empowered_slash'].event_frame,7)
        m=json.loads((ART/'v9876_motion_manifest.json').read_text('utf-8'))
        self.assertEqual(m['events']['balanced_arrow_release_index'],9)
        self.assertEqual(m['events']['balanced_slash_hit_index'],7)
        self.assertIn('GameScene', (ROOT/'tools/capture_v9876_real_skill_sdl.py').read_text('utf-8'))

if __name__=='__main__':unittest.main()
