"""V987: source-art alpha separation, exact scene recomposition, precise foot colliders, 8px QA grid, route checks."""
from pathlib import Path
import sys,json,ast,numpy as np
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import all_world_rects,collision_cells,reachable_cells,path_to_radius,point_free,load_grid
from systems.furniture_geometry import baked_standalone_world_rects,furniture_world_rects
from systems.map_manager import MapManager
MAPS={p.stem:json.loads(p.read_text(encoding='utf8')) for p in (ROOT/'data/maps').glob('*.json')}
assert len(MAPS)==7
assets=0
for mid in ('academy_entrance','academy_hall'):
    m=MAPS[mid];baseline=np.array(Image.open(ROOT/'assets/maps/backup/v986'/f'{mid}.png').convert('RGBA'))
    now=Image.open(ROOT/m['background']).convert('RGBA')
    sprites=[f for f in m['furniture'] if f.get('render_over_baked_background')]
    assert len(sprites)==(3 if mid=='academy_entrance' else 2),(mid,len(sprites))
    for f in sprites:
        image=Image.open(ROOT/f['image']).convert('RGBA')
        assert image.size==(f['width'],f['height'])
        alpha=np.asarray(image.getchannel('A'))
        assert alpha.min()==0 and alpha.max()==255 and (alpha>0).sum()>500
        assert all((alpha[edge]==0).all() for edge in (0,-1))
        assert (alpha[:,0]==0).all() and (alpha[:,-1]==0).all()
        for x,y,w,h in f['collision_rects']:
            assert np.mean(alpha[y:y+h,x:x+w]>48)>.70,(f['id'],x,y,w,h)
        now.alpha_composite(image,(f['x'],f['y']))
        assets+=1
    assert np.array_equal(np.array(now),baseline),(mid,'original artwork not reconstructed pixel-exactly')
    assert len(baked_standalone_world_rects(m))==len(sprites)
entrance=MAPS['academy_entrance']
assert [515,523,74,111] not in entrance['baked_collision_rects']
assert [1128,523,74,111] not in entrance['baked_collision_rects']
boxes=all_world_rects(entrance)
assert not point_free(539,630,boxes) and point_free(486,630,boxes)
lib=MAPS['academy_library'];shelves=[f for f in lib['furniture'] if 'bookshelf' in f['image']]
assert len(shelves)==8
for f in shelves:
    assert f['collision_rects']==[[8,168,150,13],[6,181,19,12],[146,181,18,12]]
    im=np.asarray(Image.open(ROOT/f['image']).convert('RGBA').getchannel('A'))
    for x,y,w,h in f['collision_rects']:
        assert np.mean(im[y:y+h,x:x+w]>40)>.50
for m in MAPS.values():
    grid=collision_cells(m,8)
    path=ROOT/'data/collision_grids'/f"{m['id']}.json"
    data=json.loads(path.read_text(encoding='utf8'))
    assert data['cell_size']==8 and data['schema']=='V987_PRECISE_COLLISION_GRID'
    assert load_grid(m,path)==grid
    start=m['spawn_points']['default'];assert point_free(*start,all_world_rects(m))
    reached=reachable_cells(grid,*start,8)
    assert len(reached)/sum(map(sum,grid))>.98,m['id']
    for e in m.get('exits',[]):
        x,y,w,h=e['rect']
        assert path_to_radius(reached,(x+w/2,y+h/2),e.get('interaction_padding',76),8),(m['id'],e['id'])
    manager=MapManager(ROOT);manager.load_map(m['id'])
    static_and_furniture=manager.get_collisions()
    expected=list(m['collision_rects'])
    if m.get('background_baked_furniture'):
        expected += m.get('baked_collision_rects',[])+baked_standalone_world_rects(m)
    else:
        expected += [r for item in m.get('furniture',[]) for r in furniture_world_rects(item)]
    assert static_and_furniture==expected,m['id']
for p in ROOT.rglob('*.py'):
    if '__pycache__' not in p.parts:ast.parse(p.read_text(encoding='utf8'),filename=str(p))
print('PASS V9.8.7: 5 extracted RGBA sprites, zero-pixel backdrop change after recompositing, shelf silhouettes, collision-source bridge, 7 exact 8px grids, 7 connected route maps')
