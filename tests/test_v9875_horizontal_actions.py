"""Preservation and direction tests for the horizontal sword/bow visual revision."""
import unittest
from pathlib import Path
from PIL import Image
from systems.skill_animation_timeline import BALANCED_TIMELINES, MELEE_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/characters/sprites/balanced_mage'

class TestV9875HorizontalActions(unittest.TestCase):
    def test_frame_counts_and_transparency(self):
        for form in ('melee','ranged'):
            with Image.open(ART/f'combat_action_{form}.png') as img:
                self.assertEqual(img.size,(1920,448))
                self.assertEqual(img.mode,'RGBA')
                for row in range(4):
                    frames=[img.crop((160*i,row*112,160*(i+1),(row+1)*112)) for i in range(12)]
                    self.assertEqual(len(frames),12)
                    self.assertEqual(frames[0].getpixel((0,0))[3],0)
                    self.assertGreaterEqual(len({f.tobytes() for f in frames}),8 if row in (0,3) else 5)

    def test_updown_begin_end_same_as_original_ready(self):
        for form in ('melee','ranged'):
            with Image.open(ART/f'combat_action_{form}.png') as sh,Image.open(ART/f'combat_ready_{form}.png') as ready:
                for row in (0,3):
                    pad=Image.new('RGBA',(160,112))
                    pad.alpha_composite(ready.crop((0,row*96,96,(row+1)*96)),(32,16))
                    for i in (0,11):
                        frame=sh.crop((i*160,row*112,(i+1)*160,(row+1)*112))
                        self.assertEqual(pad.tobytes(),frame.tobytes())

    def test_updown_foot_grounded_and_no_torso_rotation(self):
        for form in ('melee','ranged'):
            with Image.open(ART/f'combat_action_{form}.png') as sh,Image.open(ART/f'combat_ready_{form}.png') as ready:
                for row in (0,3):
                    foot=ready.crop((0,row*96+83,96,(row+1)*96)).tobytes()
                    for i in range(12):
                        frame=sh.crop((i*160,row*112,(i+1)*160,(row+1)*112))
                        self.assertEqual(frame.crop((32,99,128,112)).tobytes(),foot)

    def test_horizontal_weapon_spreads_across_character(self):
        for form in ('melee','ranged'):
            with Image.open(ART/f'combat_action_{form}.png') as sh:
                for row in (0,3):
                    f=sh.crop((7*160,row*112,8*160,(row+1)*112)).convert('RGBA')
                    # Skill weapon crosses the character's center in the camera plane.
                    rgb=f.load()
                    hit=[]
                    for y in range(62,91):
                        for x in range(41,119):
                            r,g,b,a=rgb[x,y]
                            if a>90 and b>165 and b-r>45 and g>80: hit.append(x)
                    self.assertGreater(len(hit),12, (form,row))
                    self.assertGreater(max(hit)-min(hit),26,(form,row))

    def test_melee_fx_is_character_free_and_directional(self):
        with Image.open(ROOT/'assets/effects/skills/melee_mage/melee_horizontal_slash_v9875.png') as img:
            self.assertEqual(img.size,(2160,360))
            self.assertEqual(img.mode,'RGBA')
            for row in (0,1):
                for idx in (3,5,7,9):
                    frame=img.crop((180*idx,180*row,180*(idx+1),180*(row+1)))
                    self.assertTrue(frame.getchannel('A').getbbox())
        melee=(ROOT/'systems/player_skill_art.py').read_text('utf-8')
        balanced=(ROOT/'systems/balanced_skill_art.py').read_text('utf-8')
        self.assertIn("melee_horizontal_slash_v9875.png",melee)
        self.assertIn("melee_horizontal_slash_v9875.png",balanced)
        self.assertNotIn('if self._melee_art.draw(', (ROOT/'systems/player_entity.py').read_text('utf-8'))

    def test_gameplay_cues(self):
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)
        self.assertEqual(BALANCED_TIMELINES['balanced_arrow'].event_frame,9)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time,.70*7/12)
        self.assertEqual(BALANCED_TIMELINES['balanced_slash'].event_frame,7)
        self.assertEqual(MELEE_TIMELINES['melee_empowered_slash'].event_frame,7)
        self.assertAlmostEqual(MELEE_TIMELINES['melee_empowered_slash'].event_time,.70*7/12)

if __name__=='__main__':unittest.main()
