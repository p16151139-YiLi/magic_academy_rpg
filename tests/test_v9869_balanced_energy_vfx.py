"""V9.8.69 game-ready, no-Pygame asset and keyframe acceptance tests."""
import json
import unittest
from pathlib import Path
from PIL import Image,ImageChops
from systems.skill_animation_timeline import BALANCED_TIMELINES
from tests.test_v9867_balanced_weapon_keyframes import FakeProgress, ticks
from systems.combat_skills import CombatSkills

ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/balanced_mage'

class TestBalancedEnergyVfx(unittest.TestCase):
    def test_compositable_four_direction_safe_assets(self):
        for fn,n in [('form_bow_to_blade_fx.png',8),('form_blade_to_bow_fx.png',8),
                     ('arrow_draw_12_fx.png',12),('bow_ready_energy.png',1)]:
            with self.subTest(fn=fn), Image.open(FX/fn) as im:
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(im.size,(112*n,144))
                self.assertEqual(im.getpixel((0,0))[3],0)
                self.assertIsNotNone(im.getchannel('A').getbbox())
                self.assertGreater(im.getchannel('A').getextrema()[1],200)
                self.assertTrue(any(im.crop((112*i,0,112*(i+1),144)).getbbox() for i in range(n)))

    def test_reverse_uses_identical_compatible_pivots(self):
        a=Image.open(FX/'form_bow_to_blade_fx.png').convert('RGBA')
        b=Image.open(FX/'form_blade_to_bow_fx.png').convert('RGBA')
        for i in range(8):
            self.assertIsNone(ImageChops.difference(
                a.crop((112*i,0,112*(i+1),144)),
                b.crop((112*(7-i),0,112*(8-i),144))).getbbox())

    def test_gameplay_arrow_release_at_same_exact_art_frame(self):
        spec=BALANCED_TIMELINES['balanced_arrow']
        meta=json.loads((FX/'v9869_asset_manifest.json').read_text(encoding='utf8'))
        self.assertEqual(meta['arrow']['event_frame_zero_based'],spec.event_frame)
        self.assertAlmostEqual(meta['arrow']['event_seconds'],spec.event_time)
        self.assertEqual(meta['arrow']['frames'],spec.frames)
        c=CombatSkills(FakeProgress())
        t={'x':130,'y':0,'hp':400,'radius':10}
        self.assertTrue(c.cast('balanced_arrow',position=(0,0),aim=(220,0),targets=[t]))
        ticks(c,29)
        self.assertFalse(any(x['sid']=='balanced_arrow' for x in c.effects))
        c.update(.01)
        self.assertEqual(len([x for x in c.effects if x['sid']=='balanced_arrow']),1)

    def test_form_switch_does_not_reset_combo_or_spirit(self):
        c=CombatSkills(FakeProgress());c.combo=6;c.combo_remaining=2.5;c.spirit=29
        self.assertTrue(c.cast('balanced_form',position=(0,0)))
        self.assertEqual((c.combo,c.spirit),(6,29))
        self.assertEqual(c.visual_actions[-1]['sid'],'balanced_form_to_melee')

    def test_renderer_wires_no_duplicate_actor_and_aims_four_directions(self):
        art=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        actor=(ROOT/'systems/player_entity.py').read_text(encoding='utf8')
        self.assertIn('arrow_draw_12_fx.png',art)
        self.assertIn('form_bow_to_blade_fx.png',art)
        self.assertIn('form_blade_to_bow_fx.png',art)
        self.assertIn("pygame.transform.rotate(image,90)",art)
        self.assertIn("pygame.transform.rotate(image,-90)",art)
        self.assertIn('self._balanced_arrow_remaining<=0',actor)
        self.assertIn('draw_weapon(',actor)

if __name__=='__main__':unittest.main()
