"""V9.8.55 generated shop background + independent counter NPC contract."""
from pathlib import Path
import json, unittest
from PIL import Image
from systems.collision_grid import all_world_rects, point_free, load_grid, reachable_cells, path_to_radius
R=Path(__file__).resolve().parents[1]
class ShopV9855(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=json.loads((R/'data/maps/item_shop.json').read_text(encoding='utf-8'))
        cls.n=next(n for n in cls.m['npcs'] if n['id']=='erin')
        cls.boxes=all_world_rects(cls.m)
    def test_generated_background_is_exact_world_size_and_npc_free_asset(self):
        self.assertEqual(self.m['background'],self.m['layers']['ground'])
        self.assertIn('v9855',self.m['background'])
        with Image.open(R/self.m['background']) as im:
            self.assertEqual(im.size,(1672,941))
            self.assertEqual(im.mode,'RGB')
        manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
        self.assertEqual(manifest[self.n['sprite']]['mode'],'front_static_png')
        self.assertTrue((R/manifest[self.n['sprite']]['image']).is_file())
        self.assertTrue(self.m['background_baked_furniture'])
    def test_upper_body_is_smaller_than_full_body_player(self):
        player=Image.open(R/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA').crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
        bbox=player.getchannel('A').point(lambda a:255 if a>=25 else 0).getbbox()
        self.assertEqual(bbox[3]-bbox[1],90)
        self.assertAlmostEqual(94*self.n['sprite_scale'],75.2,places=4)
        top=self.n['position'][1]+self.n['sprite_visual_offset_y_px']-75
        self.assertEqual(top,261)
        self.assertEqual(self.n['counter_clip_world_y']-top,70)
        self.assertLess(70,90)
        self.assertTrue(self.n['scale_check_v9855']['npc_is_independent_transparent_png'])
    def test_counter_is_solid_and_player_front_is_walkable(self):
        self.assertIn([340,330,930,226],self.m['collision_rects'])
        self.assertFalse(point_free(836,450,self.boxes))
        self.assertTrue(point_free(836,620,self.boxes))
        self.assertTrue(point_free(*self.m['spawn_points']['default'],self.boxes))
    def test_interaction_and_route_are_reachable(self):
        g=load_grid(self.m,R/'data/collision_grids/item_shop.json')
        reached=reachable_cells(g,*self.m['spawn_points']['default'],cell=16)
        self.assertTrue(path_to_radius(reached,self.n['interaction_anchor'],75,cell=16))
        self.assertTrue(path_to_radius(reached,(836,902),50,cell=16))
        berk=next(n for n in self.m['npcs'] if n['id']=='berk')
        self.assertTrue(path_to_radius(reached,berk['position'],55,cell=16))
    def test_only_item_shop_map_changed(self):
        self.assertEqual(len(list((R/'data/maps').glob('*.json'))),6)
        for name in ('academy_entrance','academy_hall','academy_library','academy_classroom','weapon_shop'):
            self.assertEqual((R/f'data/maps/{name}.json').read_bytes(),(Path('/mnt/data/work_v9855')/f'data/maps/{name}.json').read_bytes())
        hall=json.loads((R/'data/maps/academy_hall.json').read_text(encoding='utf-8'))
        self.assertNotIn('sophie',{n['id'] for n in hall['npcs']})
if __name__=='__main__': unittest.main()
