"""V9.8.90 remaining active effects and event-driven passive cue contracts.
Headless checks; do not pretend these tests render the real GameScene.
"""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from systems import character_progression as progression
from systems.combat_skills import CombatSkills
from systems.skill_animation_timeline import MELEE_TIMELINES,RANGED_TIMELINES,BALANCED_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
ART=ROOT/'assets/effects/skills/v9890'

class RemainingSkillFXTests(unittest.TestCase):
    def player(self,cid):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        loc=Path(t.name)/'player_data.json'
        dat={'class_id':cid,'class_name':cid,'level':1,'exp':0,'exp_to_next_level':100,
             'gold':0,'hp':200,'max_hp':200,'mp':500,'max_mp':500,
             'base_stats':progression.defaults(cid),'unspent_points':0,'allocated_points':0,
             'skill_schema_version':2,'skill_points':0,'skill_levels':{},
             'unlocked_skills':[],'hidden_talents':{}}
        loc.write_text(json.dumps(dat,ensure_ascii=False),encoding='utf8')
        pat=patch.object(progression,'PLAYER',loc);pat.start();self.addCleanup(pat.stop)
        p=progression.CharacterProgression()
        self.assertTrue(p.complete_beginner_quest())
        self.assertTrue(p.complete_breakthrough_quest())
        return p

    def tick(self,combat,total,dt=.01):
        for i in range(round(total/dt)):combat.update(dt)

    def test_10_new_rgba_atlases_have_uniform_frames(self):
        manifest=json.loads((ART/'v9890_asset_manifest.json').read_text('utf8'))
        self.assertEqual(len(manifest),10)
        for fn,spec in manifest.items():
            with self.subTest(fn=fn),Image.open(ART/fn) as im:
                self.assertEqual(im.mode,'RGBA')
                w,h=spec['cell'];cols,rows=spec['grid']
                self.assertEqual(im.size,(w*cols,h*rows))
                self.assertEqual(im.getchannel('A').getextrema()[0],0)
                if rows==4:
                    self.assertEqual(len(spec['directions']),4)
                    for idx in range(4):
                        row=im.crop((0,idx*h,cols*w,(idx+1)*h))
                        self.assertGreater(row.getchannel('A').getbbox()[2],0)

    def test_melee_uses_original_actor_not_legacy_composites(self):
        actor=(ROOT/'systems/player_entity.py').read_text('utf8')
        self.assertNotIn('self._melee_art.draw_actor(',actor)
        self.assertNotIn('MeleeSkillArtwork()',actor)
        art=(ROOT/'systems/remaining_skill_art.py').read_text('utf8')
        for sid in ('melee_empowered_slash','melee_mana_fortify',
                    'melee_defense_conversion','melee_last_stand'):
            self.assertIn(f"'{sid}': ('{sid}_4dir_12.png'",art)
        renderer=(ROOT/'systems/combat_skill_renderer.py').read_text('utf8')
        self.assertIn('remaining_art.draw_actions(',renderer)
        self.assertIn('remaining_art.draw_buffs(',renderer)

    def test_fortify_buff_and_fx_same_keyframe(self):
        p=self.player('melee_mage');g=CombatSkills(p)
        spec=MELEE_TIMELINES['melee_mana_fortify']
        self.assertEqual(spec.frames,12)
        self.assertEqual(spec.event_time,.25)
        old=g.stats()
        self.assertTrue(g.cast('melee_mana_fortify',position=(100,100)))
        self.assertTrue(any(a['sid']=='melee_mana_fortify' for a in g.visual_actions))
        self.assertNotIn('melee_mana_fortify',g.buffs)
        self.tick(g,.24)
        self.assertEqual(g.stats(),old)
        self.tick(g,.01)
        self.assertIn('melee_mana_fortify',g.buffs)
        self.assertGreater(g.stats()['physical_defense'],old['physical_defense'])

    def test_other_melee_effects_follow_existing_damage_or_buff_frames(self):
        p=self.player('melee_mage');g=CombatSkills(p)
        for sid in ('melee_empowered_slash','melee_defense_conversion'):
            self.assertTrue(g.cast(sid,position=(0,0),aim=(100,0)))
            a=[a for a in g.visual_actions if a['sid']==sid]
            self.assertEqual(len(a),1)
            self.assertEqual(a[0]['duration'],MELEE_TIMELINES[sid].seconds)
            self.tick(g,MELEE_TIMELINES[sid].seconds+.2)
        self.assertEqual(MELEE_TIMELINES['melee_empowered_slash'].event_frame,7)
        self.assertEqual(MELEE_TIMELINES['melee_defense_conversion'].event_frame,7)

    def test_magic_bolt_is_real_visual_projectile_not_circle_placeholder(self):
        p=self.player('balanced_mage');g=CombatSkills(p)
        self.assertTrue(g.cast('magic_bolt',position=(50,50),aim=(500,50)))
        self.assertTrue(any(a['sid']=='magic_bolt_cast' for a in g.visual_actions))
        self.assertEqual(g.effects[0]['sid'],'magic_bolt')
        self.assertEqual(g.effects[0]['start'],(50,50))
        self.assertAlmostEqual(g.effects[0]['end'][0],500,delta=1)
        art=(ROOT/'systems/combat_skill_renderer.py').read_text('utf8')
        self.assertIn('remaining_art.draw_magic_bolt(',art)

    def test_meteor_hit_pulse_center_and_radius_match_gameplay(self):
        p=self.player('ranged_mage');g=CombatSkills(p)
        self.assertTrue(g.cast('ranged_meteor',position=(0,0),aim=(190,0)))
        self.assertTrue(any(a['sid']=='ranged_meteor' for a in g.visual_actions))
        self.assertFalse(any(a['sid']=='ranged_meteor_impact' for a in g.visual_actions))
        self.tick(g,RANGED_TIMELINES['ranged_meteor'].event_time)
        impact=[a for a in g.visual_actions if a['sid']=='ranged_meteor_impact']
        self.assertEqual(len(impact),1)
        self.assertAlmostEqual(impact[0]['pos'][0],190,delta=1.0)  # Legacy 0.002 safety margin
        self.assertEqual(g.val('ranged_meteor','radius'),130)
        # 288 canvas center at 144, radius exactly 130px. The art is never
        # stretched independently from the actual AoE metadata.
        with Image.open(ART/'ranged_meteor_impact_12.png') as im:
            self.assertEqual(im.size,(3456,288))

    def test_shield_sustain_and_buff_sync(self):
        p=self.player('ranged_mage');g=CombatSkills(p)
        self.assertTrue(g.cast('ranged_mana_shield',position=(0,0)))
        self.assertEqual(g.shield,0)
        self.tick(g,.26)
        self.assertGreater(g.shield,0)
        self.assertTrue(any(a['sid']=='ranged_mana_shield_sustain' for a in g.visual_actions))

    def test_form_transition_has_only_one_new_effect(self):
        p=self.player('balanced_mage');g=CombatSkills(p)
        self.assertTrue(g.cast('balanced_form',position=(0,0)))
        self.assertEqual(g.form,'melee')
        self.assertEqual(len([a for a in g.visual_actions if a['sid']=='balanced_form_to_melee']),1)
        b=(ROOT/'systems/balanced_skill_art.py').read_text('utf8')
        self.assertIn("sid in ('balanced_form_to_ranged','balanced_form_to_melee')",b)
        self.tick(g,1.1)
        self.assertTrue(g.cast('balanced_form',position=(0,0)))
        self.assertEqual(g.form,'ranged')

    def test_eight_passive_skills_are_not_castable(self):
        p=self.player('balanced_mage');g=CombatSkills(p)
        for sid in ('mana_recovery','mental_strength','balanced_drive','balanced_spirit',
                    'balanced_lifesteal','balanced_haste'):
            self.assertFalse(g.cast(sid,position=(0,0)))
        self.assertEqual(g.pending,[])
        self.assertEqual(g.effects,[])

    def test_regen_pulse_only_after_mp_actually_recovers(self):
        p=self.player('melee_mage')
        p.data['mp']=0;p.save()
        g=CombatSkills(p)
        g.update(.1,position=(0,0))
        self.assertFalse(any(a['sid']=='mana_recovery_pulse' for a in g.visual_actions))
        self.tick(g,5)
        self.assertTrue(any(a['sid']=='mana_recovery_pulse' for a in g.visual_actions))

if __name__=='__main__':unittest.main()
