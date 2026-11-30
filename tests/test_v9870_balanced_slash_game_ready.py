"""V9.8.70 headless tests: melee slash and flight animation are separate skills."""
import json
import unittest
from pathlib import Path
from PIL import Image,ImageChops
from systems.skill_animation_timeline import BALANCED_TIMELINES
from systems.combat_skills import CombatSkills
from tests.test_v9867_balanced_weapon_keyframes import FakeProgress,ticks

ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/balanced_mage'

class TestBalancedSlashGameReady(unittest.TestCase):
    def test_game_ready_artist_frames_and_manifest(self):
        meta=json.loads((FX/'v9870_slash_and_arrow_manifest.json').read_text(encoding='utf8'))
        with Image.open(FX/'slash_swing_12_fx.png') as im:
            self.assertEqual((im.mode,im.size),('RGBA',(1536,128)))
            self.assertEqual(im.getpixel((0,0))[3],0)
            frames=[im.crop((128*i,0,128*(i+1),128)) for i in range(12)]
            self.assertTrue(all(f.getchannel('A').getbbox() for f in frames))
            self.assertNotEqual(frames[0].tobytes(),frames[7].tobytes())
            self.assertGreater(max(frames[7].getchannel('A').getextrema()),200)
        self.assertEqual(meta['balanced_slash']['impact_frame_zero_based'],7)
        self.assertAlmostEqual(meta['balanced_slash']['impact_time_seconds'],BALANCED_TIMELINES['balanced_slash'].event_time)
        self.assertEqual(meta['balanced_slash']['range_world_pixels'],90)
        self.assertTrue(meta['balanced_slash']['no_projectile'])
        with Image.open(FX/'arrow_projectile_8.png') as im:
            self.assertEqual((im.mode,im.size),('RGBA',(768,48)))
            self.assertEqual(im.getpixel((0,0))[3],0)
            self.assertTrue(all(im.crop((i*96,0,(i+1)*96,48)).getchannel('A').getbbox() for i in range(8)))
            self.assertNotEqual(im.crop((0,0,96,48)).tobytes(),im.crop((3*96,0,4*96,48)).tobytes())

    def test_melee_slash_single_hit_no_flying_sword_or_range_leakage(self):
        c=CombatSkills(FakeProgress());c.form='melee'
        targets=[{'x':65,'y':0,'hp':500,'radius':10,'physical_defense':0},
                 {'x':-65,'y':0,'hp':500,'radius':10,'physical_defense':0},
                 {'x':150,'y':0,'hp':500,'radius':10,'physical_defense':0},
                 {'x':0,'y':80,'hp':500,'radius':8,'physical_defense':0}]
        self.assertTrue(c.cast('balanced_slash',position=(0,0),aim=(180,0),targets=targets))
        self.assertEqual(c.cooldowns['balanced_slash'],0.)
        self.assertEqual(len(c.effects),0)
        impact=BALANCED_TIMELINES['balanced_slash'].event_time/1.06
        ticks(c,int((impact-.001)/.01))
        self.assertEqual([t['hp'] for t in targets],[500]*4)
        ticks(c,2)
        self.assertLess(targets[0]['hp'],500)
        self.assertEqual([t['hp'] for t in targets[1:]],[500]*3)
        self.assertFalse(any(fx.get('sid')=='balanced_slash' and fx['kind']=='projectile' for fx in c.effects))
        prior=targets[0]['hp'];ticks(c,30)
        self.assertEqual(prior,targets[0]['hp'])

    def test_ranged_arrow_only_spawns_after_release_and_uses_flight_clock(self):
        c=CombatSkills(FakeProgress())
        self.assertEqual(c.form,'ranged')
        self.assertTrue(c.cast('balanced_arrow',position=(0,0),aim=(550,0),targets=[]))
        ticks(c,29)
        self.assertFalse(any(fx.get('sid')=='balanced_arrow' for fx in c.effects))
        c.update(.01)
        arrow=[fx for fx in c.effects if fx.get('sid')=='balanced_arrow']
        self.assertEqual(len(arrow),1)
        self.assertEqual(arrow[0]['kind'],'projectile')
        self.assertAlmostEqual(arrow[0]['elapsed'],.01)
        old=arrow[0]['position'][0]
        c.update(.10)
        self.assertGreater(arrow[0]['position'][0],old)
        self.assertAlmostEqual(arrow[0]['elapsed'],.11)
        self.assertTrue(arrow[0]['position'][0]<=550)

    def test_skill_renderer_actor_weapon_cues(self):
        script=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        player=(ROOT/'systems/player_entity.py').read_text(encoding='utf8')
        combat=(ROOT/'systems/combat_skills.py').read_text(encoding='utf8')
        self.assertIn("'slash_swing_12_fx.png'",script)
        self.assertIn('self.slash_fx',script)
        self.assertIn("sid=='balanced_slash' and self.slash_fx",script)
        self.assertIn('draw_swing_weapon(',script)
        self.assertIn('draw_swing_weapon(',player)
        self.assertIn('self._balanced_slash_remaining',player)
        self.assertIn("'arrow_projectile_8.png'",script)
        self.assertIn("fx.get('elapsed',0.)",script)
        self.assertIn("fx['elapsed']=fx.get('elapsed',0.)+dt",combat)
        self.assertEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)

if __name__=='__main__':unittest.main()
