import unittest,random,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]/'runtime'))
from gatekeeper_boss import *

class TestBoss(unittest.TestCase):
    def test_first_phase_cycle(self):
        b=GatekeeperBoss(seed=1);p=Player(390,180)
        ev=[]
        for _ in range(50):ev.extend(b.advance(.1,p))
        self.assertEqual([e.data['skill'] for e in ev if e.tag=='cast_begin'][:2],['charged_slash','equipment_break'])
    def test_core_starts_at_15_and_expires(self):
        b=GatekeeperBoss();p=Player(400,180)
        b.advance(15.01,p);self.assertTrue(b.core_exposed)
        b.advance(5.1,p);self.assertFalse(b.core_exposed)
    def test_core_repeated_and_at_most_once_window(self):
        b=GatekeeperBoss();p=Player(700,300)
        b.advance(15.01,p);b.strike_core(320);h=b.hp
        b.strike_core(1000);self.assertEqual(b.hp,h)
        b.advance(15,p);self.assertTrue(b.core_exposed)
        b.strike_core(400);self.assertEqual(b.hp,h-1400)
    def test_core_cannot_skip_phase2(self):
        b=GatekeeperBoss();p=Player(700,300)
        for _ in range(8):
            b.advance(15,p)
            if b.phase==2:break
            b.strike_core(400)
        self.assertEqual(b.phase,2)
        self.assertEqual(b.hp,7000)
    def test_core_multiplier(self):
        b=GatekeeperBoss();p=Player(360,180)
        b._harm(p,False,1.0)
        before=[e.data['raw'] for e in b.events if e.tag=='damage_request'][-1]
        b.core_exposed=True;b._harm(p,False,1.)
        after=[e.data['raw'] for e in b.events if e.tag=='damage_request'][-1]
        self.assertEqual(after,2*before)
    def test_binding_is_ranged_projectile(self):
        b=GatekeeperBoss();p=Player(700,180)
        b.cast('binding_strike',p)
        self.assertEqual(len(b.projectiles),0)
        b.advance(.36,p);self.assertEqual(len(b.projectiles),1)
        self.assertTrue(any(e.tag=='binding_projectile_spawn' for e in b.events))
    def test_projectile_wall_block(self):
        b=GatekeeperBoss(walls=[Wall(395,140,10,85)])
        p=Player(430,180)
        b.cast('binding_strike',p)
        events=b.advance(1,p)
        self.assertFalse(any(e.tag=='player_bound' for e in events))
        self.assertTrue(any(e.tag=='binding_blocked_by_terrain' for e in events))
    def test_projectile_hits_player_if_clear(self):
        b=GatekeeperBoss();p=Player(435,180)
        b.cast('binding_strike',p)
        events=b.advance(1,p)
        self.assertTrue(any(e.tag=='player_bound' for e in events))
        self.assertGreater(p.bound_until,b.elapsed-.8)
    def test_lightning_locks_original_player_location(self):
        b=GatekeeperBoss();p=Player(390,200)
        b.cast('lightning',p)
        self.assertAlmostEqual(b.marks[0].x,390)
        p.x=660;p.y=500
        events=b.advance(1.5,p)
        self.assertFalse(any(e.tag=='damage_request' for e in events))
    def test_lightning_lands_if_still_there(self):
        b=GatekeeperBoss();p=Player(390,200)
        b.cast('lightning',p)
        events=b.advance(1.5,p)
        self.assertTrue(any(e.tag=='damage_request' for e in events))
    def test_fire_random_positions_and_at_most_three_hits(self):
        b=GatekeeperBoss();p=Player(400,220)
        b.cast('fire_rain',p)
        self.assertGreaterEqual(len(b.marks),5)
        self.assertGreater(len(set((m.x,m.y) for m in b.marks)),3)
        self.assertTrue(all(b._valid_ground(m.x,m.y) for m in b.marks))
        cast_id=b.cast_id
        b.cast_hit_count[cast_id]=3
        events=b.advance(3.,p)
        self.assertFalse(any(e.tag=='damage_request' and e.data['type']=='magic' for e in events if e.tag=='damage_request'))
    def test_fire_skips_blocking_ground(self):
        b=GatekeeperBoss(walls=[Wall(100,100,300,200,blocks_spell_target=True)])
        p=Player(700,500);b.cast('fire_rain',p)
        self.assertTrue(all(not b.walls[0].contains(m.x,m.y) for m in b.marks))
    def test_equipment_break_100_percent_five_seconds(self):
        b=GatekeeperBoss();p=Player(450,180)
        b.next_cast_at=1000  # Isolate status duration from the normal fixed skill cycle.
        b.cast('equipment_break',p)
        b.advance(.5,p)
        self.assertFalse(p.armor_numeric_active)
        self.assertGreaterEqual(p.equipment_suppressed_until-b.elapsed,4.8)
        b.advance(5.1,p)
        self.assertTrue(p.armor_numeric_active)
    def test_equipment_break_obstructed(self):
        b=GatekeeperBoss(walls=[Wall(375,135,15,100)])
        p=Player(450,180);b.cast('equipment_break',p)
        b.advance(.6,p)
        self.assertTrue(p.armor_numeric_active)
    def test_second_phase_transition_and_countdown(self):
        b=GatekeeperBoss();p=Player(660,400)
        b.strike_boss(30000)
        self.assertEqual(b.phase,2)
        b.advance(1,p)
        self.assertEqual(b.phase2_countdown_left,300)
        b.advance(1.2,p)
        self.assertLess(b.phase2_countdown_left,300)
    def test_phase2_adaptive_pairs(self):
        b=GatekeeperBoss();p=Player(700,400)
        b.strike_boss(30000);b.advance(1.81,p)
        for _ in range(10):b.observe('ranged')
        for _ in range(10):
            pair=b.choose_pair()
            self.assertTrue(pair in COMBOS)
            self.assertEqual(len(pair),2)
            self.assertNotIn('ultimate_slash',pair)
    def test_ultimate_after_300_seconds_not_early(self):
        b=GatekeeperBoss();p=Player(700,500)
        b.strike_boss(30000);b.advance(1.81,p)
        b.advance(299,p)
        self.assertFalse(b.ultimate_started)
        events=b.advance(1.2,p)
        self.assertTrue(b.ultimate_started)
        self.assertTrue(any(e.tag=='ultimate_start' for e in events))
        b.advance(2.3,p)
        self.assertTrue(p.forced_defeat)
    def test_boss_dead_cancels_ultimate(self):
        b=GatekeeperBoss();p=Player(700,500)
        b.strike_boss(90000)
        self.assertTrue(b.dead)
        b.advance(600,p)
        self.assertFalse(p.forced_defeat)
    def test_wall_swept_segment(self):
        wall=Wall(10,10,4,20)
        self.assertIsNotNone(first_block((0,20),(90,20),[wall]))
        self.assertIsNone(first_block((0,0),(90,0),[wall]))
    def test_nothing_spawns_in_safe_scenes(self):
        b=GatekeeperBoss()
        self.assertEqual(b.arena,(0,0,900,600))
        self.assertEqual(b.phase,1)

if __name__=='__main__':unittest.main()
