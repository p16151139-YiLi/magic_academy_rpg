"""Keyframe-bound events and original mechanics, no Pygame required."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from systems import character_progression as progress_mod
from systems.combat_skills import CombatSkills
from systems.skill_animation_timeline import MELEE_TIMELINES


class PrecisionCues(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        f=Path(t.name)/'player_data.json'
        data={
            'class_id':'melee_mage','class_name':'近戰法師',
            'level':1,'exp':0,'exp_to_next_level':100,'gold':0,
            'hp':200,'max_hp':200,'mp':300,'max_mp':300,
            'base_stats':progress_mod.defaults('melee_mage'),
            'unspent_points':0,'allocated_points':0,
            'skill_schema_version':2,'skill_points':0,
            'skill_levels':{},'unlocked_skills':[],'hidden_talents':{},
        }
        f.write_text(json.dumps(data,ensure_ascii=False),encoding='utf8')
        patcher=patch.object(progress_mod,'PLAYER',f)
        patcher.start();self.addCleanup(patcher.stop)
        self.progress=progress_mod.CharacterProgression()
        self.assertTrue(self.progress.complete_beginner_quest())
        self.assertTrue(self.progress.complete_breakthrough_quest())

    def tick(self,game,n,dt=.01,**kw):
        for _ in range(n):game.update(dt,**kw)

    def test_timeline_frame_and_time_are_single_truth(self):
        for sid,spec in MELEE_TIMELINES.items():
            self.assertEqual(spec.frames,12)
            self.assertEqual(spec.frame_at(spec.event_time-1e-6),spec.event_frame-1)
            self.assertEqual(spec.frame_at(spec.event_time),spec.event_frame)
            self.assertEqual(spec.trigger,'damage' if 'slash' in sid else 'buff')

    def test_slash_hits_on_frame_7_once_and_not_at_end(self):
        target={'x':65,'y':0,'hp':10000,'physical_defense':0,'magic_defense':0}
        g=CombatSkills(self.progress)
        self.assertTrue(g.cast('melee_empowered_slash',position=(0,0),aim=(100,0),targets=[target]))
        initial=target['hp']
        self.tick(g,40)  # t=.40 < frame 7 begins at .408333...
        self.assertEqual(target['hp'],initial)
        self.assertEqual(len(g.pending),1)
        self.tick(g,1)
        self.assertLess(target['hp'],initial)
        self.assertEqual(len(g.pending),0)
        after=target['hp']
        self.tick(g,40)
        self.assertEqual(target['hp'],after,'no repeated hit during FX frames')
        self.assertEqual(g.cooldowns['melee_empowered_slash'],0)
        self.assertTrue(g.cast('melee_empowered_slash',position=(0,0),aim=(100,0),targets=[target]))

    def test_hit_uses_current_player_location_not_stale_cast_point(self):
        target={'x':160,'y':0,'hp':10000,'physical_defense':0,'magic_defense':0}
        g=CombatSkills(self.progress)
        self.assertTrue(g.cast('melee_empowered_slash',position=(0,0),aim=(100,0),targets=[target]))
        self.tick(g,40,position=(90,0))
        self.assertEqual(target['hp'],10000)
        self.tick(g,1,position=(90,0))
        self.assertLess(target['hp'],10000)

    def test_slash_event_respects_solid_wall_at_impact(self):
        target={'x':65,'y':0,'hp':10000,'physical_defense':0,'magic_defense':0}
        g=CombatSkills(self.progress)
        wall=[(35,-30,10,60)]
        self.assertTrue(g.cast('melee_empowered_slash',position=(0,0),
                               aim=(100,0),targets=[target],obstacles=wall))
        self.tick(g,50,obstacles=wall)
        self.assertEqual(target['hp'],10000,'slash must not hit through wall')

    def test_conversion_defense_to_corresponding_attack_at_frame_7(self):
        g=CombatSkills(self.progress)
        old=g.stats()
        self.assertTrue(g.cast('melee_defense_conversion',position=(0,0)))
        self.assertEqual(g.stats(),old)
        self.assertTrue(g.pending)
        self.tick(g,76)  # .76 < 7/12*1.32 = .77
        self.assertEqual(g.stats(),old)
        self.tick(g,1)
        new=g.stats()
        self.assertLess(new['physical_defense'],old['physical_defense'])
        self.assertLess(new['magic_defense'],old['magic_defense'])
        self.assertAlmostEqual(new['physical_attack']-old['physical_attack'],
                               (old['physical_defense']-new['physical_defense'])*1.2)
        self.assertAlmostEqual(new['magic_attack']-old['magic_attack'],
                               (old['magic_defense']-new['magic_defense'])*1.2)
        self.tick(g,54)
        self.assertEqual(g.stats(),new)

    def test_last_stand_no_premature_shield_then_one_trigger(self):
        self.progress.reload()
        self.progress.data['hp']=int(self.progress.data['max_hp']*.15)
        self.progress.save()
        g=CombatSkills(self.progress)
        self.assertTrue(g.cast('melee_last_stand',position=(0,0)))
        self.assertEqual(g.shield,0)
        self.assertNotIn('melee_last_stand',g.buffs)
        self.tick(g,97)
        self.assertEqual(g.shield,0)
        self.tick(g,1)
        self.assertGreater(g.shield,0)
        self.assertIn('melee_last_stand',g.buffs)
        sh=g.shield
        self.tick(g,95)
        self.assertAlmostEqual(g.shield,sh)
        self.assertEqual(g.cooldowns['melee_last_stand']>0,True)

    def test_denied_cast_does_not_deduct_or_create_event(self):
        g=CombatSkills(self.progress)
        self.assertFalse(g.cast('melee_last_stand'))
        self.assertEqual(g.pending,[])
        self.assertEqual(g.shield,0)


if __name__=='__main__':unittest.main()
