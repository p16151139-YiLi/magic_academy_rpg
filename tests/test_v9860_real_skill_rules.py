"""V9.8.60: headless rules tests; no fake SDL renderer."""
import json
import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from systems import character_progression as prog
from systems import skill_tree
from systems.combat_skills import CombatSkills, mitigation, world_collision_end

ROOT=Path(__file__).resolve().parents[1]

class FakeRNG:
    def __init__(self,result):self.result=result
    def random(self):return self.result

class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'data/player/player_data.json'
        self.path.parent.mkdir(parents=True)
        self.basic={
            'class_id':'balanced_mage','class_name':'均衡型法師','level':1,
            'exp':0,'exp_to_next_level':100,'gold':0,'hp':100,'max_hp':100,
            'mp':72,'max_mp':72,'base_stats':prog.defaults('balanced_mage'),
            'unspent_points':0,'allocated_points':0,'skill_schema_version':2,
            'skill_points':0,'skill_levels':{},'unlocked_skills':[],
            'hidden_talents':{}}
        self.set_player('balanced_mage')
        p=patch.object(prog,'PLAYER',self.path);p.start();self.addCleanup(p.stop)
    def set_player(self,cid):
        d=dict(self.basic);d['class_id']=cid;d['base_stats']=prog.defaults(cid)
        d['hp']=200;d['max_hp']=200;d['mp']=500;d['max_mp']=500
        self.path.write_text(json.dumps(d,ensure_ascii=False),encoding='utf8')
    def grant(self,cid):
        self.set_player(cid)
        p=prog.CharacterProgression()
        self.assertTrue(p.complete_beginner_quest())
        self.assertTrue(p.complete_breakthrough_quest())
        return p

    def test_skill_count_and_unique_namespaces_and_unique_namespaces(self):
        all_=skill_tree.all_skills()
        self.assertEqual(len(all_),23)
        for cid,expected in [('melee_mage',8),('ranged_mage',9),('balanced_mage',12)]:
            self.assertEqual(len(skill_tree.available_skills(cid)),expected)
        self.assertNotEqual(all_['melee_mana_fortify']['id'],all_['ranged_arcane_power']['id'])

    def test_explosive_bolt_and_star_seed(self):
        p = self.grant('ranged_mage')
        p.data['skill_levels'].pop('ranged_explosive_bolt')
        p.save()
        with patch.object(prog, 'equipment_bonus', side_effect=lambda: {'star_seed': 1}):
            combat = CombatSkills(p)
            self.assertEqual(combat.level('ranged_explosive_bolt'), 1)
            combat.rng = FakeRNG(1)
            target = {'hp': 1000, 'position': (100, 0)}
            other = {'hp': 1000, 'position': (180, 0)}
            expected = 1000
            for skill, multiplier in (('magic_bolt', .9), ('ranged_explosive_bolt', 1.70)):
                self.assertTrue(combat.cast(skill, (100, 0), (0, 0), [], [target, other]))
                for _ in range(3):
                    combat.update(.1)
                magic = combat.stats()['magic_attack']
                expected -= magic * multiplier
                self.assertAlmostEqual(target['hp'], expected)
            self.assertEqual(other['hp'], 1000)
            self.assertFalse(combat.weapon_marks)
            for _ in range(30):
                combat.update(.1)
            self.assertAlmostEqual(target['hp'], expected - magic * .18 * 3)
            self.assertFalse(combat.burns)
            before = target['hp']
            magic = combat.stats()['magic_attack']
            for _ in range(2):
                combat._deal(target, 'magic_bolt')
            self.assertAlmostEqual(target['hp'],
                                   before - magic * (.9 * 2 + .35))

    def test_magic_bolt_follows_four_straight_paths_and_hits_monster_body(self):
        from systems.enemy_system import EnemySystem
        progress = self.grant('ranged_mage')
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            combat = CombatSkills(progress)
            world = EnemySystem()
            enemy = world.spawn('training_doll', (400 + dx*140, 400 + dy*140), 2)
            self.assertLess(enemy.hurtbox.top, enemy.rect.top)
            self.assertTrue(combat.cast('magic_bolt', (400+dx*250, 400+dy*250),
                                        (400, 400), [], [enemy]))
            for _ in range(2):
                combat.update(.05)
                projectile = combat.effects[0]
                x, y = projectile['position']
                self.assertAlmostEqual((x-400)*dy - (y-380)*dx, 0)
            for _ in range(5):
                combat.update(.05)
            self.assertLess(enemy.hp, enemy.max_hp)

    def test_idle_monster_patrols_without_leaving_its_area(self):
        from systems.enemy_system import EnemySystem
        world = EnemySystem()
        enemy = world.spawn('training_doll', (440, 380), 2)
        for _ in range(35):
            world.update(.06, (1100, 600))
        self.assertGreater(enemy.walk_distance, 20)
        self.assertLessEqual(math.dist(enemy.position, enemy.return_point), 66)

    def test_quest_locked_and_one_time_unlock(self):
        p=prog.CharacterProgression()
        self.assertEqual(p.upgrade_skill('magic_bolt'),'quest_locked')
        self.assertFalse(p.complete_breakthrough_quest())
        self.assertTrue(p.complete_beginner_quest());self.assertFalse(p.complete_beginner_quest())
        self.assertEqual(p.snapshot()['player']['skill_levels']['magic_bolt'],1)
        self.assertTrue(p.complete_breakthrough_quest());self.assertFalse(p.complete_breakthrough_quest())
        self.assertEqual(p.snapshot()['player']['skill_levels']['balanced_burst'],1)

    def test_skill_points_reach_full_upgrade_budget_at_cap30(self):
        p=prog.CharacterProgression()
        self.assertEqual(p.gain_exp(100),1)
        self.assertEqual(p.snapshot()['player']['skill_points'],3)
        self.assertEqual(p.snapshot()['player']['unspent_points'],5)
        self.assertGreater(p.gain_exp(1000000),0)
        self.assertEqual(p.snapshot()['player']['level'],30)
        self.assertEqual(p.snapshot()['player']['skill_points'],102)
        self.assertEqual(p.snapshot()['player']['unspent_points'],145)
        self.assertEqual(p.gain_exp(99999),0)

    def test_upgrades_and_balanced_shared_line(self):
        p=self.grant('balanced_mage')
        p.data['skill_points']=100;p.save()
        self.assertEqual(p.upgrade_skill('balanced_arrow'),'upgraded')
        d=p.snapshot()['player']
        self.assertEqual(d['skill_levels']['balanced_slash'],2)
        self.assertEqual(d['skill_levels']['balanced_arrow'],2)
        self.assertEqual(d['skill_points'],97)
        self.assertEqual(p.upgrade_skill('balanced_slash'),'upgraded')
        self.assertEqual(p.snapshot()['player']['skill_points'],92)
        self.assertEqual(p.upgrade_skill('magic_bolt'),'upgraded')
        self.assertEqual(p.snapshot()['player']['skill_points'],91)

    def test_freely_allocate_all_points_to_one_stat(self):
        p=prog.CharacterProgression();p.gain_exp(100)
        self.assertTrue(p.allocate('str',5));self.assertEqual(p.snapshot()['player']['base_stats']['str'],15)

    def test_luck_crit_loot_hidden_and_agi_speed(self):
        p=prog.CharacterProgression()
        d=p.snapshot()['player'];stats=prog.calculate(d)
        self.assertEqual(stats['crit_rate'],8)
        self.assertAlmostEqual(stats['loot_bonus'],.2)
        self.assertAlmostEqual(stats['hidden_quest_bonus'],.2)
        d['base_stats']['agi']=30
        st=prog.calculate(d)
        self.assertAlmostEqual(st['movement_bonus'],.3)
        self.assertEqual(st['physical_attack'],stats['physical_attack'])

    def test_hidden_attempt_failed_forever_and_luck_applies_once(self):
        p=prog.CharacterProgression()
        self.assertEqual(p.hidden_quest_attempt('a',.1,False),'conditions_not_met')
        self.assertEqual(p.hidden_quest_attempt('a',.1,True,FakeRNG(.15)),'missed_forever')
        self.assertEqual(p.hidden_quest_attempt('a',.1,True,FakeRNG(0)),'already_attempted')
        self.assertFalse(p.award_hidden_skill_book('a','hidden_001'))
        self.assertEqual(p.hidden_quest_attempt('b',.1,True,FakeRNG(.05)),'triggered')
        self.assertTrue(p.award_hidden_skill_book('b','hidden_001'))
        self.assertTrue(p.use_hidden_skill_book('hidden_001'))
        self.assertFalse(p.use_hidden_skill_book('hidden_001'))

    def test_ranged_mp_power_regen_and_shield(self):
        p=self.grant('ranged_mage')
        p.data['skill_points']=96;p.save()
        for sid in ('mental_strength','mana_recovery'):
            p.upgrade_skill(sid);p.upgrade_skill(sid)
        base=prog.calculate(p.snapshot()['player'])
        self.assertEqual(base['max_mp'],80+10+12)
        self.assertEqual(base['mana_regen_per_5s'],3+4)
        self.assertAlmostEqual(base['magic_attack'],39.5+base['max_mp']*.04-0.0)  # no AGI to magic
        c=CombatSkills(p)
        self.assertTrue(c.cast('ranged_mana_shield',position=(0,0)))
        # V9.8.65: The shield applies at authored sprite frame #5 (t=.26),
        # rather than before its protective shell has visibly formed.
        self.assertEqual(c.shield,0)
        for _ in range(26):c.update(.01)
        self.assertGreater(c.shield,0)
        self.assertFalse(c.cast('ranged_mana_shield',position=(0,0)))

    def test_defense_conversion_both_channels(self):
        p=self.grant('melee_mage');c=CombatSkills(p)
        before=c.stats()
        self.assertTrue(c.cast('melee_defense_conversion',position=(20,20)))
        for _ in range(8):c.update(.1)  # V9.8.64: effect at frame 7, t=.77s
        after=c.stats()
        self.assertLess(after['physical_defense'],before['physical_defense'])
        self.assertLess(after['magic_defense'],before['magic_defense'])
        self.assertGreater(after['physical_attack'],before['physical_attack'])
        self.assertGreater(after['magic_attack'],before['magic_attack'])
        self.assertAlmostEqual(after['physical_attack']-before['physical_attack'],
                               (before['physical_defense']-after['physical_defense'])*1.2)

    def test_slash_no_cooldown_but_animation_lock(self):
        p=self.grant('melee_mage');c=CombatSkills(p)
        targets=[{'x':30,'y':0,'hp':100,'physical_defense':0,'magic_defense':0}]
        self.assertTrue(c.cast('melee_empowered_slash',position=(0,0),aim=(90,0),targets=targets))
        self.assertFalse(c.cast('melee_empowered_slash',position=(0,0),aim=(90,0),targets=targets))
        c.update(.1);c.update(.1);c.update(.1);c.update(.1);c.update(.1);c.update(.1);c.update(.1)
        self.assertEqual(c.cooldowns['melee_empowered_slash'],0)
        self.assertLess(targets[0]['hp'],100)
        self.assertTrue(c.cast('melee_empowered_slash',position=(0,0),aim=(90,0),targets=targets))

    def test_last_stand_manual_under_twenty_with_long_cd(self):
        p=self.grant('melee_mage');c=CombatSkills(p)
        self.assertFalse(c.cast('melee_last_stand'))
        p.reload();p.data['hp']=int(p.data['max_hp']*.15);p.save();c.refresh()
        self.assertTrue(c.cast('melee_last_stand'))
        self.assertEqual(c.shield,0)  # V9.8.64 buff only at shield-opening frame
        for _ in range(10):c.update(.1)
        self.assertGreater(c.shield,0)
        self.assertAlmostEqual(c.cooldowns['melee_last_stand'], 39)

    def test_balanced_combo_switch_time_decay_burst_double_reset(self):
        p=self.grant('balanced_mage');c=CombatSkills(p)
        targets=[{'x':75,'y':0,'hp':10000,'physical_defense':0,'magic_defense':0}]
        # simulate 8 valid hits in alternate forms, including conversion and time pressure
        c.direction=(1,0);c.form='melee'
        for i in range(8):
            c._on_attack_hit('balanced_slash')
            c.update(.08)
        self.assertEqual(c.combo,8)
        self.assertGreater(c.spirit,0)
        self.assertTrue(c.cast('balanced_form',position=(0,0)))
        self.assertEqual(c.form,'ranged')
        self.assertEqual(c.combo,8)
        # cast after the 1sec transform cooldown; no action lock
        self.assertTrue(c.cast('balanced_burst',position=(0,0),aim=(500,0),targets=targets))
        self.assertEqual(c.combo,0)
        self.assertEqual(c.spirit,0)
        # missing later hit means that combo expires but spirit decays gradually
        c._on_attack_hit('balanced_arrow')
        c.update(.1)
        for i in range(27):c.update(.1)
        self.assertEqual(c.combo,0)
        self.assertGreater(c.spirit,0)
        value=c.spirit;c.update(.1)
        self.assertLess(c.spirit,value)

    def test_burst_true_damage_uses_spirit_at_cast(self):
        combat = CombatSkills(self.grant('balanced_mage'))
        combat.rng = FakeRNG(0)
        targets = [{'x': 180, 'y': 0, 'hp': 1000, 'magic_defense': defense}
                   for defense in (0, 900)]
        combat.combo = 8
        combat.spirit = 50
        magic = combat.stats()['magic_attack']
        self.assertTrue(combat.cast('balanced_burst', position=(0, 0),
                                    aim=(500, 0), targets=targets))
        self.assertEqual(combat.spirit, 0)
        for _ in range(10):
            combat.update(.1)
        for target in targets:
            self.assertAlmostEqual(target['hp'], 1000 - magic * 3.2)
        self.assertAlmostEqual(combat._deal(targets[0], 'balanced_burst', 25),
                               magic * 2.4)

    def test_burst_true_damage_respects_gatekeeper_phase_gate(self):
        from systems.gatekeeper_encounter import GatekeeperEncounter

        combat = CombatSkills(self.grant('balanced_mage'))
        encounter = GatekeeperEncounter((500, 400), (0, 0, 1000, 800), [])
        boss = encounter.boss
        damage = combat.stats()['magic_attack'] * 3.2
        self.assertAlmostEqual(combat._deal(encounter, 'balanced_burst', 50), damage)
        boss.hp = boss.phase_two_hp + 5
        self.assertAlmostEqual(combat._deal(encounter, 'balanced_burst', 50), 5)
        self.assertEqual(boss.phase, 2)
        self.assertEqual(combat._deal(encounter, 'balanced_burst', 50), 0)

    def test_projectile_hits_and_defense_mitigation(self):
        self.assertAlmostEqual(mitigation(100,100),50)
        p=self.grant('ranged_mage');c=CombatSkills(p)
        target={'x':60,'y':0,'hp':1000,'magic_defense':100,'radius':15}
        c.cast('magic_bolt',position=(0,0),aim=(150,0),targets=[target])
        for i in range(3):c.update(.1)
        self.assertLess(target['hp'],1000)
        c2=CombatSkills(p)
        target2={'x':60,'y':0,'hp':1000,'magic_defense':100,'radius':15}
        c2.cast('magic_bolt',position=(0,0),aim=(150,0),targets=[target2],obstacles=[(40,-50,10,100)])
        for i in range(3):c2.update(.1)
        self.assertEqual(target2['hp'],1000)
        self.assertLess(world_collision_end((0,0),(100,0),[(40,-20,10,40)])[0],40)

    def test_merchant_uses_independent_counter_and_customer_anchor(self):
        shop = json.loads((ROOT / 'data/maps/item_shop.json').read_text(encoding='utf8'))
        merchant = next(npc for npc in shop['npcs'] if npc['id'] == 'erin')
        self.assertEqual(merchant['interaction_anchor'], [824, 456])
        self.assertTrue(any('counter' in item['id'] and item['collision_rects']
                            for item in shop['furniture']))

if __name__=='__main__':unittest.main()
