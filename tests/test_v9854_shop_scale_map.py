"""Current-release tests for V9.8.55; never claim SDL execution."""
from pathlib import Path
import json, unittest
from PIL import Image,ImageChops
from systems.collision_grid import all_world_rects,point_free,load_grid,reachable_cells,path_to_radius
R=Path(__file__).resolve().parents[1]
class ShopScaled(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=json.loads((R/'data/maps/item_shop.json').read_text(encoding='utf-8'))
        cls.n=next(n for n in cls.m['npcs'] if n['id']=='erin')
    def test_full_image_and_no_inline_npc(self):
        self.assertEqual(self.m['background'],self.m['layers']['ground'])
        self.assertIn('v9855',self.m['background'])
        with Image.open(R/self.m['background']) as im:self.assertEqual(im.size,(1672,941))
        self.assertEqual(self.n['sprite'],'npc_item_shop_witch_counter_v9838')
        manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text())['sprites']
        self.assertTrue((R/manifest[self.n['sprite']]['image']).is_file())
        self.assertTrue(self.m['background_baked_furniture'])
    def test_90px_player_70px_visible_counter_bust(self):
        p=Image.open(R/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA').crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
        bbox=p.getchannel('A').point(lambda a:255 if a>=25 else 0).getbbox()
        self.assertEqual(bbox[3]-bbox[1],90)
        self.assertAlmostEqual(94*self.n['sprite_scale'],75.2,places=5)
        top=self.n['position'][1]+self.n['sprite_visual_offset_y_px']-75
        self.assertEqual(top,261)
        self.assertEqual(self.n['counter_clip_world_y']-top,70)
        self.assertLess(70,90)
    def test_counter_occlusion_and_interaction(self):
        n=self.n; b=self.m['baked_collision_rects']
        self.assertIn([340,330,930,226],self.m['collision_rects'])
        self.assertFalse(point_free(*n['position'],all_world_rects(self.m)))  # merchant is behind the solid counter
        self.assertTrue(point_free(*n['interaction_anchor'],all_world_rects(self.m)))
        self.assertFalse(point_free(836,450,all_world_rects(self.m)))
        self.assertEqual(n['shop'],'item_shop')
    def test_world_pathing_and_exit(self):
        m=self.m
        g=load_grid(m,R/'data/collision_grids/item_shop.json')
        seen=reachable_cells(g,*m['spawn_points']['default'],cell=16)
        self.assertGreater(len(seen),1500)
        for p,r in ((self.n['interaction_anchor'],65),((836,902),45),((1325,650),55)):
            self.assertTrue(path_to_radius(seen,p,r,cell=16),(p,r))
    def test_no_ghost_sophie_or_other_map_change(self):
        hall=json.loads((R/'data/maps/academy_hall.json').read_text())
        self.assertNotIn('sophie',{n['id'] for n in hall['npcs']})
        self.assertEqual(len(list((R/'data/maps').glob('*.json'))),6)
if __name__=='__main__':unittest.main()
