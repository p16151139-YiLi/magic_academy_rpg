"""No-SDL validation of actual V9.8.25 classroom resources and walking reachability."""
from pathlib import Path
from PIL import Image
import json,sys
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.collision_grid import load_grid,collision_cells,reachable_cells
m=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf8'))
a=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert 'classroom_v9825' in m['background'] and 'academy_classroom_modular' not in m['background']
assert (ROOT/m['background']).exists() and Image.open(ROOT/m['background']).size==(m['width'],m['height'])
assert len(m['furniture'])==6 and all('classroom_v9825' in x['image'] for x in m['furniture'])
assert len(m['chairs'])==12 and {(x['width'],x['height']) for x in m['chairs']}=={(61,68)}
assert all('classroom_v9825' in x['image'] and (ROOT/x['image']).is_file() for x in m['chairs'])
occupied=[x for x in m['chairs'] if x.get('occupied_by')]
assert len(occupied)==8 and len({x['occupied_by'] for x in occupied})==8 and len(m['chairs'])-len(occupied)==4
for ch in occupied:
 npc=next(n for n in m['npcs'] if n['id']==ch['occupied_by'])
 assert npc['seat_id']==ch['id'] and npc['position']==ch['seat_anchor'] and npc['facing']==ch['facing']=='up'
 assert npc.get('sprite_scale')==0.75 and not ch.get('occupied_embedded_art')
 path=ROOT/a[npc['sprite']]['seated_assets']['up'];assert path.exists() and Image.open(path).mode=='RGBA'
g=load_grid(m,ROOT/'data/collision_grids/academy_classroom.json')
assert g==collision_cells(m,8)
reached=reachable_cells(g,*m['spawn_points']['default'],8)
assert reached and len(reached)/max(1,sum(map(sum,g)))>.99
for n in m['npcs']:
 x,y=n['position'];r=int(n.get('interaction_radius',140))-15
 assert any((i*8+4-x)**2+(j*8+4-y)**2<=r*r for i,j in reached),n['id']
assert any((i*8+4-836)**2+(j*8+4-920)**2<=120**2 for i,j in reached)
print('PASS: new background loaded, 6 new desks, 12 uniform chairs, 8 separately-generated seated NPCs + 4 empty seats, synced seats and interactions, routes to teacher/8 NPCs/exit')
print('NOTICE: SDL/Pygame LIVE gameplay was not tested in this environment.')
