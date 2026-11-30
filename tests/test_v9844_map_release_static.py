"""Release V9.8.44: verify the six actual art files and portal graph offline.
This test does NOT claim Pygame execution; runtime test covers that separately.
"""
import hashlib, json, unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
EXPECTED={'academy_entrance','academy_hall','academy_library','academy_classroom','item_shop','weapon_shop'}
class MapReleaseArtTests(unittest.TestCase):
    def test_release_images_exactly_match(self):
        manifest=json.loads((ROOT/'data/map_art_release_v9844.json').read_text(encoding='utf8'))
        self.assertEqual(manifest['version'],'V9.8.44')
        self.assertEqual(set(manifest['maps']),EXPECTED)
        self.assertEqual({p.stem for p in (ROOT/'data/maps').glob('*.json')},EXPECTED)
        for mid,pin in manifest['maps'].items():
            p=ROOT/'data/maps'/f'{mid}.json'
            payload=p.read_bytes()
            self.assertEqual(hashlib.sha256(payload).hexdigest(),pin['map_json_sha256'],mid)
            data=json.loads(payload)
            self.assertEqual(data['id'],mid)
            rel=data.get('layers',{}).get('ground',data['background'])
            self.assertEqual(rel,pin['background'],mid)
            b=(ROOT/rel).read_bytes()
            self.assertEqual(hashlib.sha256(b).hexdigest(),pin['sha256'],mid)
            self.assertTrue(b[:8]==b'\x89PNG\r\n\x1a\n',mid)
            self.assertGreater(len(b),200_000,mid)
        self.assertFalse(any('forest_outskirts' in str(p) for p in (ROOT/'data/maps').glob('*.json')))
    def test_every_portal_has_a_returnable_destination(self):
        data={mid:json.loads((ROOT/'data/maps'/f'{mid}.json').read_text('utf8')) for mid in EXPECTED}
        self.assertEqual(len(data['academy_hall']['exits']),5)
        for mid,m in data.items():
            for portal in m['exits']:
                self.assertIn(portal['target'],EXPECTED,(mid,portal))
                self.assertIn(portal.get('target_spawn','default'),data[portal['target']]['spawn_points'],(mid,portal))
                if mid not in ('academy_hall',):
                    self.assertEqual(portal['target'],'academy_hall' if mid!='academy_entrance' else 'academy_hall')
if __name__=='__main__':unittest.main()
