"""V9.8.87 regression: the magic burst beam terminates at its real hit endpoint.

This suite is pure-Python (no SDL required). It verifies all cardinal aim
vectors, the unobstructed 650px reach even in a populated map, wall clipping,
72px logical width and the exact 0.35s damage cue. Pygame draw QA must be
performed independently in a runtime that has SDL/Pygame installed.
"""
import unittest
import ast
import math
from pathlib import Path
from PIL import Image
from systems.combat_skills import CombatSkills, world_collision_end
from systems.burst_alignment import burst_muzzle, burst_direction
from systems.skill_animation_timeline import BALANCED_TIMELINES

ROOT=Path(__file__).resolve().parents[1]
AXES={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}

class FakeProgress:
    def __init__(self):
        self.player={'class_id':'balanced_mage','level':20,'hp':350,'max_hp':350,
          'mp':500,'max_mp':500,'skill_levels':{'balanced_form':1,
          'balanced_arrow':1,'balanced_slash':1,'balanced_burst':1,
          'balanced_spirit':1,'balanced_haste':1,'balanced_lifesteal':1,
          'balanced_drive':1,'magic_bolt':1}}
        self.stat={'physical_attack':92,'magic_attack':101,'physical_defense':20,
          'magic_defense':25,'max_hp':350,'max_mp':500,'crit_rate':0,
          'crit_damage':150,'mana_regen_per_5s':0,'movement_bonus':0}
    def snapshot(self):return {'player':self.player.copy(),'stats':self.stat.copy()}
    def reload(self):return self.player
    def save(self):pass


def cast_burst(direction,obstacles=None,targets=None):
    p=(1000.,1000.)
    dx,dy=direction
    c=CombatSkills(FakeProgress())
    c.combo=8;c.spirit=50.;c.combo_remaining=2.5
    assert c.cast('balanced_burst',position=p,aim=(p[0]+dx*650,p[1]+dy*650),
                  obstacles=(obstacles or []),targets=(targets or [])),c.notice
    for _ in range(7):c.update(.05)  # crosses the 0.35s release cue
    hits=[x for x in c.effects if x.get('sid')=='balanced_burst']
    assert len(hits)==1
    return c,hits[0]

class BurstDirectionAndRangeTests(unittest.TestCase):
    def test_skill_data_and_time_preserved(self):
        c=CombatSkills(FakeProgress())
        self.assertEqual(c.val('balanced_burst','range'),650)
        self.assertEqual(c.val('balanced_burst','width'),72)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_burst'].event_time,.35)

    def test_650px_in_all_four_directions_with_map_obstacles_elsewhere(self):
        # The list is nonempty, as it is in GameScene; a wall elsewhere must
        # NOT shorten the beam by the legacy collision epsilon (1.3px).
        far=[(3500,3500,32,32)]
        for face,(dx,dy) in AXES.items():
            with self.subTest(face=face):
                c,fx=cast_burst((dx,dy),obstacles=far)
                x,y=fx['start'];ex,ey=fx['end']
                self.assertEqual((x,y),burst_muzzle((1000.,1000.),(dx,dy)))
                self.assertAlmostEqual(ex,x+650*dx,places=7)
                self.assertAlmostEqual(ey,y+650*dy,places=7)
                self.assertEqual(fx['width'],72)
                self.assertEqual(fx['kind'],'beam')
                self.assertEqual((c.combo,c.spirit),(0,0))

    def test_obstacle_shortens_both_visual_and_damage_ray(self):
        for face,(dx,dy) in AXES.items():
            with self.subTest(face=face):
                # Solid 20x20 wall starts 300px along the center of the ray.
                origin=burst_muzzle((1000.,1000.),(dx,dy))
                wx=origin[0]+dx*300-10 if dx==0 else (origin[0]+300 if dx>0 else origin[0]-320)
                wy=origin[1]+dy*300-10 if dy==0 else (origin[1]+300 if dy>0 else origin[1]-320)
                wall=(wx,wy,20,20)
                c,fx=cast_burst((dx,dy),obstacles=[wall])
                length=((fx['end'][0]-fx['start'][0])**2+
                        (fx['end'][1]-fx['start'][1])**2)**.5
                self.assertLess(length,650)
                self.assertGreater(length,270)
                self.assertLess(length,310)
                self.assertAlmostEqual(length,298.7,delta=.01)

    def test_width_and_endpoint_affect_hits_at_0_35(self):
        for face,(dx,dy) in AXES.items():
            with self.subTest(face=face):
                nx,ny=-dy,dx
                bx,by=burst_muzzle((1000.,1000.),(dx,dy))
                # All hit geometry now originates at the VFX portal core.
                t0={'x':bx+dx*650,'y':by+dy*650,'hp':2000,
                    'magic_defense':0,'radius':0}
                t1={'x':bx+dx*410+nx*35,'y':by+dy*410+ny*35,
                    'hp':2000,'magic_defense':0,'radius':0}
                t2={'x':bx+dx*410+nx*39,'y':by+dy*410+ny*39,
                    'hp':2000,'magic_defense':0,'radius':0}
                t3={'x':bx+dx*676,'y':by+dy*676,
                    'hp':2000,'magic_defense':0,'radius':0}
                p=(1000,1000)
                c=CombatSkills(FakeProgress());c.combo=8;c.spirit=50;c.combo_remaining=2.5
                self.assertTrue(c.cast('balanced_burst',position=p,
                   aim=(p[0]+dx*650,p[1]+dy*650),targets=[t0,t1,t2,t3]))
                for _ in range(6):c.update(.05)
                self.assertEqual([q['hp'] for q in [t0,t1,t2,t3]],[2000]*4)
                c.update(.05)
                self.assertLess(t0['hp'],2000)
                self.assertLess(t1['hp'],2000)
                self.assertEqual(t2['hp'],2000)
                self.assertEqual(t3['hp'],2000)

    def test_active_beam_atlas_has_four_directions_and_twelve_rgba_frames(self):
        path = ROOT / 'assets/effects/skills/balanced_mage/burst_beam_4dir_12.png'
        with Image.open(path) as image:
            self.assertEqual(image.size, (2172, 724))
            self.assertEqual(image.mode, 'RGBA')
            size = 181
            for row in range(4):
                for frame in range(12):
                    tile = image.crop((frame * size, row * size,
                                       (frame + 1) * size, (row + 1) * size))
                    alpha = tile.getchannel('A')
                    self.assertTrue(alpha.getbbox(), (row, frame))
                    self.assertEqual(alpha.getextrema()[0], 0)

    def test_renderer_beam_geometry_points_in_all_four_directions(self):
        # Extract the pure geometric helper without requiring Pygame/SDL.
        source=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        tree=ast.parse(source)
        cls=next(x for x in tree.body if isinstance(x,ast.ClassDef)
                 and x.name=='BalancedSkillArtwork')
        method=next(x for x in cls.body if isinstance(x,ast.FunctionDef)
                    and x.name=='burst_beam_geometry')
        method.decorator_list=[]
        module=ast.fix_missing_locations(ast.Module(body=[method],type_ignores=[]))
        ns={'math':math}
        exec(compile(module,'<beam_geom_test>','exec'),ns)
        beam_geometry=ns['burst_beam_geometry']
        expected={'down':-90.,'left':-180.,'right':0.,'up':90.}
        for face,(dx,dy) in AXES.items():
            with self.subTest(face=face):
                a=(1000.,1000.);b=(a[0]+dx*650,a[1]+dy*650)
                length,mid,angle=beam_geometry(a,b)
                self.assertAlmostEqual(length,650.)
                self.assertAlmostEqual(mid[0],1000+dx*325.)
                self.assertAlmostEqual(mid[1],1000+dy*325.)
                self.assertAlmostEqual(angle,expected[face])

    def test_existing_other_skills_not_renamed_or_retimed(self):
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_arrow'].event_time,.30)
        self.assertAlmostEqual(BALANCED_TIMELINES['balanced_slash'].event_time,.7*7/12)

if __name__=='__main__':unittest.main()
