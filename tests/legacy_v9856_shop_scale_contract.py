"""V9.8.56 static contract; real SDL screenshot is separate mandatory QA."""
import json, unittest, hashlib
from pathlib import Path
from PIL import Image
from systems.collision_grid import all_world_rects, load_grid, reachable_cells, point_free, path_to_radius
R=Path(__file__).resolve().parents[1]
class ShopV9856(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=json.loads((R/'data/maps/item_shop.json').read_text(encoding='utf-8'))
        cls.erin=next(n for n in cls.m['npcs'] if n['id']=='erin')
        cls.boxes=all_world_rects(cls.m)

    def test_background_is_clean_game_asset(self):
        m=self.m
        self.assertEqual(m['layers']['ground'],m['background'])
        self.assertIn('v9856',m['background'])
        with Image.open(R/m['background']) as im:
            self.assertEqual(im.size,(1672,941))
            self.assertEqual(im.mode,'RGB')
        self.assertTrue(m['background_baked_furniture'])

    def test_npc_is_separate_and_bust_smaller_than_player(self):
        player=Image.open(R/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
        player=player.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
        pbox=player.getchannel('A').point(lambda a:255 if a>=25 else 0).getbbox()
        self.assertEqual(pbox[3]-pbox[1],90)
        sprites=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
        entry=sprites[self.erin['sprite']]
        self.assertEqual(entry['mode'],'front_static_png')
        npc_png=Image.open(R/entry['image']).convert('RGBA')
        self.assertTrue(npc_png.getchannel('A').getextrema()[0]==0)
        self.assertEqual(self.erin['position'],[836,332])
        self.assertEqual(round(94*self.erin['sprite_scale']),56)
        top=self.erin['position'][1]+self.erin['sprite_visual_offset_y_px']-56
        self.assertEqual(top,334)
        self.assertEqual(self.erin['counter_clip_world_y']-top,52)
        self.assertLess(52,90)
        self.assertEqual(len([n for n in self.m['npcs'] if n['id']=='erin']),1)

    def test_scaled_counter_and_visible_collision(self):
        m=self.m
        self.assertLess(m['item_shop_counter_90px_v9856']['counter_bbox'][2],700)
        self.assertIn([513,380,650,171],m['collision_rects'])
        for p in ((836,430),(270,690),(1360,712)):
            self.assertFalse(point_free(*p,self.boxes), f'{p}: should collide with baked furniture')
        for p in ((836,585),(836,839),(836,893),(836,332),(1287,594)):
            self.assertTrue(point_free(*p,self.boxes), f'{p}: walkway should remain free')

    def test_spawn_to_interaction_exit_and_other_npc(self):
        m=self.m
        grid=load_grid(m,R/'data/collision_grids/item_shop.json')
        reached=reachable_cells(grid,*m['spawn_points']['default'],cell=16)
        self.assertGreater(len(reached),1500)
        for point,radius in (((836,587),65),((836,893),45),((1287,594),75)):
            self.assertTrue(path_to_radius(reached,point,radius,cell=16))

    def test_other_maps_and_npc_identity_retained(self):
        self.assertEqual(len(list((R/'data/maps').glob('*.json'))),6)
        hall=json.loads((R/'data/maps/academy_hall.json').read_text(encoding='utf-8'))
        self.assertNotIn('sophie',[n['id'] for n in hall['npcs']])
        self.assertEqual(self.erin['dialogue_profile'],'erin')
        self.assertEqual(self.erin['shop'],'item_shop')
if __name__=='__main__':unittest.main()
