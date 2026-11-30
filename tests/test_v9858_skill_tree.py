"""V9.8.58 skill-tree phase tests; no SDL dependency needed for rules."""
import ast
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from systems import character_progression as prog
from systems import player_class_manager as jobs
from systems.skill_tree import available_skills, definitions, normalize, unlock_status, stat_bonuses

ROOT=Path(__file__).resolve().parents[1]

class TestSkillTreeV9858(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.player=Path(self.temp.name)/'data'/'player'/'player_data.json'
        self.player.parent.mkdir(parents=True)
        original=json.loads((ROOT/'data/player/player_data.json').read_text(encoding='utf8'))
        original['class_id']='balanced_mage'
        original['level']=1
        original.pop('unlocked_skills',None)
        original.pop('skill_points',None)
        original['exp']=0
        original['exp_to_next_level']=100
        self.player.write_text(json.dumps(original,ensure_ascii=False),encoding='utf8')
        p=patch.object(prog,'PLAYER',self.player)
        p.start()
        self.addCleanup(p.stop)
        # Save adapter always chooses desktop JSON on this test runtime.

    def test_all_classes_have_six_distinct_nodes_and_valid_prerequisites(self):
        self.assertEqual(len(definitions()['skills']),12)
        for cls in ('balanced_mage','melee_mage','ranged_mage'):
            nodes=available_skills(cls)
            self.assertEqual(len(nodes),6)
            ids={s['id'] for s in nodes}
            for node in nodes:
                self.assertTrue(set(node['requires']).issubset(ids))
            self.assertEqual(len(ids),6)

    def test_initial_skill_point_and_skill_attribute_bonus(self):
        p=prog.CharacterProgression()
        initial=p.snapshot()['stats']['max_mp']
        self.assertEqual(p.snapshot()['player']['skill_points'],1)
        self.assertEqual(p.learn_skill('mana_stream'),'learned_new')
        snap=p.snapshot()
        self.assertEqual(snap['stats']['max_mp'],initial+10)
        self.assertEqual(snap['player']['skill_points'],0)
        self.assertEqual(p.learn_skill('mana_stream'),'learned')
        self.assertEqual(p.learn_skill('melee_enchant'),'wrong_class')
        # A second instance must see persistent save data.
        fresh=prog.CharacterProgression()
        self.assertEqual(fresh.snapshot()['player']['unlocked_skills'],['mana_stream'])
        self.assertEqual(fresh.snapshot()['stats']['max_mp'],initial+10)

    def test_prerequisites_and_points_not_exploitable(self):
        p=prog.CharacterProgression()
        self.assertEqual(p.learn_skill('balanced_resonance'),'prerequisite')
        self.assertEqual(p.learn_skill('arcane_precision'),'prerequisite')
        self.assertEqual(p.learn_skill('mana_stream'),'learned_new')
        self.assertEqual(p.learn_skill('balanced_flow'),'no_points')
        self.assertEqual(p.snapshot()['player']['unlocked_skills'],['mana_stream'])
        self.assertEqual(p.learn_skill('unknown_skill'),'wrong_class')

    def test_level_up_unlock_persists_and_stat_bonus_applies(self):
        p=prog.CharacterProgression()
        old_magic=p.snapshot()['stats']['magic_attack']
        p.learn_skill('mana_stream')
        self.assertEqual(p.gain_exp(100),1)
        self.assertEqual(p.snapshot()['player']['skill_points'],1)
        self.assertEqual(p.learn_skill('arcane_precision'),'learned_new')
        self.assertEqual(p.snapshot()['stats']['magic_attack'],old_magic+5)
        self.assertEqual(p.snapshot()['player']['skill_points'],0)
        self.assertEqual(p.gain_exp(200),1)
        self.assertEqual(p.snapshot()['player']['skill_points'],1)
        self.assertEqual(p.learn_skill('balanced_flow'),'learned_new')
        self.assertEqual(p.snapshot()['stats']['magic_attack'],old_magic+9)
        self.assertEqual(p.snapshot()['stats']['physical_attack'],prog.calculate({'class_id':'balanced_mage','base_stats':p.snapshot()['player']['base_stats'],'level':3,'hidden_talents':{},'skill_points':0,'unlocked_skills':[]})['physical_attack']+4)

    def test_class_switch_refunds_only_skill_tree_not_base_stats(self):
        p=prog.CharacterProgression()
        p.learn_skill('mana_stream')
        with patch.object(jobs,'PLAYER',self.player):
            new=jobs.PlayerClassManager().apply_class('ranged_mage')
        self.assertEqual(new['class_id'],'ranged_mage')
        self.assertEqual(new['unlocked_skills'],[])
        self.assertEqual(new['skill_points'],new['level'])
        p.reload()
        self.assertNotIn('mana_stream',p.snapshot()['player']['unlocked_skills'])
        self.assertEqual(len(available_skills('ranged_mage')),6)

    def test_legacy_save_migration_and_dedup(self):
        d=normalize({'class_id':'balanced_mage','level':4})
        self.assertEqual(d['skill_points'],4)
        self.assertEqual(d['unlocked_skills'],[])
        d=normalize({'class_id':'balanced_mage','level':4,'unlocked_skills':['mana_stream','mana_stream','melee_enchant','unknown_skill']})
        self.assertEqual(d['unlocked_skills'],['mana_stream'])
        self.assertEqual(d['skill_points'],3)
        self.assertEqual(stat_bonuses(d)['max_mp'],10)
        self.assertEqual(unlock_status(d,'mana_stream'),'learned')

    def test_ui_event_routes_and_fonts(self):
        paths=['ui/player_menu.py','ui/skill_tree_panel.py','systems/skill_tree.py','systems/character_progression.py']
        for name in paths:
            ast.parse((ROOT/name).read_text(encoding='utf8'))
        source=(ROOT/'ui/player_menu.py').read_text(encoding='utf8')
        self.assertIn('self.skill_tree_panel.handle_click(logical_x,logical_y)',source)
        self.assertIn('self.skill_tree_panel.handle_key(key)',source)
        self.assertIn('self.skill_tree_panel.draw(self._skill_canvas)',source)
        self.assertIn('self.inventory_panel.draw(self.screen, self.inventory_rect())',source)
        self.assertIn('self.stat_allocation_panel.draw(self._info_canvas',source)
        self.assertIn('self.open(i)',source)
        self.assertIn('self.return_home()',source)
        self.assertIn('世界地圖尚未開放',source)

    def test_other_maps_not_reconfigured(self):
        maps=sorted(p.stem for p in (ROOT/'data/maps').glob('*.json'))
        self.assertEqual(maps, ['academy_classroom','academy_entrance','academy_hall','academy_library','item_shop','weapon_shop'])
        item=json.loads((ROOT/'data/maps/item_shop.json').read_text(encoding='utf8'))
        npc=next(n for n in item['npcs'] if n['id']=='erin')
        self.assertEqual(npc['sprite'],'npc_item_shop_witch_counter_v9838')
        self.assertEqual(npc['counter_clip_world_y'],321)
        self.assertNotIn('sophie',[n['id'] for n in json.loads((ROOT/'data/maps/academy_hall.json').read_text(encoding='utf8'))['npcs']])

if __name__=='__main__':
    unittest.main()
