"""Asset-level validation for V9.8.68; requires only Pillow, not Pygame."""
import json
import unittest
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/balanced_mage'

class TestBeamBladeAssets(unittest.TestCase):
    def test_four_directions_and_precise_grid(self):
        for face in ('down','left','right','up'):
            with self.subTest(face=face):
                for kind,frames in (('summon',12),('idle',4)):
                    path=FX/f'blade_{kind}_{face}.png'
                    self.assertTrue(path.is_file(),str(path))
                    with Image.open(path) as img:
                        self.assertEqual(img.mode,'RGBA')
                        self.assertEqual(img.size,(160*frames,108))
                        self.assertEqual(img.getpixel((0,0))[3],0)
                        # Actual alpha artwork, not a flattened background.
                        self.assertLess(img.getchannel('A').getextrema()[0],5)
                        self.assertGreater(img.getchannel('A').getextrema()[1],200)
    def test_summon_end_joins_idle_without_pop(self):
        for face in ('down','left','right','up'):
            a=Image.open(FX/f'blade_summon_{face}.png').convert('RGBA')
            b=Image.open(FX/f'blade_idle_{face}.png').convert('RGBA')
            # Frames 11 and 3 are exactly the same art even if form changes
            # on the exact 0.42-second transition boundary.
            self.assertEqual(a.crop((11*160,0,12*160,108)).tobytes(),
                             b.crop((3*160,0,4*160,108)).tobytes())
    def test_manifest_and_fallback(self):
        d=json.loads((ROOT/'data/characters/balanced_blue_blade_animation.json').read_text(encoding='utf8'))
        self.assertEqual(d['class_id'],'balanced_mage')
        self.assertEqual(d['summon_frames'],12)
        self.assertTrue(d['actor_not_baked'])
        self.assertEqual(Image.open(FX/'blade_summon.png').size,(1920,108))
        self.assertEqual(Image.open(FX/'blade_ready.png').size,(160,108))
    def test_code_uses_real_four_direction_sprites(self):
        script=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        self.assertIn("self.blade_summons[face]",script)
        self.assertIn("self.blade_idles[face]",script)
        self.assertIn("self.weapon_offset(face)",script)
        self.assertIn("(96,65)",script)
        self.assertIn("12 if name=='blade' else 6",script)
        self.assertIn("self._balanced_weapon_elapsed",(ROOT/'systems/player_entity.py').read_text(encoding='utf8'))

if __name__=='__main__':unittest.main()
