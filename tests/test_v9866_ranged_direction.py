"""Headless V9.8.66 direction tests. No real saves or SDL required."""
import unittest
from pathlib import Path
from PIL import Image
from systems.combat_skills import CombatSkills
from systems.ranged_cast_geometry import (cardinal_from_aim,
    staff_jewel_world, directional_preview_target, STAFF_JEWEL_PX64)
from systems.skill_animation_timeline import RANGED_TIMELINES
from tests.test_v9865_ranged_keyframe_rules import FakeProgress

ROOT=Path(__file__).resolve().parents[1]
AXES={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}


class DirectionalRangedTests(unittest.TestCase):
    def test_world_cast_target_follows_aim_in_all_four_directions(self):
        for facing,d in AXES.items():
            with self.subTest(facing=facing):
                actor=(400,500);goal=(400+210*d[0],500+210*d[1])
                combat=CombatSkills(FakeProgress())
                self.assertTrue(combat.cast('ranged_meteor',aim=goal,
                                            position=actor,obstacles=[],targets=[]))
                self.assertEqual(len(combat.pending),1)
                self.assertLessEqual(abs(combat.pending[0]['target_point'][0]-goal[0]),0.5)
                self.assertLessEqual(abs(combat.pending[0]['target_point'][1]-goal[1]),0.5)
                actions={a['sid']:a for a in combat.visual_actions}
                self.assertEqual(actions['ranged_meteor']['pos'], combat.pending[0]['target_point'])
                self.assertEqual(actions['ranged_meteor']['anchor'],'world')
                self.assertEqual(actions['ranged_staff_cast']['anchor'],'player')
                self.assertEqual(cardinal_from_aim(actions['ranged_staff_cast']['direction']),facing)
                self.assertAlmostEqual(combat.pending[0]['charge'],.65)
                self.assertLess(staff_jewel_world(actor,facing)[1],actor[1])

    def test_shield_all_directions_always_player_center(self):
        for facing,d in AXES.items():
            with self.subTest(facing=facing):
                combat=CombatSkills(FakeProgress())
                aim=(300+d[0]*160,300+d[1]*160)
                self.assertTrue(combat.cast('ranged_mana_shield',aim=aim,
                                            position=(300,300),obstacles=[],targets=[]))
                actions={a['sid']:a for a in combat.visual_actions}
                self.assertEqual(actions['ranged_mana_shield']['anchor'],'player')
                self.assertEqual(actions['ranged_mana_shield']['pos'],(300,300))
                self.assertEqual(actions['ranged_staff_cast']['anchor'],'player')
                self.assertEqual(cardinal_from_aim(actions['ranged_staff_cast']['direction']),facing)
                self.assertAlmostEqual(combat.pending[0]['charge'],.26)

    def test_staff_glyph_follows_real_jewel_for_four_actor_rows(self):
        sheet=Image.open(ROOT/'assets/characters/sprites/ranged_mage/cast.png').convert('RGBA')
        self.assertEqual(sheet.size,(384,256))
        for row,facing in enumerate(('down','left','right','up')):
            with self.subTest(facing=facing):
                px,py=STAFF_JEWEL_PX64[facing]
                # Staff jewel comes from row of correct profession actor, not a generic bow.
                self.assertGreater(sheet.getpixel((px,row*64+py))[3],0)
                wx,wy=staff_jewel_world((300,300),facing)
                self.assertTrue(260<=wx<=330 and 220<=wy<=280)

    def test_cardinals_and_unchanged_damage_frame(self):
        for face,vector in AXES.items():
            self.assertEqual(cardinal_from_aim(vector),face)
        self.assertAlmostEqual(RANGED_TIMELINES['ranged_meteor'].event_time,.65)
        self.assertAlmostEqual(RANGED_TIMELINES['ranged_mana_shield'].event_time,.26)

if __name__=='__main__':unittest.main()
