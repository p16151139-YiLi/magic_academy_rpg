"""V9.8.63: asset, class separation and animation state tests; no SDL required."""
from __future__ import annotations
import importlib.util
import json
import sys
import types
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
CONFIG=json.loads((ROOT/'data/characters/animation_config.json').read_text(encoding='utf-8'))
STATES=CONFIG['states']


def animator_type():
    spec=importlib.util.spec_from_file_location('_test_player_animator',ROOT/'systems/player_animator.py')
    module=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.PlayerAnimator


class ProfessionAnimationTests(unittest.TestCase):
    def test_exactly_correct_full_set_for_each_class(self):
        for class_id in CONFIG['classes']:
            for state,count in STATES.items():
                with self.subTest(cls=class_id,state=state):
                    path=ROOT/'assets/characters/sprites'/class_id/(state+'.png')
                    self.assertTrue(path.is_file(),str(path))
                    with Image.open(path) as im:
                        self.assertEqual(im.mode,'RGBA')
                        self.assertEqual(im.size,(64*count,64*4))
                        for r in range(4):
                            for col in range(count):
                                region=im.crop((col*64,r*64,(col+1)*64,(r+1)*64))
                                self.assertIsNotNone(region.getchannel('A').getbbox())
                                self.assertEqual(region.getpixel((0,0))[3],0)
                                self.assertEqual(region.getpixel((63,0))[3],0)

    def test_character_feet_stable_and_separate_professions(self):
        for class_id in CONFIG['classes']:
            for state in ('idle','walk'):
                im=Image.open(ROOT/'assets/characters/sprites'/class_id/(state+'.png')).convert('RGBA')
                n=STATES[state]
                for d in range(4):
                    for i in range(n):
                        frame=im.crop((64*i,64*d,64*(i+1),64*(d+1)))
                        bbox=frame.getchannel('A').getbbox()
                        self.assertGreaterEqual(bbox[3],60,'feet should be near same anchor')
                        self.assertLessEqual(bbox[3],64)
        from hashlib import sha256
        identities=[sha256((ROOT/'assets/characters/sprites'/c/'idle.png').read_bytes()).hexdigest()
                    for c in CONFIG['classes']]
        self.assertEqual(len(set(identities)),3)

    def test_no_balanced_sprite_substitution_for_known_profession(self):
        # Load just the pure path selector with a harmless pygame module stub.
        previous=sys.modules.get('pygame')
        fake=types.ModuleType('pygame')
        sys.modules['pygame']=fake
        try:
            spec=importlib.util.spec_from_file_location('_test_player_sprite_loader',ROOT/'systems/player_sprite_loader.py')
            module=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            loader=module.PlayerSpriteLoader(ROOT)
            for cls in CONFIG['classes']:
                for state in STATES:
                    p,fallback=loader._sheet_path(cls,state)
                    self.assertEqual(p,ROOT/'assets/characters/sprites'/cls/(state+'.png'))
                    self.assertFalse(fallback)
        finally:
            if previous is not None:sys.modules['pygame']=previous
            else:sys.modules.pop('pygame',None)

    def test_action_is_one_shot_and_walk_not_interrupt(self):
        cls=animator_type()
        a=cls('melee_mage')
        for direction in CONFIG['directions']:
            for state,count in STATES.items():
                a.register(state,direction,[object() for _ in range(count)])
        a.set_animation('walk','down')
        self.assertEqual(a.state,'walk')
        self.assertTrue(a.play_once('attack',direction='up',duration=.42))
        a.update(.12)
        self.assertEqual((a.state,a.direction),('attack','up'))
        a.set_animation('walk','right')
        self.assertEqual((a.state,a.direction),('attack','up'))
        a.update(.4)
        self.assertEqual((a.state,a.direction),('walk','right'))
        a.play_once('cast',duration=.5)
        a.update(.12)
        self.assertTrue(a.play_once('hurt',duration=.25))
        self.assertFalse(a.play_once('cast',duration=.3))
        a.update(.26)
        self.assertEqual(a.state,'walk')

    def test_only_successful_skills_play_actions_and_balanced_forms_sync(self):
        code=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
        self.assertIn('if success:\n                    self.player.form=',code)
        self.assertIn('self.player.play_skill_animation(sid',code)
        self.assertIn('self.player.form=self.combat_skills.form',code)
        entity=(ROOT/'systems/player_entity.py').read_text(encoding='utf-8')
        self.assertIn("self.class_id == 'balanced_mage' and self.form == 'melee'",entity)
        self.assertIn("{'melee_empowered_slash', 'balanced_slash'}",entity)

if __name__=='__main__':unittest.main()
