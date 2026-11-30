"""Headless tests for V9.8.72 true moving combat actor and unchanged keyframes."""
import unittest
from pathlib import Path
from PIL import Image, ImageChops
from systems.skill_animation_timeline import BALANCED_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
CHAR=ROOT/'assets/characters/sprites/balanced_mage'

class TestBalancedCombatMotion(unittest.TestCase):
    def test_new_directional_no_book_actor_sheets(self):
        for form in ('melee','ranged'):
            for kind,cols,width,height in (('action',12,160,112),('walk',6,96,96)):
                with Image.open(CHAR/f'combat_{kind}_{form}.png') as im:
                    self.assertEqual(im.mode,'RGBA')
                    self.assertEqual(im.size,(cols*width,4*height))
                    for direction in range(4):
                        frames=[im.crop((n*width,direction*height,(n+1)*width,(direction+1)*height))
                                for n in range(cols)]
                        for frame in frames:
                            self.assertIsNotNone(frame.getchannel('A').getbbox())
                            self.assertEqual(frame.getpixel((0,0))[3],0)
                        changed=sum(bool(ImageChops.difference(frames[n],frames[n+1]).getbbox())
                                    for n in range(cols-1))
                        self.assertGreaterEqual(changed,5)

    def test_runtime_renders_motion_before_ready(self):
        code=(ROOT/'systems/balanced_skill_art.py').read_text('utf8')
        entity=(ROOT/'systems/player_entity.py').read_text('utf8')
        self.assertIn('combat_action_{form}.png',code)
        self.assertIn('combat_walk_{form}.png',code)
        self.assertIn("action_skill=='balanced_slash'",code)
        self.assertIn("action_skill=='balanced_arrow'",code)
        self.assertIn("state=='walk'",code)
        self.assertIn('action_progress=action_progress',entity)
        self.assertIn('walk_frame=self.animator.frame_index',entity)
        self.assertIn('self._balanced_active_skill=skill_id',entity)

    def test_hit_and_release_timing_not_changed(self):
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time,0.7*7/12)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,0.30)
        from systems.combat_skills import CombatSkills
        from tests.test_v9867_balanced_weapon_keyframes import FakeProgress
        c=CombatSkills(FakeProgress())
        self.assertEqual((c.combo,c.spirit),(0,0))

if __name__=='__main__':unittest.main()
