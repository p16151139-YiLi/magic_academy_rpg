"""Static coverage gate for the Pygame GameScene.draw QA script.

This DOES NOT pretend that the real SDL screenshot script has run.
"""
import ast
import json
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
SRC=(ROOT/'tools/capture_v9892_full_skill_gamescene.py').read_text(encoding='utf8')

class TestV9892QaCoverage(unittest.TestCase):
 def test_coverage_11_active_eight_passive(self):
  tree=json.loads((ROOT/'data/skills/skill_tree.json').read_text())['skills']
  active={s['id'] for s in tree if s['kind']!='passive'}
  passive={s['id'] for s in tree if s['kind']=='passive'}
  ast.parse(SRC)
  self.assertEqual(len(active),11)
  self.assertEqual(len(passive),8)
  for sid in active | passive:
   self.assertIn(repr(sid),SRC)
 def test_no_fake_game_frame_report(self):
  self.assertIn('scene.draw()',SRC)
  self.assertIn('pygame.image.save',SRC)
  self.assertIn('full_visual_acceptance\':False',SRC)
  self.assertIn('TemporaryDirectory',SRC)
  self.assertNotIn('Image.new(',SRC)
  self.assertNotIn('Image.alpha_composite(',SRC)
