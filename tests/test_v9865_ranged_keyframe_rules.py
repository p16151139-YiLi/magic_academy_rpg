"""V9.8.65 headless gameplay+art keyframe checks, never modify real user saves."""
import unittest
from unittest.mock import patch
from pathlib import Path
from PIL import Image
from systems.combat_skills import CombatSkills
from systems.skill_animation_timeline import RANGED_TIMELINES
ROOT=Path(__file__).resolve().parents[1]

class FakeProgress:
    def __init__(self):
        self.player={
            'class_id':'ranged_mage','level':20,'hp':300,'max_hp':300,
            'mp':200,'max_mp':200,'skill_levels':{
                'ranged_meteor':1,'ranged_mana_shield':1,
                'ranged_focus':1,'ranged_arcane_power':1,
                'magic_bolt':1,'mana_recovery':1,
            }
        }
        self.s={'max_hp':300,'max_mp':200,'physical_attack':10,
                'magic_attack':90,'physical_defense':15,'magic_defense':20,
                'crit_rate':0,'crit_damage':150,'mana_regen_per_5s':5,
                'movement_bonus':0.03}
        self.saves=0
    def snapshot(self):return {'player':self.player.copy(),'stats':self.s.copy()}
    def reload(self):return self.player
    def save(self):self.saves+=1

def tick(combat,n,dt):
    for _ in range(n):combat.update(dt)

class RangedKeyframeTests(unittest.TestCase):
    def test_exact_timings(self):
        self.assertAlmostEqual(RANGED_TIMELINES['ranged_meteor'].event_time,.65)
        self.assertAlmostEqual(RANGED_TIMELINES['ranged_mana_shield'].event_time,.26)
        self.assertEqual(RANGED_TIMELINES['ranged_meteor'].frame_at(.65),8)
        self.assertEqual(RANGED_TIMELINES['ranged_mana_shield'].frame_at(.26),4)

    def test_meteor_damage_only_on_visible_impact_frame_and_once(self):
        c=CombatSkills(FakeProgress())
        enemy={'position':(180.,0.),'hp':900.,'magic_defense':0.,'physical_defense':0.}
        self.assertTrue(c.cast('ranged_meteor',aim=(180,0),position=(0,0),targets=[enemy],obstacles=[]))
        self.assertEqual(enemy['hp'],900)
        tick(c,64,.01);self.assertEqual(enemy['hp'],900.)
        self.assertEqual(len(c.pending),1)
        c.update(.01)
        self.assertLess(enemy['hp'],900)
        self.assertEqual(len(c.pending),0)
        after=enemy['hp']
        tick(c,36,.01);self.assertEqual(enemy['hp'],after)
        self.assertEqual(len(c.visual_actions),0)

    def test_meteor_impact_uses_the_rendered_terrain_clipped_center(self):
        combat = CombatSkills(FakeProgress())
        enemy = {'position': (150., 20.), 'hp': 900., 'magic_defense': 0.}
        self.assertTrue(combat.cast('ranged_meteor', aim=(300, 0), position=(0, 0),
                                    targets=[enemy], obstacles=[(160, -10, 10, 20)]))
        marker = next(a['pos'] for a in combat.visual_actions if a['sid'] == 'ranged_meteor')
        self.assertLess(marker[0], 160)
        with patch('systems.enemy_collision.line_clear', return_value=True) as line_clear:
            tick(combat, 65, .01)
        line_clear.assert_called_once_with(marker, enemy['position'], combat.obstacles, 'aoe')
        self.assertLess(enemy['hp'], 900)

    def test_shield_only_when_formed_no_duplicate_protection(self):
        c=CombatSkills(FakeProgress())
        self.assertTrue(c.cast('ranged_mana_shield',position=(0,0)))
        tick(c,25,.01)
        self.assertEqual(c.shield,0)
        self.assertNotIn('ranged_mana_shield',c.buffs)
        c.update(.01)
        self.assertEqual(c.shield,40.)
        self.assertIn('ranged_mana_shield',c.buffs)
        tick(c,40,.01)
        self.assertEqual(c.shield,40.)

    def test_cancel_if_locked_or_unlearned(self):
        c=CombatSkills(FakeProgress())
        self.assertTrue(c.cast('ranged_meteor',aim=(180,0),position=(0,0)))
        self.assertFalse(c.cast('ranged_mana_shield',position=(0,0)))
        c.progress.player['skill_levels']['ranged_mana_shield']=0
        tick(c,100,.01)
        self.assertFalse(c.cast('ranged_mana_shield',position=(0,0)))

    def test_passives_have_no_manual_cast_and_ambient_only(self):
        c=CombatSkills(FakeProgress())
        self.assertFalse(c.cast('ranged_focus'))
        self.assertFalse(c.cast('ranged_arcane_power'))
        c.progress.player['mp']=70
        c.refresh()
        tick(c,51,.1)
        self.assertTrue(any(fx['sid']=='ranged_focus' for fx in c.visual_actions))
        self.assertGreater(c.progress.player['mp'],70)

    def test_images_use_authored_rgba_frames(self):
        for spec in RANGED_TIMELINES.values():
            with self.subTest(skill=spec.skill_id):
                path=ROOT/'assets/effects/skills/ranged_mage'/spec.filename
                self.assertTrue(path.is_file())
                im=Image.open(path)
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(im.size,(1024,768))
                self.assertEqual(im.getpixel((0,0))[3],0)
                self.assertEqual(im.getpixel((1023,0))[3],0)
                for i in range(12):
                    cell=im.crop(((i%4)*256,(i//4)*256,(i%4+1)*256,(i//4+1)*256))
                    self.assertIsNotNone(cell.getchannel('A').getbbox())

if __name__=='__main__':unittest.main()
