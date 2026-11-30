"""V9.8.88: game-sprite and range contract, independent of Pygame.
Real GameScene.draw screenshots still require Pygame/SDL in the runtime.
"""
import ast
import hashlib
import math
from pathlib import Path
import unittest
from PIL import Image
from systems.skill_animation_timeline import BALANCED_TIMELINES
from systems.combat_skills import world_collision_end

ROOT=Path(__file__).resolve().parents[1]
AXES={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}

class TestV9888SeparatedBurst(unittest.TestCase):
    def test_two_distinct_new_aligned_atlases(self):
        p=ROOT/'assets/characters/sprites/balanced_mage/burst_cast_actor_4dir_12.png'
        q=ROOT/'assets/effects/skills/balanced_mage/burst_beam_4dir_12.png'
        assert p!=q
        with Image.open(p) as actor, Image.open(q) as beam:
            self.assertEqual(actor.mode,'RGBA')
            self.assertEqual(beam.mode,'RGBA')
            self.assertEqual(actor.size,(160*12,112*4))
            self.assertEqual(beam.size,(181*12,181*4))
            self.assertNotEqual(hashlib.sha256(p.read_bytes()).digest(),
                                hashlib.sha256(q.read_bytes()).digest())
            for row in range(4):
                for f in range(12):
                    t=actor.crop((f*160,row*112,(f+1)*160,(row+1)*112))
                    self.assertTrue(t.getchannel('A').getbbox(),(row,f))
                    u=beam.crop((f*181,row*181,(f+1)*181,(row+1)*181))
                    self.assertTrue(u.getchannel('A').getbbox(),(row,f))

    def test_actor_selection_is_unique_for_burst(self):
        src=(ROOT/'systems/balanced_skill_art.py').read_text()
        cls=next(x for x in ast.parse(src).body if isinstance(x,ast.ClassDef)
                 and x.name=='BalancedSkillArtwork')
        method=next(x for x in cls.body if isinstance(x,ast.FunctionDef)
                    and x.name=='select_combat_pose')
        method.decorator_list=[]
        scope={}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[])),
                     '<select_combat_pose>','exec'),scope)
        pose=scope['select_combat_pose']
        self.assertEqual(pose('ranged','idle','balanced_burst','cast',0.0,0),('burst',0))
        self.assertEqual(pose('ranged','idle','balanced_burst','cast',.7,0),('burst',8))
        self.assertEqual(pose('ranged','idle','balanced_burst','cast',.999,0),('burst',11))
        self.assertEqual(pose('ranged','idle','balanced_arrow','attack',.7,0),('action',8))
        self.assertEqual(pose('melee','idle','balanced_slash','attack',.7,0),('action',8))
        self.assertIn("burst_cast_actor_4dir_12.png",src)
        self.assertIn("burst_beam_4dir_12.png",src)
        self.assertNotIn("'balanced_burst': 'burst_cast.png'",src)
        self.assertNotIn("('balanced_burst','burst_beam.png'",src)
        self.assertNotIn('self.burst_charge',src)

    def test_four_cardinal_650px_and_obstacle_end(self):
        for name,(dx,dy) in AXES.items():
            with self.subTest(name=name):
                a=(1000.,1000.)
                b=(a[0]+650*dx,a[1]+650*dy)
                self.assertEqual(world_collision_end(a,b,[(3500,3500,20,20)],True),b)
                self.assertAlmostEqual(math.dist(a,b),650.)
                wall= ((1300,990,20,20) if dx==1 else
                       (680,990,20,20) if dx==-1 else
                       (990,1300,20,20) if dy==1 else (990,680,20,20))
                stop=world_collision_end(a,b,[wall],True)
                self.assertLess(math.dist(a,stop),650)

    def test_gameplay_timeline_is_still_035(self):
        spec=BALANCED_TIMELINES['balanced_burst']
        self.assertEqual(spec.frames,12)
        self.assertEqual(spec.event_frame,8)
        self.assertAlmostEqual(spec.event_time,.35)
        self.assertEqual(spec.filename,'burst_cast_actor_4dir_12.png')

    def test_beam_core_source_visible_not_blank(self):
        # New four-direction source has cross-cell bleed. Rendering chooses a
        # known-opaque plasma strip from its new right-face material and
        # rotates that along the true hit vector, avoiding invisible up/down.
        with Image.open(ROOT/'assets/effects/skills/balanced_mage/burst_beam_4dir_12.png') as im:
            for idx in range(4,7):
                cell=im.crop((idx*181,2*181,(idx+1)*181,3*181))
                band=cell.crop((109,75,137,105)).getchannel('A')
                pixels=list(band.getdata())
                self.assertGreater(sum(pixels)/len(pixels),200,(idx,'empty core'))

if __name__=='__main__':unittest.main()
