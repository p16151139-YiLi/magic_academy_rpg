"""Pillow/stdlib checks of source-restored enemy move and attack atlases.

These tests verify actual production-file routing, exact framing and timeline.
They do not claim to exercise Pygame GameScene.draw().
"""
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from PIL import Image
from systems.enemy_animation import choose_enemy_frame
from systems.enemy_system import EnemySystem

BASE=Path(__file__).resolve().parents[1]
ROOT=BASE/'assets/enemies/v9902'

class EnemySpriteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest=json.loads((ROOT/'manifest.json').read_text(encoding='utf8'))

    def test_eight_original_enemy_models(self):
        self.assertEqual(len(self.manifest),8)
        for name,info in self.manifest.items():
            self.assertTrue((ROOT/info['original_source']).is_file(),name)
            self.assertEqual(info['directions'],['down','left','right','up'])
            self.assertEqual(info['frames'],6)
            self.assertEqual(len(info['foot_anchor']),2)

    def test_all_384_frames_have_content_no_alpha_touching_edges(self):
        count=0
        for name,info in self.manifest.items():
            w,h=info['cell']
            self.assertEqual(w,h)
            for action in ('move','attack'):
                im=Image.open(ROOT/info[action]).convert('RGBA')
                self.assertEqual(im.size,(6*w,4*h),(name,action))
                for row in range(4):
                    for col in range(6):
                        frame=im.crop((col*w,row*h,(col+1)*w,(row+1)*h))
                        binary=frame.getchannel('A').point(lambda v:255 if v>=70 else 0)
                        bbox=binary.getbbox()
                        with self.subTest(name=name,action=action,row=row,col=col):
                            self.assertIsNotNone(bbox)
                            self.assertGreater(sum(binary.histogram()[1:]),70)
                            self.assertGreaterEqual(bbox[0],5)
                            self.assertGreaterEqual(bbox[1],5)
                            self.assertLessEqual(bbox[2],w-5)
                            self.assertLessEqual(bbox[3],h-5)
                        count+=1
        self.assertEqual(count,384)

    def test_hound_no_gray_matte_in_perimeter(self):
        info=self.manifest['crystal_hound']
        for act in ('move','attack'):
            im=Image.open(ROOT/info[act]).convert('RGBA')
            px=im.load();w,h=info['cell']
            for col in range(6):
                for row in range(4):
                    for i in range(8):
                        for dx,dy in ((i,i),(w-1-i,i),(i,h-1-i),(w-1-i,h-1-i)):
                            self.assertEqual(px[col*w+dx,row*h+dy][3],0)

    def test_production_renderer_uses_new_atlases_and_pure_timeline(self):
        text=(BASE/'systems/enemy_renderer.py').read_text(encoding='utf8')
        self.assertIn("'assets/enemies/v9904'",text)  # Active V9.9.04 supersedes V9.9.02
        self.assertIn('choose_enemy_frame(e,meta)',text)
        self.assertIn("foot_x,foot_y=meta['foot_anchor']",text)
        scene=(BASE/'scenes/game_scene.py').read_text(encoding='utf8')
        self.assertIn('self.enemy_renderer = EnemyRenderer()',scene)
        self.assertIn('self.enemy_renderer.draw(screen,self.camera,self.enemy_system)',scene)


class EnemyTimelineTests(unittest.TestCase):
    @staticmethod
    def mob(phase='idle',elapsed=0.0,move=None,walk_distance=0.0,clock=0.0):
        return SimpleNamespace(phase=phase,phase_elapsed=elapsed,current_move=move,
                               walk_distance=walk_distance,animation_clock=clock)

    def test_no_false_walk_cycle_when_stationary(self):
        meta={'frames':6,'walk_stride_px':10}
        for t in (0,1,50,1000):
            self.assertEqual(choose_enemy_frame(self.mob(clock=t),meta),('move',0))
            self.assertEqual(choose_enemy_frame(self.mob(phase='approach',clock=t),meta),('move',0))

    def test_distance_based_walk(self):
        meta={'frames':6,'walk_stride_px':10}
        self.assertEqual(choose_enemy_frame(self.mob('approach',walk_distance=23),meta),('move',2))
        self.assertEqual(choose_enemy_frame(self.mob('reposition',walk_distance=47),meta),('move',4))
        self.assertEqual(choose_enemy_frame(self.mob('return',walk_distance=62),meta),('move',0))

    def test_attack_follows_windup_impact_recovery_not_global_clock(self):
        move={'windup':0.3,'active':0.2,'recovery':0.2}
        m={'frames':6,'walk_stride_px':10}
        phases=[('telegraph',0,0),('telegraph',.14,1),('telegraph',.28,2),
                ('active',0,3),('active',.15,4),('recover',0,5),('recover',.19,5)]
        for phase,elapsed,index in phases:
            with self.subTest(phase=phase,elapsed=elapsed):
                for clock in (0,1000):
                    e=self.mob(phase,elapsed,move,walk_distance=100,clock=clock)
                    self.assertEqual(choose_enemy_frame(e,m),('attack',index))

    def test_wall_prevents_walk_distance_buildup(self):
        root=BASE/'data/enemies/enemy_design_v1.json'
        world=EnemySystem(config_path=root)
        world.load_map({'id':'walk_qa','width':800,'height':500,'enemies':[]},[(200,0,10,500)])
        actor=world.spawn('training_doll',(180,240))
        for _ in range(12):
            world._move_towards(actor,(270,240),.05,None)
        self.assertLess(actor.x,200)
        self.assertLess(actor.walk_distance,9)
        self.assertEqual(choose_enemy_frame(actor,{'frames':6,'walk_stride_px':10}),('move',0))

if __name__=='__main__':
    unittest.main()
