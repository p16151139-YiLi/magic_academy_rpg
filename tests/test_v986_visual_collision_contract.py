"""V986 regression: identity, asset boundaries, seven-map path/seat/geometry contract."""
from pathlib import Path
from PIL import Image
import sys,json,hashlib,ast
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import (collision_cells,load_grid,all_world_rects,
    reachable_cells,path_to_radius,point_free)
P=lambda p:json.loads((ROOT/p).read_text(encoding='utf-8'))
maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'data/maps').glob('*.json')}
assets=P('data/npcs/sprite_direction_manifest.json')['sprites']
profiles=P('data/npcs/dialogue_profiles.json')['profiles']
assert len(maps)==7
actors=[(mid,n) for mid,m in maps.items() for n in m['npcs']]
assert len(actors)==24 and len({n['id'] for _,n in actors})==24
assert set(profiles)=={n['id'] for _,n in actors}
assert sum(n.get('pose')=='sit' for mid,n in actors if mid=='academy_classroom')==8
assert sum(n.get('pose')=='sit' for mid,n in actors if mid=='academy_library')==2
assert sum(n.get('pose')=='sit' for mid,n in actors if mid=='academy_hall')==2
player=Image.open(ROOT/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA').crop((0,0,64,64)).tobytes()
seen=set()
for name,item in assets.items():
    if item['mode']=='four_direction_atlas':
        atlas=Image.open(ROOT/item['atlas']).convert('RGBA')
        assert atlas.size==(256,256),(name,atlas.size)
        h=hashlib.sha256(atlas.tobytes()).hexdigest()
        assert h not in seen,(name,'identical to another NPC')
        seen.add(h)
        assert atlas.crop((0,0,64,64)).tobytes()!=player,(name,'copied player')
        for row in range(4):
            for col in range(4):
                fr=atlas.crop((col*64,row*64,(col+1)*64,(row+1)*64))
                assert fr.getchannel('A').getbbox(),(name,row,col)
    for direction,path in item.get('seated_assets',{}).items():
        img=Image.open(ROOT/path).convert('RGBA')
        b=img.getchannel('A').getbbox()
        assert b and min(b[0],b[1],img.width-b[2],img.height-b[3])>=4,(name,path,'truncated/edge pixels')
        assert img.getpixel((0,0))[3]==0
        assert path!=item.get('atlas',''),name

# Bookshelves share *one actual source sprite*, not a collage of conflicting art styles.
library=maps['academy_library']
shelves=[f for f in library['furniture'] if 'bookshelf' in f['image']]
assert len(shelves)==8
assert {f['image'] for f in shelves}=={'assets/maps/furniture/academy_bookshelf_variant_b.png'}
for i,a in enumerate(shelves):
    for b in shelves[i+1:]:
        ix=min(a['x']+a['width'],b['x']+b['width'])-max(a['x'],b['x'])
        iy=min(a['y']+a['height'],b['y']+b['height'])-max(a['y'],b['y'])
        assert ix<=0 or iy<=0,('overlapping bookcase footprints',a['id'],b['id'])

for mid,m in maps.items():
    grid=collision_cells(m,8)
    assert grid==load_grid(m,ROOT/'data/collision_grids'/f'{mid}.json')
    spawn=m['spawn_points']['default']
    assert point_free(*spawn,all_world_rects(m)),('blocked spawn',mid,spawn)
    reached=reachable_cells(grid,*spawn,8)
    assert len(reached)/sum(map(sum,grid))>0.96,('disconnected map',mid)
    for exit in m['exits']:
        x,y,w,h=exit['rect']
        assert path_to_radius(reached,(x+w/2,y+h/2),exit.get('interaction_padding',76),8),('unreachable exit',mid,exit['id'])
    chairs={c['id']:c for c in m.get('chairs',[])}
    for n in m['npcs']:
        assert n['sprite'] in assets,n['id']
        prof=profiles[n['id']]
        assert n['dialogue_profile']==n['id'] and n['dialogue'][0]==prof['greeting']
        assert n.get('activity','idle') in prof['activity'] if n.get('behavior')!='utility' else len(prof['activity'])>=3
        assert path_to_radius(reached,n['position'],n.get('interaction_radius',118),8),('unreachable NPC',mid,n['id'])
        if n.get('pose')=='sit':
            c=chairs[n['seat_id']]
            assert c['occupied_by']==n['id'] and c['facing']==n['facing']
            assert c['seat_anchor']==n['position']
            assert n['behavior']!='utility'
            if mid=='academy_library':
                assert c['occupied_embedded_art'] is False and not c.get('virtual_seat')
            elif mid=='academy_classroom':
                assert c['occupied_embedded_art'] is True
            elif mid=='academy_hall':
                assert c['virtual_seat'] is True and len(c['collision_rects'])==0
        else:
            assert point_free(*n['position'],all_world_rects(m)),('standing NPC inside collider',mid,n['id'])
        if n.get('behavior')=='utility':
            area=n['area'];x,y=n['position'];assert area[0]<=x<=area[2] and area[1]<=y<=area[3]

for mid in ('academy_entrance','academy_hall','weapon_shop'):
    assert maps[mid]['background_baked_furniture'],mid
    # Painted maps have separate authored colliders, not invisible modular prop footprints.
    assert 'baked_collision_rects' in maps[mid],mid
for mid in ('academy_classroom','academy_library','item_shop'):
    assert not maps[mid].get('background_baked_furniture',False)
for p in ROOT.rglob('*.py'):
    if '__pycache__' not in p.parts:ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('PASS V9.8.7 visual/collision: 24 unique NPCs, 12 seat contracts, alpha margins, 8 matching bookshelves, exact 8px grid, accessible 7 maps')
