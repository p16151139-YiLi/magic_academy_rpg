"""Run V9.8.30 geometry, image, movement-footprint, interaction and grid checks without SDL."""
from pathlib import Path
import json, sys, zipfile
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import all_world_rects,load_grid,reachable_cells,path_to_radius,point_free
from systems.furniture_geometry import map_furniture_world_rects
m=json.loads((ROOT/'data/maps/academy_classroom.json').read_text('utf8'))
boxes=all_world_rects(m)
shelves=m['bookshelf_baked_colliders']
assert len(shelves)==26,len(shelves)
assert m['collision_rects'][5:]==shelves
assert all(0<=x<m['width'] and 0<=y<m['height'] and w>0 and h>0 and x+w<=m['width'] and y+h<=m['height'] for x,y,w,h in boxes)
assert m['background']==m['layers']['ground']
assert Image.open(ROOT/m['background']).size==(1672,941)
assert all([m['width']-x-w,y,w,h] in shelves for x,y,w,h in shelves)
assert len(m['furniture'])==6 and len(m['chairs'])==12 and len(m['npcs'])==9
assert sum(bool(c.get('occupied_by')) for c in m['chairs'])==8

# RGB only provides an appearance sanity check on the baked scene; it is not
# a segmentation mask and therefore cannot prove the precise 3D ground footprint.
im=Image.open(ROOT/m['background']).convert('RGB')
wood_sample=[]
for x,y,w,h in shelves:
    samples=[im.getpixel((xx,yy)) for yy in range(y,y+h) for xx in range(x,x+w)]
    apparent=sum((r>g*1.15 and g>b*1.06 and r>83 and b<147) or (r<100 and g<75 and b<90) for r,g,b in samples)/len(samples)
    wood_sample.append(apparent)
assert min(wood_sample)>.57,('Shelf collider floats over non-wood ground',min(wood_sample))

# Each desk body/leg is in non-transparent pixels of the independent sprite.
for desk in m['furniture']:
    a=Image.open(ROOT/desk['image']).convert('RGBA').resize((desk['width'],desk['height']),Image.Resampling.NEAREST).getchannel('A')
    assert len(desk['collision_rects'])==5
    for rx,ry,rw,rh in desk['collision_rects']:
        pix=list(a.crop((rx,ry,rx+rw,ry+rh)).getdata())
        assert sum(k>=128 for k in pix)/len(pix)>.89,(desk['id'],[rx,ry,rw,rh])

# No furniture obstacles can overlap wall bookshelf contacts.
def overlaps(a,b):
    x,y,w,h=a;X,Y,W,H=b
    return x<X+W and X<x+w and y<Y+H and Y<y+h
assert not any(overlaps(a,b) for a in shelves for b in map_furniture_world_rects(m))

# Footprint-specific free and solid samples, as opposed to testing drawing bbox.
samples={
 'upper_bookcase_bottom_is_solid':((157,392),False),
 'lower_bookcase_lower_contact_is_solid':((83,758),False),
 'left_clear_tiles_no_early_air_wall':((209,345),True),
 'left_lower_shelf_tapers_towards_door':((170,748),True),
 'right_lower_shelf_tapers_towards_door':((1502,748),True),
 'teacher_floor_is_clear':((836,335),True),
 'main_carpet_aisle_clear':((836,570),True),
 'left_desk_top_body_blocks_passage':((530,410),False),
 'left_desk_support_blocks_passage':((425,463),False),
 'left_desk_outside_edge_is_clear':((383,410),True),
 'front_row_to_second_row_gap_clear':((536,531),True),
 'between_left_wall_and_desks_walkable':((280,510),True),
 'between_right_wall_and_desks_walkable':((1401,510),True),
 'spawn_clear':(tuple(m['spawn_points']['default']),True),
}
for key,(pt,expected) in samples.items():
    actual=point_free(*pt,boxes)
    assert actual==expected,(key,pt,actual,expected)

# Same source and same 24x18 footprint used by the runtime wall/furniture/chair bridge.
grid=load_grid(m,ROOT/'data/collision_grids/academy_classroom.json')
reach=reachable_cells(grid,*m['spawn_points']['default'],8)
assert reach
for npc in m['npcs']:
    assert path_to_radius(reach,npc['position'],npc['interaction_radius']-15,8),npc['id']
assert path_to_radius(reach,[836,922],75,8)
# Foot-grid intersections along the broad routes must connect without holes.
for pt in [(836,570),(536,531),(280,510),(1401,510)]:
    assert path_to_radius(reach,pt,12,8),pt

# Confirm game runtime maps exactly to the same solids via source contract.
src=(ROOT/'systems/map_manager.py').read_text('utf8')
assert 'return list(self.current_map["collision_rects"]) + furniture' in src
assert 'get_collisions()' in (ROOT/'systems/player_world_bridge.py').read_text('utf8')

print('PASS V9830')
print('Bookshelf rects',len(shelves),'(13 mirrored each side)')
print('Desk parts',sum(len(d['collision_rects']) for d in m['furniture']),'(5 per table)')
print('Picture wood-sample minimum',round(min(wood_sample),3))
print('NPC/exit accessible',len(m['npcs'])+len(m['exits']),'of',len(m['npcs'])+len(m['exits']))
print('Footprint free/solid examples',len(samples),'of',len(samples))
print('Reachable 8px cells',len(reach),'of',sum(sum(row) for row in grid),'clear')
print('PENDING: in-engine Pygame movement/occlusion runtime; bookshelf itself is baked in background')
