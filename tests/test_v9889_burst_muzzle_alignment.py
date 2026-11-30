"""V9.8.89 regression: actual beam/attack origin meets authored cast portal.
Pure Python + Pillow checks are not a substitute for real SDL GameScene.draw.
"""
import unittest
import math
from pathlib import Path
from PIL import Image
from systems.burst_alignment import (burst_muzzle,burst_muzzle_offset,
    burst_face,burst_direction,BURST_RING_IN_CELL,BURST_CELL_SIZE)
from systems.combat_skills import world_collision_end
from tests.test_v9887_burst_range_and_directions import FakeProgress
from systems.combat_skills import CombatSkills

ROOT=Path(__file__).resolve().parents[1]
AXES={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}

class BurstMuzzleAlignmentTests(unittest.TestCase):
    def test_authoritative_actor_sheet_burst_ring_centers(self):
        path=ROOT/'assets/characters/sprites/balanced_mage/burst_cast_actor_4dir_12.png'
        im=Image.open(path).convert('RGBA')
        self.assertEqual(im.size,(1920,448))
        for row,face in enumerate(AXES):
            x,y=BURST_RING_IN_CELL[face]
            self.assertTrue(15<x<145 and 10<y<90)
            # The local center must be visibly a bright charged core in
            # the actual firing frame, not merely a tuned arbitrary offset.
            frame=im.crop((8*160,row*112,9*160,(row+1)*112))
            region=frame.crop((x-7,y-7,x+8,y+8))
            pixels=list(region.getdata())
            bright=sum(1 for r,g,b,a in pixels if a>150 and (r+g+b)>550)
            self.assertGreater(bright,10,(face,bright))

    def test_actor_draw_anchor_exactly_matches_physics_start(self):
        origin=(1350.,940.)
        # Compare the exact cell-to-world transform used by draw_combat_actor:
        # midbottom=(player.rect.centerx, player.rect.bottom+7)
        for face,(dx,dy) in AXES.items():
            with self.subTest(face=face):
                local_x,local_y=BURST_RING_IN_CELL[face]
                expected=(origin[0]-80+local_x,
                    origin[1]+9+7-112+local_y)
                self.assertEqual(burst_muzzle(origin,(dx,dy)),expected)

    def test_one_shared_start_fires_650_pixels_at_72_width(self):
        for face,(dx,dy) in AXES.items():
            p=(1000.,1000.)
            c=CombatSkills(FakeProgress())
            c.combo=8;c.spirit=50.;c.combo_remaining=2.5
            self.assertTrue(c.cast('balanced_burst',position=p,
                aim=(p[0]+dx*1000,p[1]+dy*1000),targets=[]))
            for _ in range(7):c.update(.05)
            f=[e for e in c.effects if e['sid']=='balanced_burst']
            self.assertEqual(len(f),1)
            fx=f[0]
            self.assertEqual(fx['start'],burst_muzzle(p,(dx,dy)))
            self.assertEqual(fx['end'],(fx['start'][0]+650*dx,
                                        fx['start'][1]+650*dy))
            self.assertEqual(fx['width'],72)
            self.assertAlmostEqual(math.dist(fx['start'],fx['end']),650.)

    def test_diagonal_aim_snaps_to_visual_cardinal_facing(self):
        for direction,expected in [((1,.6),'right'),((-1,.6),'left'),
                                   ((.6,1),'down'),((.6,-1),'up')]:
            c=CombatSkills(FakeProgress());c.combo=8;c.spirit=10
            center=(1100.,1100.)
            self.assertTrue(c.cast('balanced_burst',position=center,
                aim=(center[0]+direction[0]*1000,
                     center[1]+direction[1]*1000),targets=[]))
            self.assertEqual(burst_face(c.direction),expected)
            self.assertEqual(c.direction,burst_direction(direction))
            for _ in range(7):c.update(.05)
            fx=[e for e in c.effects if e['sid']=='balanced_burst'][0]
            self.assertEqual(fx['start'],burst_muzzle(center,expected))

    def test_wall_clipping_applies_from_same_new_origin(self):
        for face,(dx,dy) in AXES.items():
            start=burst_muzzle((1000.,1000.),face)
            ox,oy=start
            if dx:wall=(ox+dx*300-(20 if dx<0 else 0),oy-10,20,20)
            else:wall=(ox-10,oy+dy*300-(20 if dy<0 else 0),20,20)
            end=(ox+dx*650,oy+dy*650)
            hit=world_collision_end(start,end,[wall],True)
            self.assertAlmostEqual(math.dist(start,hit),298.7,places=6)

    def test_duplicate_portal_overlay_removed_from_render(self):
        txt=(ROOT/'systems/balanced_skill_art.py').read_text(encoding='utf8')
        start=txt.index('    def _draw_burst_beam(')
        end=txt.index('    def draw_projectile_or_beam(',start)
        method=txt[start:end]
        self.assertNotIn('portal=pygame.transform',method)
        self.assertNotIn('min(42.',method)
        self.assertIn("start,end=fx['start'],fx['end']",method)

if __name__=='__main__':unittest.main()
