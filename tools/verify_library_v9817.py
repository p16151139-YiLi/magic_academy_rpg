"""Validate V9.8.17 approved seated NPC integration without pygame."""
import json, hashlib
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
m=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf-8'))['sprites']
j=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf-8'))
assert j['collision_grid_pending_review'] is True
assert not j.get('background_baked_furniture',False)
chairs={c['id']:c for c in j['chairs']}
npcs={n['id']:n for n in j['npcs']}
for name in ['selena','nina']:
    n=npcs[name]
    c=chairs[n['seat_id']]
    assert c['occupied_by']==name and c['seat_anchor']==n['position'] and c['facing']==n['facing']=='down'
    p=ROOT/m['npc_'+name]['seated_assets']['down']
    assert p.exists(),p
    with Image.open(p) as im:
        assert im.mode=='RGBA' and im.height==94
        assert im.getchannel('A').getextrema()==(0,255)
    assert n['interaction_radius']>0 and n['dialogue']
assert len([n for n in npcs.values() if n.get('pose')=='stand'])>=2
for f in j['furniture']:
    assert (ROOT/f['image']).is_file(),f['id']
print('PASS: independent approved NPC assets, exact 94px height, chairs, dialogue and unchanged provisional collision status')
