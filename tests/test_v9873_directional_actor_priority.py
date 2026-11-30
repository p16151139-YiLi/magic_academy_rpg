"""V9.8.73 static/pixel regression suite; actual SDL must also run in Colab."""
import ast
import json
import unittest
from pathlib import Path
from PIL import Image, ImageChops
from systems.skill_animation_timeline import BALANCED_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
CH=ROOT/'assets/characters/sprites/balanced_mage'


def load_pose_selector_without_pygame():
    """Exercise the actual pure method even on machines with no pygame-ce."""
    node=ast.parse((ROOT/'systems/balanced_skill_art.py').read_text('utf8'))
    cls=next(n for n in node.body if isinstance(n,ast.ClassDef) and n.name=='BalancedSkillArtwork')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='select_combat_pose')
    fn.decorator_list=[]
    env={}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[])),'sprite selector','exec'),env)
    return env[fn.name]

class TestDirectionalActorPriority(unittest.TestCase):
    def test_12_frame_swing_and_bow_have_four_nonempty_directions(self):
        for form in ('melee','ranged'):
            im=Image.open(CH/f'combat_action_{form}.png').convert('RGBA')
            self.assertEqual(im.size,(1920,448))
            for direction in range(4):
                frames=[im.crop((160*i,112*direction,160*(i+1),112*(direction+1))) for i in range(12)]
                self.assertTrue(all(fr.getchannel('A').getbbox() for fr in frames))
                # Independent direction rows must display a different model angle.
                self.assertNotEqual(frames[0].tobytes(),im.crop((0,0,160,112)).tobytes()) if direction else None
                self.assertGreaterEqual(sum(f1.tobytes()!=f2.tobytes() for f1,f2 in zip(frames,frames[1:])), 8 if direction in (0,3) else 5)
                # Foot contact and shading should not jump several world pixels.
                bottoms=[f.getchannel('A').getbbox()[3] for f in frames]
                self.assertLessEqual(max(bottoms)-min(bottoms),10)

    def test_generic_nonattack_cast_has_own_4dir_frames(self):
        for form in ('melee','ranged'):
            with Image.open(CH/f'combat_cast_{form}.png') as im:
                self.assertEqual((im.mode,im.size),('RGBA',(1280,448)))
                for row in range(4):
                    frames=[im.crop((160*i,row*112,160*(i+1),(row+1)*112)) for i in range(8)]
                    self.assertTrue(all(fr.getchannel('A').getbbox() for fr in frames))
                    self.assertGreaterEqual(len({f.tobytes() for f in frames}),5)

    def test_combat_priority_is_explicit(self):
        pose=load_pose_selector_without_pygame()
        self.assertEqual(pose('melee','walk','balanced_slash','attack',7/12,4),('action',7))
        self.assertEqual(pose('ranged','walk','balanced_arrow','cast',9/12,5),('action',9))
        self.assertEqual(pose('ranged','walk','balanced_burst','cast',.50,3),('cast',4))
        self.assertEqual(pose('melee','walk',None,'hurt',.3,3)[0],'cast')
        self.assertEqual(pose('melee','walk',None,'idle',.0,5),('walk',5))
        self.assertEqual(pose('melee','idle',None,'idle',.0,5),('idle',0))
        source=(ROOT/'systems/player_entity.py').read_text('utf8')
        self.assertIn("action_state=(self.animator.state if in_action else 'idle')",source)
        self.assertIn('self._balanced_active_skill=None',source)

    def test_gameplay_cue_unmodified(self):
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time,.70*7/12)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)
        meta=json.loads((CH/'v9873_motion_manifest.json').read_text('utf8'))
        self.assertEqual(meta['keyframes']['balanced_slash']['index'],7)
        self.assertEqual(meta['keyframes']['balanced_arrow']['index'],9)
        source=(ROOT/'systems/combat_skills.py').read_text('utf8')
        self.assertIn("'timeline_frame':spec.event_frame",source)
        self.assertIn("'charge':spec.event_time/haste",source)

if __name__=='__main__':unittest.main()
