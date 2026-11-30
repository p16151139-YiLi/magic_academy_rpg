"""Static PNG asset tests; do not require pygame or opening a game window."""
from __future__ import annotations
import json
import unittest
from hashlib import sha256
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'assets/characters/sprites'
CONFIG=json.loads((ROOT/'data/characters/animation_config.json').read_text(encoding='utf-8'))

class ProfessionSpritesTest(unittest.TestCase):
    def test_role_sheets_exist_and_match_loader_config(self):
        fw=CONFIG['frame_width']; fh=CONFIG['frame_height']
        for cls in CONFIG['classes']:
            for state,count in {'idle':4,'walk':6}.items():
                with self.subTest(cls=cls,state=state):
                    path=ASSETS/cls/f'{state}.png'
                    self.assertTrue(path.is_file(),f'Missing: {path}')
                    with Image.open(path) as im:
                        self.assertEqual(im.mode,'RGBA')
                        self.assertEqual(im.size,(fw*count,fh*len(CONFIG['directions'])))
                        for d in range(len(CONFIG['directions'])):
                            frames=[im.crop((f*fw,d*fh,(f+1)*fw,(d+1)*fh))
                                    for f in range(count)]
                            for frame in frames:
                                self.assertTrue(frame.getchannel('A').getbbox(),f'{cls}/{state} empty frame')
                                self.assertEqual(frame.getpixel((0,0))[3],0,'PNG background must be transparent')
                            self.assertEqual(len(set(sha256(f.tobytes()).hexdigest() for f in frames)),count,
                                             f'{cls}/{state}/{d} contains duplicate animation frames')

    def test_professions_not_using_balanced_fallback_art(self):
        original=(ASSETS/'balanced_mage/idle.png').read_bytes()
        melee=(ASSETS/'melee_mage/idle.png').read_bytes()
        ranged=(ASSETS/'ranged_mage/idle.png').read_bytes()
        self.assertNotEqual(original,melee)
        self.assertNotEqual(original,ranged)
        self.assertNotEqual(melee,ranged)

if __name__=='__main__':unittest.main()
