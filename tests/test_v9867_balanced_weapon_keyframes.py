"""V9.8.67 balanced weapon transformation and keyframe combat tests.

All combat data lives in a fake progress object; real save data is untouched.
"""
import unittest
from pathlib import Path
from PIL import Image
from systems.combat_skills import CombatSkills
from systems.skill_animation_timeline import BALANCED_TIMELINES

ROOT=Path(__file__).resolve().parents[1]

class FakeProgress:
    def __init__(self):
        self.player={
            'class_id':'balanced_mage','level':20,'hp':350,'max_hp':350,
            'mp':500,'max_mp':500,'skill_levels':{
                'balanced_form':1,'balanced_arrow':1,'balanced_slash':1,
                'balanced_burst':1,'balanced_spirit':1,'balanced_haste':1,
                'balanced_lifesteal':1,'balanced_drive':1,'magic_bolt':1,
            }
        }
        self.stat={'physical_attack':92,'magic_attack':101,'physical_defense':20,
                   'magic_defense':25,'max_hp':350,'max_mp':500,
                   'crit_rate':0,'crit_damage':150,'mana_regen_per_5s':0,
                   'movement_bonus':0}
    def snapshot(self):return {'player':self.player.copy(),'stats':self.stat.copy()}
    def reload(self):return self.player
    def save(self):pass

def ticks(c,n,dt=.01):
    for _ in range(n):c.update(dt)

class BalancedKeyframeTests(unittest.TestCase):
    def test_frame_timings(self):
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_burst'].event_time,.35)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time, .7*7/12)
        for spec in BALANCED_TIMELINES.values():
            self.assertEqual(spec.frame_at(spec.event_time),spec.event_frame)

    def test_form_changes_weapon_no_combo_or_spirit_reset(self):
        c=CombatSkills(FakeProgress());c.combo=7;c.combo_remaining=2.5;c.spirit=34.
        self.assertTrue(c.cast('balanced_form',position=(100,100)))
        self.assertEqual(c.form,'melee');self.assertEqual(c.combo,7);self.assertEqual(c.spirit,34.)
        self.assertEqual(c.visual_actions[-1]['sid'],'balanced_form_to_melee')
        ticks(c,101)
        self.assertTrue(c.cast('balanced_form',position=(100,100)))
        self.assertEqual(c.form,'ranged')
        self.assertEqual(c.visual_actions[-1]['sid'],'balanced_form_to_ranged')

    def test_arrow_spawns_exactly_on_bowstring_release(self):
        c=CombatSkills(FakeProgress());t={'x':120,'y':0,'hp':900,'magic_defense':0,'radius':15}
        self.assertTrue(c.cast('balanced_arrow',position=(0,0),aim=(250,0),targets=[t]))
        self.assertEqual(len(c.effects),0)
        ticks(c,29)
        self.assertEqual(len(c.effects),0);self.assertEqual(t['hp'],900)
        c.update(.01)
        self.assertTrue(any(fx['sid']=='balanced_arrow' for fx in c.effects))
        ticks(c,30)
        self.assertLess(t['hp'],900)
        before=t['hp'];ticks(c,50)
        self.assertEqual(t['hp'],before)

    def test_slash_one_hit_on_arc_frame_with_haste(self):
        p=FakeProgress();c=CombatSkills(p)
        c.form='melee';t={'x':65,'y':0,'hp':900,'radius':10,'physical_defense':0}
        self.assertTrue(c.cast('balanced_slash',position=(0,0),aim=(80,0),targets=[t]))
        self.assertEqual(c.cooldowns['balanced_slash'],0)
        impact=BALANCED_TIMELINES['balanced_slash'].event_time/1.06
        while_ticks=int((impact-.001)/.01)
        ticks(c,while_ticks)
        self.assertEqual(t['hp'],900)
        ticks(c,2)
        self.assertLess(t['hp'],900)
        damage=t['hp'];ticks(c,60)
        self.assertEqual(t['hp'],damage)
        self.assertTrue(c.cast('balanced_slash',position=(0,0),aim=(80,0),targets=[t]))

    def test_burst_release_and_combo_spirit_reset(self):
        c=CombatSkills(FakeProgress());c.combo=8;c.combo_remaining=2.5;c.spirit=40.
        enemies=[{'x':120,'y':-42,'hp':2000,'radius':8},
                 {'x':260,'y':-42,'hp':2000,'radius':8},
                 {'x':120,'y':180,'hp':2000,'radius':8}]
        self.assertTrue(c.cast('balanced_burst',position=(0,0),aim=(650,0),targets=enemies))
        self.assertEqual((c.combo,c.spirit),(0,0))
        ticks(c,34)
        self.assertEqual([e['hp'] for e in enemies],[2000]*3)
        c.update(.01)
        self.assertLess(enemies[0]['hp'],2000)
        self.assertLess(enemies[1]['hp'],2000)
        self.assertEqual(enemies[2]['hp'],2000)
        self.assertEqual(len([x for x in c.effects if x['sid']=='balanced_burst']),1)
        after=[e['hp'] for e in enemies];ticks(c,30)
        self.assertEqual([e['hp'] for e in enemies],after)
        self.assertEqual((c.combo,c.spirit),(0,0))

    def test_render_uses_authored_images_and_no_simple_blade_line(self):
        art=ROOT/'assets/effects/skills/balanced_mage'
        for fn in ('bow_summon.png','blade_summon.png','bow_ready.png','blade_ready.png',
                   'arrow_cast.png','burst_cast.png','slash_cast.png',
                   'arrow_projectile.png','burst_beam.png'):
            im=Image.open(art/fn)
            self.assertEqual(im.mode,'RGBA',fn)
            self.assertIsNotNone(im.getchannel('A').getbbox(),fn)
        self.assertEqual(Image.open(art/'bow_summon.png').size,(960,108))
        # V9.8.68 extended blade summon to twelve 160px frames.
        self.assertEqual(Image.open(art/'blade_summon.png').size,(1920,108))
        player=(ROOT/'systems/player_entity.py').read_text()
        self.assertNotIn('_draw_balanced_melee_blade',player)
        self.assertIn('draw_weapon(',player)
        renderer=(ROOT/'systems/combat_skill_renderer.py').read_text()
        self.assertIn('self.balanced_art.draw_projectile_or_beam',renderer)

if __name__=='__main__':unittest.main()
