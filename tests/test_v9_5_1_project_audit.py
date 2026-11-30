"""V9.5.1 project-wide data, NPC art, collision and portal reachability audit.
Pure Python + Pillow; runs before optional SDL runtime tests.
"""
import json
import sys
from pathlib import Path
from collections import deque
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
MAPS=ROOT/'data/maps'
STEP=16
DATA={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in MAPS.glob('*.json')}
assert len(DATA)==7, 'Expected the original seven maps'

sprites={}
npc_keys=set()
SPRITE_MANIFEST=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
for map_id,data in DATA.items():
    assert data.get('id')==map_id
    w,h=int(data['width']),int(data['height'])
    assert w>0 and h>0
    for path in ([data.get('background')] if data.get('background') else []) + [
        item.get('image') for kind in ('occluders','decals') for item in data.get(kind,[])]:
        if path:
            if not (ROOT/path).is_file():
                # The forest map has always been an intentional placeholder;
                # MapRenderer supplies its original checker-floor fallback.
                assert map_id=='forest_outskirts' and path==data.get('background'), f'{map_id} missing art: {path}'
    for value in data.get('layers',{}).values():
        if value:
            assert (ROOT/value).is_file(), f'{map_id} missing layer: {value}'
    coll=[tuple(r) for r in data.get('collision_rects',[])]
    assert all(len(r)==4 and r[2]>0 and r[3]>0 for r in coll)
    for npc in data.get('npcs',[]):
        npc_keys.add(npc['id'])
        px,py=npc['position']
        assert 0<=px<w and 0<=py<h, f'NPC outside map: {map_id}/{npc["id"]}'
        name=npc['sprite']
        entry=SPRITE_MANIFEST[name]
        if entry['mode']=='four_direction_atlas':
            fn=ROOT/entry['atlas']
            assert fn.is_file(), f'Missing NPC atlas: {name}'
            if name not in sprites:
                with Image.open(fn) as image:
                    assert image.width%4==0 and image.height%4==0
                    assert image.width>=128 and image.height>=128
                    sprites[name]=image.size
        else:
            assert entry['mode']=='seated_only' and data['npcs']
            assert npc.get('pose')=='sit'
            for rel in entry.get('seated_assets',{}).values(): assert (ROOT/rel).is_file(),(name,rel)
    for e in data.get('exits',[]):
        assert e['target'] in DATA, f'{map_id}: exit {e["id"]} target missing'
        assert len(e['rect'])==4
        target_spawn=e.get('target_spawn','default')
        assert target_spawn in DATA[e['target']].get('spawn_points',{}), f'{map_id}: missing destination spawn'

    # 24x18-foot collider, identical to PlayerController; grid is for
    # connectivity only and does not replace the game's collision rectangles.
    def clear(node):
        x,y=(node[0]+.5)*STEP,(node[1]+.5)*STEP
        left,right,top,bottom=x-12,x+12,y-9,y+9
        if left<0 or top<0 or right>w or bottom>h:return False
        return not any(left<a+c and right>a and top<b+d and bottom>b
                       for a,b,c,d in coll)

    def near(position,rad=150):
        px,py=position
        nodes=[]
        for xx in range(max(0,int((px-rad)//STEP)),min(int(w//STEP),int((px+rad)//STEP))+1):
            for yy in range(max(0,int((py-rad)//STEP)),min(int(h//STEP),int((py+rad)//STEP))+1):
                node=(xx,yy)
                if clear(node):nodes.append(node)
        return min(nodes,key=lambda t:((t[0]+.5)*STEP-px)**2+((t[1]+.5)*STEP-py)**2) if nodes else None

    start=near(data['spawn_points']['default'])
    assert start, f'{map_id}: blocked/default spawn'
    queue=deque([start]);seen={start}
    while queue:
        x,y=queue.popleft()
        for node in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if node not in seen and clear(node):
                seen.add(node);queue.append(node)
    for ex in data.get('exits',[]):
        x,y,ww,hh=ex.get('approach_rect',ex['rect'])
        close=near((x+ww/2,y+hh/2))
        assert close in seen, f'{map_id}: blocked path to {ex["id"]}'
    print(f'PASS {map_id}: {len(data.get("npcs",[]))} NPC, {len(coll)} solid rectangles, {len(seen)} walkable cells, exits connected')

assert len(npc_keys)==16,f'Original 16 NPC identity entries changed: {len(npc_keys)}'
assert (ROOT/'data/ui/controls.json').is_file()
assert len(sprites)==15
assert len(SPRITE_MANIFEST)==16
print(f'PASS V9.5.1 audit: {len(DATA)} maps, {len(npc_keys)} NPCs, {len(sprites)} active atlases + 1 seated-only NPC, all default-to-exit passages connected')
