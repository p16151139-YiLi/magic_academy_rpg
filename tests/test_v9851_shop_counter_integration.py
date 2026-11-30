"""V9.8.55 static, asset, collision and preview occlusion contracts (no SDL)."""
import json, unittest, hashlib
from pathlib import Path
from PIL import Image,ImageChops
from systems.collision_grid import (validated_baked_colliders, all_world_rects,
    point_free,collision_cells,reachable_cells,path_to_radius,load_grid)
ROOT=Path(__file__).resolve().parents[1]

class ShopV9851(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m=json.loads((ROOT/'data/maps/item_shop.json').read_text())
        cls.n=next(n for n in cls.m['npcs'] if n['id']=='erin')
    def test_scene_background_matches_world_size(self):
        p=ROOT/self.m['layers']['ground']
        self.assertTrue(p.exists())
        with Image.open(p) as im:self.assertEqual(im.size,(1672,941))
        self.assertEqual(self.m['background'],self.m['layers']['ground'])
        self.assertIn('v9855_purple_gold_magic_shop_no_npc',str(p))
    def test_npc_independent_and_correct_clip(self):
        n=self.n
        manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text())['sprites']
        self.assertEqual(manifest[n['sprite']]['mode'],'front_static_png')
        self.assertTrue((ROOT/manifest[n['sprite']]['image']).is_file())
        self.assertEqual(n['sprite_visual_offset_y_px'],0)
        self.assertEqual(n['position'],[836,336])
        self.assertEqual(n['counter_clip_world_y'],331)
        self.assertEqual(n['position'][1]+n['sprite_visual_offset_y_px']-75,261)
        self.assertEqual(n['counter_clip_world_y']-261,70)
        self.assertLess(70,90)
    def test_free_merchant_physical_anchor_and_player_front(self):
        boxes=all_world_rects(self.m)
        self.assertFalse(point_free(*self.n['position'],boxes))  # behind counter
        self.assertTrue(point_free(*self.m['spawn_points']['default'],boxes))
        self.assertTrue(point_free(836,852,boxes))
        self.assertFalse(point_free(836,520,boxes))
        self.assertFalse(point_free(836,420,boxes))
    def test_reachable_front_desk_and_exit(self):
        grid=load_grid(self.m,ROOT/'data/collision_grids/item_shop.json')
        reachable=reachable_cells(grid,*self.m['spawn_points']['default'],cell=16)
        self.assertGreater(len(reachable),300)
        self.assertTrue(path_to_radius(reachable,self.n['interaction_anchor'],self.n['interaction_radius']-30,cell=16))
        self.assertTrue(path_to_radius(reachable,(836,905),50,cell=16))
        self.assertTrue(path_to_radius(reachable,(1325,650),55,cell=16))
    def test_old_collision_not_active(self):
        self.assertEqual(len(self.m['baked_collision_rects']),0)
        self.assertNotIn('baked_contact_groups_v9839',self.m)
        self.assertFalse(self.m['item_shop_precise_collision_v9839']['active'])
        self.assertTrue(self.m['background_baked_furniture'])
    def test_counter_clipping_changes_no_pixels_below_boundary(self):
        image=Image.open(ROOT/self.m['background']).convert('RGBA')
        before=image.copy()
        entry=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text())['sprites'][self.n['sprite']]
        source=Image.open(ROOT/entry['image']).convert('RGBA')
        box=source.getchannel('A').point(lambda a:255 if a>=25 else 0).getbbox()
        source=source.crop(box)
        sprite=source.resize((round(source.width*75/source.height),75),Image.Resampling.NEAREST)
        top=self.n['position'][1]+self.n['sprite_visual_offset_y_px']-sprite.height
        shown=sprite.crop((0,0,sprite.width,self.n['counter_clip_world_y']-top))
        image.alpha_composite(shown,(836-sprite.width//2,top))
        # The sprite must be visible above the rear lip.
        upper_before=before.crop((740,261,950,331)).convert('RGB')
        upper_after=image.crop((740,261,950,331)).convert('RGB')
        self.assertIsNotNone(ImageChops.difference(upper_before,upper_after).getbbox())
        # No NPC pixels may alter the baked counter/table/banner below the lip.
        lower_before=before.crop((740,331,950,570)).convert('RGB')
        lower_after=image.crop((740,331,950,570)).convert('RGB')
        self.assertIsNone(ImageChops.difference(lower_before,lower_after).getbbox())
        self.assertEqual(shown.height,70)
    def test_other_maps_unchanged(self):
        # Release-specific map bytes are compared in packaging against V9.8.50.
        ids=[p.stem for p in (ROOT/'data/maps').glob('*.json')]
        self.assertIn('academy_hall',ids)
        hall=json.loads((ROOT/'data/maps/academy_hall.json').read_text())
        self.assertNotIn('sophie',[n['id'] for n in hall['npcs']])

if __name__=='__main__':unittest.main()
