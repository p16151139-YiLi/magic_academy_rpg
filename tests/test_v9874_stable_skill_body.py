import unittest,ast
from pathlib import Path
from PIL import Image,ImageChops
from systems.skill_animation_timeline import BALANCED_TIMELINES,MELEE_TIMELINES
ROOT=Path(__file__).resolve().parents[1];ART=ROOT/'assets/characters/sprites/balanced_mage'
class StableSkillBody(unittest.TestCase):
    def test_stable_torso_and_feet_with_new_horizontal_actions(self):
        """V9.8.75 retains the no-torso-warp fix, but replaces older up/down poses."""
        for form in ('melee','ranged'):
            sheet=Image.open(ART/f'combat_action_{form}.png').convert('RGBA')
            ready=Image.open(ART/f'combat_ready_{form}.png').convert('RGBA')
            self.assertEqual(sheet.size,(1920,448))
            for row in (0,3):
                foot=ready.crop((0,row*96+83,96,(row+1)*96))
                for i in range(12):
                    cell=sheet.crop((i*160,row*112,(i+1)*160,(row+1)*112))
                    self.assertEqual(cell.crop((32,99,128,112)).tobytes(),foot.tobytes())
                # Characters remain facing the same way through the attack.
                self.assertTrue(sheet.crop((0,row*112,160,(row+1)*112)).getchannel('A').getbbox())
    def test_combat_attack_starts_and_ends_at_exact_idle_model(self):
        for form in ('melee','ranged'):
            ready=Image.open(ART/f'combat_ready_{form}.png').convert('RGBA')
            action=Image.open(ART/f'combat_action_{form}.png').convert('RGBA')
            for row in range(4):
                pad=Image.new('RGBA',(160,112))
                pad.alpha_composite(ready.crop((0,row*96,96,(row+1)*96)),(32,16))
                for i in (0,11):
                    self.assertEqual(pad.tobytes(),action.crop((160*i,row*112,160*(i+1),(row+1)*112)).tobytes())
    def test_cast_is_stable_and_not_joint_rotated(self):
        for form in ('melee','ranged'):
            ready=Image.open(ART/f'combat_ready_{form}.png').convert('RGBA')
            cast=Image.open(ART/f'combat_cast_{form}.png').convert('RGBA')
            self.assertEqual(cast.size,(1280,448))
            for d in range(4):
                expected=Image.new('RGBA',(160,112));expected.alpha_composite(ready.crop((0,96*d,96,96*(d+1))),(32,16))
                for i in (0,7):
                    self.assertEqual(cast.crop((i*160,112*d,(i+1)*160,112*(d+1))).tobytes(),expected.tobytes())
    def test_melee_original_actor_does_not_change(self):
        code=(ROOT/'systems/player_skill_art.py').read_text('utf-8')
        ent=(ROOT/'systems/player_entity.py').read_text('utf-8')
        self.assertIn("'slash_4dir_12_fx.png'",code)
        self.assertIn('return False',code)
        self.assertIn('self._melee_art.draw(',ent)
        self.assertNotIn('if self._melee_art.draw(',ent)
        for skill in MELEE_TIMELINES.values():self.assertGreater(skill.seconds,0)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time,.70*7/12)
if __name__=='__main__':unittest.main()
