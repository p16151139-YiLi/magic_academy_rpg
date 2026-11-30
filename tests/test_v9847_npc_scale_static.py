"""No pygame dependency; deterministic check against V9.8.47 sprite scale contract."""
from pathlib import Path
import json,unittest
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
AUDIT=json.loads((ROOT/'V9_8_47_NPC_SCALE_AUDIT.json').read_text('utf8'))
MAPS=AUDIT['map_npc_target_heights_px']
MANIFEST=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']

@unittest.skipIf((ROOT/"V9_8_48_POSE_AND_BUST_SCALE_FIX.json").exists(), "Superseded V9.8.47 standing-only proportions; use V9.8.48 form-aware test")
class TestNPCScale(unittest.TestCase):
    def test_source_player_nearest_neighbor_visible_height(self):
        source=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA')
        self.assertEqual(source.size[1],256)
        source=source.crop((0,0,64,64)).resize((96,96),Image.Resampling.NEAREST)
        bounds=source.getchannel('A').point(lambda x:255 if x>=25 else 0).getbbox()
        self.assertEqual(bounds[3]-bounds[1],90)

    def test_all_26_unique_map_npcs_have_independent_scale(self):
        self.assertEqual(sum(len(ns) for ns in MAPS.values()),26)
        ids=[]
        for map_id,heights in MAPS.items():
            d=json.loads((ROOT/'data/maps'/f'{map_id}.json').read_text('utf8'))
            self.assertEqual({x['id'] for x in d['npcs']},set(heights))
            for npc in d['npcs']:
                self.assertEqual(npc['scale_check_v9847']['target_npc_visible_height_px'],heights[npc['id']])
                self.assertAlmostEqual(94*npc['sprite_scale'],heights[npc['id']],places=4)
                ids.append((map_id,npc['id']))
        self.assertEqual(len(ids),len(set(ids)))

    def test_all_pose_assets_independent_and_seated_chairs_paired(self):
        for map_id in MAPS:
            d=json.loads((ROOT/'data/maps'/f'{map_id}.json').read_text('utf8'))
            for n in d['npcs']:
                meta=MANIFEST[n['sprite']]
                if n.get('pose')=='sit':
                    chairs=[ch for ch in d.get('chairs',[]) if ch['id']==n['seat_id'] and ch['occupied_by']==n['id']]
                    self.assertEqual(len(chairs),1,(map_id,n['id']))
                    seat=chairs[0]
                    self.assertEqual(seat['facing'],n.get('facing'))
                    self.assertTrue((ROOT/meta['seated_assets'][seat['facing']]).is_file())
                elif meta['mode']=='front_static_png':
                    self.assertTrue((ROOT/meta['image']).is_file())
                else:
                    self.assertEqual(meta['mode'],'four_direction_atlas')
                    self.assertTrue((ROOT/meta['atlas']).is_file())
    def test_six_maps_do_not_reintroduce_forest(self):
        paths={x.stem for x in (ROOT/'data/maps').glob('*.json')}
        self.assertEqual(paths,set(MAPS))

if __name__=='__main__':unittest.main()
