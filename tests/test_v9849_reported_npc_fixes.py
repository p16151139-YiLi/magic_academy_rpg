"""V9.8.49 user screenshots: lower bench Sophie removal, Faye sitting, Erin counter."""
import unittest,json,hashlib
from pathlib import Path
from PIL import Image
from systems.map_manager import MapManager
R=Path(__file__).resolve().parents[1]

class ReportedNPCFixes(unittest.TestCase):
    def setUp(self):
        self.mm=MapManager(R)
        self.hall=self.mm.load_map('academy_hall')
        self.shop=self.mm.load_map('item_shop')

    def test_sophie_is_not_in_active_hall_map_or_preload(self):
        self.assertNotIn('sophie',{n['id'] for n in self.hall['npcs']})
        self.assertEqual(len(self.hall['npcs']),7)
        self.assertFalse(any(n.get('sprite')=='npc_sophie_v8' for n in self.hall['npcs']))

    def test_old_map_sophie_is_still_filtered_by_loader(self):
        import inspect
        source=inspect.getsource(MapManager.load_map)
        self.assertIn('frozenset({"sophie"})',source)
        self.assertIn('data["npcs"] = [npc',source)

    def test_faye_and_arden_are_shorter_seated_and_still_anchored(self):
        for name in ('visitor_faye','visitor_arden'):
            npc=next(n for n in self.hall['npcs'] if n['id']==name)
            chair=next(c for c in self.hall['chairs'] if c['id']==npc['seat_id'])
            self.assertEqual(npc['pose'],'sit')
            self.assertEqual(chair['occupied_by'],name)
            self.assertEqual(chair['seat_anchor'],npc['position'])
            self.assertTrue(chair['virtual_seat'])
            self.assertEqual(npc['scale_check_v9849']['target_art_visible_height_px'],70)
            self.assertAlmostEqual(94*npc['sprite_scale'],70,delta=0.0001)
            self.assertEqual(chair['seated_foot_offset_y']+npc['sprite_pose_adjust_y_px'],15)

    def test_counter_bust_preserves_clip_and_shop_function(self):
        npc=next(n for n in self.shop['npcs'] if n['id']=='erin')
        self.assertEqual(npc['position'],[836,336])
        self.assertEqual(npc['sprite_visual_offset_y_px'],0)
        self.assertEqual(npc['counter_clip_world_y'],331)
        self.assertEqual(npc['interaction_anchor'],[836,620])
        self.assertEqual(npc['shop'],'item_shop')
        self.assertEqual(npc['scale_check_v9855']['npc_visible_above_counter_px'],70)
        self.assertLess(npc['scale_check_v9855']['npc_visible_above_counter_px'],90)
        self.assertAlmostEqual(94*npc['sprite_scale'],75.2,delta=0.0001)

    def test_all_six_maps_and_25_unique_live_npcs(self):
        maps={p.stem:json.loads(p.read_text('utf8')) for p in (R/'data/maps').glob('*.json')}
        self.assertEqual(len(maps),6)
        names=[n['id'] for m in maps.values() for n in m['npcs']]
        self.assertEqual(len(names),25)
        self.assertEqual(len(set(names)),25)

if __name__=='__main__': unittest.main()
