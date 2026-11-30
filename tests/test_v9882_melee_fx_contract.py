"""Static validation for V9.8.82 standalone melee mage VFX.

No SDL import needed. These are art/layout checks, NOT real gameplay QA.
"""
from pathlib import Path
import unittest
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/melee_mage'
NAMES=(
 'melee_empowered_slash_v9882_fx.png',
 'melee_defense_conversion_v9882_fx.png',
 'melee_last_stand_v9882_fx.png',
 'melee_mana_fortify_v9882_fx.png',
)

class MeleeFXV9882(unittest.TestCase):
    def test_all_four_effect_sheets_are_true_alpha_and_4dir_12frame(self):
        for name in NAMES:
            with self.subTest(name=name),Image.open(FX/name) as im:
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(im.size,(1920,640))
                self.assertEqual(im.getpixel((0,0))[3],0)
                for row in range(4):
                    for col in range(12):
                        tile=im.crop((col*160,row*160,(col+1)*160,(row+1)*160))
                        self.assertIsNotNone(tile.getchannel('A').getbbox(),(name,row,col))
                        self.assertEqual(tile.getpixel((0,0))[3],0,(name,row,col))
                        self.assertEqual(tile.getpixel((159,159))[3],0,(name,row,col))

    def test_slash_is_in_front_of_requested_facing(self):
        with Image.open(FX/'melee_empowered_slash_v9882_fx.png') as im:
            # F8 at each direction, strongest attack frame.
            def centroid_y(row):
                tile=im.crop((7*160,row*160,8*160,(row+1)*160))
                a=tile.getchannel('A')
                data=a.tobytes()
                mass=sum(data)
                return sum((i//160)*value for i,value in enumerate(data))/max(1,mass)
            self.assertLess(centroid_y(3),centroid_y(0)) # up in upper half

    def test_combat_hit_cues_not_changed(self):
        from systems.skill_animation_timeline import MELEE_TIMELINES
        self.assertEqual((MELEE_TIMELINES['melee_empowered_slash'].frames,
                          MELEE_TIMELINES['melee_empowered_slash'].seconds,
                          MELEE_TIMELINES['melee_empowered_slash'].event_frame),(12,.70,7))
        self.assertEqual((MELEE_TIMELINES['melee_defense_conversion'].seconds,
                          MELEE_TIMELINES['melee_defense_conversion'].event_frame),(1.32,7))
        self.assertEqual((MELEE_TIMELINES['melee_last_stand'].seconds,
                          MELEE_TIMELINES['melee_last_stand'].event_frame),(1.68,7))

if __name__=='__main__':unittest.main()
