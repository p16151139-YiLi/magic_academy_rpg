"""V9.8.61 profession-specific UI contracts. SDL rendering remains separate."""
import importlib.util
import json
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch
from systems import character_progression as progression
from systems.skill_tree import skill_categories, available_skills

ROOT = Path(__file__).resolve().parents[1]


class SkillCategoryTests(unittest.TestCase):
    def test_each_profession_sees_common_and_only_own_skills(self):
        expected = {
            'melee_mage': [('通用技能', 3), ('近戰專屬', 5)],
            'ranged_mage': [('通用技能', 3), ('遠程專屬', 6)],
            'balanced_mage': [('通用技能', 3), ('均衡核心', 4),
                              ('遠程型態', 2), ('近戰型態', 3)],
        }
        for class_id, tabs in expected.items():
            with self.subTest(class_id=class_id):
                groups = skill_categories(class_id)
                self.assertEqual([(g['title'], len(g['skills'])) for g in groups], tabs)
                visible = [s for group in groups for s in group['skills']]
                self.assertEqual({s['id'] for s in visible},
                                 {s['id'] for s in available_skills(class_id)})
                self.assertEqual(len(visible), len({s['id'] for s in visible}))
                self.assertTrue(all(s['scope'] in ('all', class_id) for s in visible))
        self.assertEqual(skill_categories('unknown_class'), [])

    def test_both_magic_fortification_names_belong_to_correct_class(self):
        melee = {s['id'] for g in skill_categories('melee_mage') for s in g['skills']}
        ranged_ = {s['id'] for g in skill_categories('ranged_mage') for s in g['skills']}
        self.assertIn('melee_mana_fortify', melee)
        self.assertNotIn('ranged_arcane_power', melee)
        self.assertIn('ranged_arcane_power', ranged_)
        self.assertNotIn('melee_mana_fortify', ranged_)
        balanced = skill_categories('balanced_mage')
        self.assertEqual([s['id'] for s in balanced[2]['skills']],
                         ['balanced_arrow', 'balanced_burst'])
        self.assertEqual([s['id'] for s in balanced[3]['skills']],
                         ['balanced_slash', 'balanced_lifesteal', 'balanced_haste'])


class FakeRect:
    def __init__(self, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height
    def collidepoint(self, x, y=None):
        if y is None: x, y = x
        return self.x <= x < self.x+self.width and self.y <= y < self.y+self.height
    @property
    def center(self):
        return (self.x+self.width//2, self.y+self.height//2)


class FakeGlyph:
    def get_rect(self, **kwargs):
        return FakeRect(0,0,20,12)


class FakeFont:
    def render(self, value, antialias, color):
        return FakeGlyph()
    def size(self, value):
        return (len(value)*9, 16)


class FakeSurface:
    def get_size(self):
        return (850,226)
    def fill(self, color):
        return None
    def blit(self, src, dst):
        return None


class SkillPanelTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.save_path = Path(self.tmp.name)/'player_data.json'
        self.mock_player = patch.object(progression, 'PLAYER', self.save_path)
        self.mock_player.start()
        self.addCleanup(self.mock_player.stop)
        self.save_class('melee_mage')
        self.fake_pygame = types.ModuleType('pygame')
        self.fake_pygame.Rect = FakeRect
        for i, name in enumerate(('K_LEFT','K_RIGHT','K_UP','K_DOWN',
                                   'K_RETURN','K_SPACE','K_PAGEUP','K_PAGEDOWN')):
            setattr(self.fake_pygame, name, 100+i)
        self.fake_pygame.draw = types.SimpleNamespace(rect=lambda *a,**k: None)
        fake_font_support = types.ModuleType('ui.font_support')
        fake_font_support.load_cjk_font = lambda size: FakeFont()
        self.module_spec = importlib.util.spec_from_file_location(
            'skill_tree_panel_test', ROOT/'ui/skill_tree_panel.py')
        with patch.dict(sys.modules, {'pygame':self.fake_pygame,
                                      'ui.font_support':fake_font_support}):
            mod=importlib.util.module_from_spec(self.module_spec)
            self.module_spec.loader.exec_module(mod)
        self.panel = mod.SkillTreePanel()
        self.canvas = FakeSurface()

    def save_class(self, class_id):
        initial = json.loads((ROOT/'data/player/player_data.json').read_text(encoding='utf8'))
        initial['class_id'] = class_id
        initial['class_name'] = progression.CLASS_NAMES[class_id]
        initial['base_stats'] = progression.defaults(class_id)
        initial['skill_levels'] = {}
        initial['skill_schema_version'] = 2
        self.save_path.write_text(json.dumps(initial, ensure_ascii=False), encoding='utf8')

    def test_tabs_and_cards_follow_selected_profession(self):
        p=self.panel
        self.assertEqual([g['title'] for g in p.categories()],['通用技能','近戰專屬'])
        self.assertEqual(len(p.nodes()),3)
        self.assertTrue(p.handle_click(450,44))  # second tab
        self.assertEqual(len(p.nodes()),4)
        self.assertTrue(all(s['scope']=='melee_mage' for s in p.nodes()))
        p.draw(self.canvas)
        self.save_class('ranged_mage')
        p.invalidate()
        self.assertEqual([g['title'] for g in p.categories()],['通用技能','遠程專屬'])
        self.assertEqual(p.group_index,0)  # new profession resets category
        self.assertTrue(p.handle_key(self.fake_pygame.K_PAGEDOWN))
        self.assertEqual(len(p.nodes()),4)
        self.assertTrue(all(s['scope']=='ranged_mage' for s in p.nodes()))
        p.draw(self.canvas)
        self.save_class('balanced_mage')
        p.invalidate()
        self.assertEqual([g['title'] for g in p.categories()],
                         ['通用技能','均衡核心','遠程型態','近戰型態'])
        self.assertEqual(p.group_index,0)
        self.assertTrue(p.select_category(2))
        self.assertEqual([s['name'] for s in p.nodes()],['魔力箭','魔力爆發'])
        self.assertTrue(p.select_category(3))
        self.assertEqual([s['name'] for s in p.nodes()],['魔力斬','生命萃取','技能加速'])
        p.draw(self.canvas)

    def test_locked_skill_click_does_not_consume_points(self):
        p=self.panel
        self.assertTrue(p.select_category(1))
        before=p.snapshot()['player']['skill_points']
        x, y = p.node_rect(0).center
        self.assertTrue(p.handle_click(x,y))
        self.assertIn('任務',p.message)
        self.assertEqual(p.snapshot()['player']['skill_points'],before)


if __name__=='__main__':unittest.main()
