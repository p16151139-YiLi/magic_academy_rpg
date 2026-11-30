"""V9.8.93 real event-to-transparent-asset contracts (headless, NOT visual SDL QA)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
from systems import character_progression as progression
from systems.combat_skills import CombatSkills
from systems.skill_tree import all_skills

ROOT=Path(__file__).resolve().parents[1]
FX=ROOT/'assets/effects/skills/v9893'

ACTIVE_FILES={
    'magic_bolt':['assets/effects/skills/v9890/magic_bolt_cast_4dir_12.png',
                  'assets/effects/skills/v9890/magic_bolt_projectile_12.png'],
    'melee_mana_fortify':['assets/effects/skills/v9890/melee_mana_fortify_4dir_12.png'],
    'melee_defense_conversion':['assets/effects/skills/v9890/melee_defense_conversion_4dir_12.png'],
    'melee_empowered_slash':['assets/effects/skills/v9890/melee_empowered_slash_4dir_12.png'],
    'melee_last_stand':['assets/effects/skills/v9890/melee_last_stand_4dir_12.png'],
    'ranged_meteor':['assets/effects/skills/ranged_mage/meteor_rain.png',
                     'assets/effects/skills/v9890/ranged_meteor_impact_12.png'],
    'ranged_mana_shield':['assets/effects/skills/ranged_mage/mana_shield.png'],
    'balanced_form':['assets/effects/skills/v9890/balanced_form_to_melee_vfx_4dir_12.png',
                     'assets/effects/skills/v9890/balanced_form_to_ranged_vfx_4dir_12.png'],
    'balanced_arrow':['assets/characters/sprites/balanced_mage/combat_action_ranged.png',
                      'assets/effects/skills/balanced_mage/arrow_projectile_8.png'],
    'balanced_burst':['assets/characters/sprites/balanced_mage/burst_cast_actor_4dir_12.png',
                      'assets/effects/skills/balanced_mage/burst_beam_4dir_12.png',
                      'assets/effects/skills/balanced_mage/burst_plasma_new_6.png'],
    'balanced_slash':['assets/characters/sprites/balanced_mage/combat_action_melee.png'],
}

class SkillsAndSpiritAnimationTests(unittest.TestCase):
    def player(self):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup)
        loc=Path(temp.name)/'player.json'
        data={'class_id':'balanced_mage','class_name':'均衡型法師','level':1,
              'exp':0,'exp_to_next_level':100,'gold':0,'hp':150,'max_hp':150,
              'mp':500,'max_mp':500,'base_stats':progression.defaults('balanced_mage'),
              'unspent_points':0,'allocated_points':0,'skill_schema_version':2,
              'skill_points':0,'skill_levels':{},'unlocked_skills':[],
              'hidden_talents':{}}
        loc.write_text(json.dumps(data,ensure_ascii=False),'utf8')
        pp=patch.object(progression,'PLAYER',loc);pp.start();self.addCleanup(pp.stop)
        progress=progression.CharacterProgression()
        self.assertTrue(progress.complete_beginner_quest())
        self.assertTrue(progress.complete_breakthrough_quest())
        return progress

    def test_all_eleven_active_skills_have_direct_game_animation_assets(self):
        actives={s['id'] for s in all_skills().values() if s['kind']!='passive'}
        self.assertEqual(actives,set(ACTIVE_FILES))
        for sid,paths in ACTIVE_FILES.items():
            for fn in paths:
                with self.subTest(skill=sid,asset=fn):
                    f=ROOT/fn
                    self.assertTrue(f.exists(),f)
                    with Image.open(f) as im:
                        self.assertEqual(im.mode,'RGBA')
                        self.assertGreater(im.size[0],30)
                        self.assertIsNotNone(im.getchannel('A').getbbox())

    def test_six_new_effects_are_rgba_independent_4x12_and_have_no_cell_bleed(self):
        data=json.loads((FX/'manifest.json').read_text('utf8'))
        self.assertEqual(len(data['skills']),6)
        for path in data['skills']:
            with Image.open(ROOT/path) as im:
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(im.size,(1536,512))
                for row in range(4):
                    samples=[]
                    for col in range(12):
                        tile=im.crop((128*col,128*row,128*(col+1),128*(row+1)))
                        box=tile.getchannel('A').getbbox()
                        self.assertIsNotNone(box,(path,row,col))
                        self.assertGreaterEqual(box[0],2)
                        self.assertGreaterEqual(box[1],2)
                        self.assertLessEqual(box[2],126)
                        self.assertLessEqual(box[3],126)
                        samples.append(tile.tobytes())
                    self.assertGreaterEqual(len(set(samples)),10)

    def test_spirit_hud_is_a_real_playable_dynamic_visual(self):
        ui=ROOT/'assets/ui/v9893'
        for fn,sz in (('spirit_track.png',(320,18)),
                      ('spirit_fill_12.png',(320*12,18)),
                      ('spirit_tip_12.png',(32*12,32))):
            with Image.open(ui/fn) as im:
                self.assertEqual(im.mode,'RGBA')
                self.assertEqual(im.size,sz)
        drawing=(ROOT/'systems/combat_skill_renderer.py').read_text('utf8')
        self.assertIn('self.spirit_hud.draw(screen,combat',drawing)
        self.assertIn('remaining_art.draw_actions(screen',drawing)
        self.assertNotIn('balanced_spirit_glow.png',drawing)
        art=(ROOT/'systems/balanced_skill_art.py').read_text('utf8')
        self.assertIn('CAST_FILES = {}',art)
        for retired in ('spirit_glow.png','lifesteal_cast.png','haste_glow.png','drive_glow.png'):
            self.assertFalse((ROOT/'assets/effects/skills/balanced_mage'/retired).exists())

    def test_spirit_gain_and_burst_exhaustion_trigger_real_visual_actions(self):
        combat=CombatSkills(self.player())
        for n in range(8):combat._on_attack_hit('balanced_arrow')
        self.assertEqual(combat.combo,8)
        self.assertGreater(combat.spirit,0)
        self.assertEqual(len([a for a in combat.visual_actions if a['sid']=='balanced_spirit_gain']),8)
        self.assertGreater(combat.spirit_gain_pulse,0)
        spirit_before=combat.spirit
        self.assertTrue(combat.cast('balanced_burst',position=(200,200),aim=(300,200)))
        self.assertEqual(combat.combo,0)
        self.assertEqual(combat.spirit,0)
        self.assertGreater(combat.spirit_spent_pulse,0)
        self.assertGreaterEqual(combat.spirit_display,spirit_before)
        self.assertEqual(len([a for a in combat.visual_actions if a['sid']=='balanced_spirit_spend']),1)
        combat.update(.05)
        self.assertLess(combat.spirit_display,spirit_before)

    def test_spirit_decay_only_when_outside_combo_and_is_visual_not_gameplay(self):
        combat=CombatSkills(self.player())
        combat._on_attack_hit('balanced_slash')
        old=combat.spirit
        combat.combo_remaining=0
        combat.update(.1)
        self.assertLess(combat.spirit,old)
        self.assertTrue(any(a['sid']=='balanced_spirit_decay' for a in combat.visual_actions))
        self.assertEqual(combat.cooldowns,{})
        self.assertFalse(combat.cast('balanced_spirit'))

    def test_haste_and_drive_trigger_without_new_active_skill_buttons(self):
        combat=CombatSkills(self.player())
        combat.form='melee'
        self.assertTrue(combat.cast('balanced_slash',position=(200,200),aim=(200,100)))
        self.assertTrue(any(a['sid']=='balanced_haste' for a in combat.visual_actions))
        combat.action_lock=0
        combat.in_combat=3
        combat._last_balanced_position=(200,200)
        combat.update(.1,position=(215,200))
        self.assertTrue(any(a['sid']=='balanced_drive' for a in combat.visual_actions))

if __name__=='__main__':unittest.main()

# Append additional strict event testing without modifying historical releases.
def test_lifesteal_visual_only_when_hit_actually_restores_hp():
    import json, tempfile
    from unittest.mock import patch
    from systems import character_progression as progression
    from systems.combat_skills import CombatSkills
    with tempfile.TemporaryDirectory() as temp:
        loc=Path(temp)/'player.json'
        state={'class_id':'balanced_mage','class_name':'均衡型法師','level':1,'exp':0,
               'exp_to_next_level':100,'gold':0,'hp':180,'max_hp':180,
               'mp':400,'max_mp':400,
               'base_stats':progression.defaults('balanced_mage'),
               'unspent_points':0,'allocated_points':0,
               'skill_schema_version':2,'skill_points':0,'skill_levels':{},
               'unlocked_skills':[],'hidden_talents':{}}
        loc.write_text(json.dumps(state,ensure_ascii=False),'utf-8')
        with patch.object(progression,'PLAYER',loc):
            p=progression.CharacterProgression()
            assert p.complete_beginner_quest()
            assert p.complete_breakthrough_quest()
            g=CombatSkills(p)
            t={'x':20,'y':0,'hp':900,'physical_defense':0}
            assert g._deal(t,'balanced_slash')>0
            assert not any(a['sid']=='balanced_lifesteal' for a in g.visual_actions)
            d=p.reload();d['hp']=d['max_hp']-35;p.save();g.refresh()
            assert g._deal(t,'balanced_slash')>0
            assert any(a['sid']=='balanced_lifesteal' for a in g.visual_actions)
