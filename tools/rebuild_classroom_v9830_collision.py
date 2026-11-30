"""V9.8.30: independently measured segmented contact collision for the V9.8.29 room.

Uses the already-baked real room background and existing independent desk sprites.
Does not crop the room to create assets. Does not change the classroom's art or NPCs.
Collision data is still rectangular, now piecewise along perspective contact contours.
"""
from __future__ import annotations
from pathlib import Path
import json
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import save_grid

MAP=ROOT/'data/maps/academy_classroom.json'
GRID=ROOT/'data/collision_grids/academy_classroom.json'
m=json.loads(MAP.read_text(encoding='utf-8'))
assert m['background']=='assets/maps/classroom_v9829/classroom_with_bookshelves_baked_1672x941.png'
assert len(m['furniture'])==6 and len(m['chairs'])==12 and len(m['npcs'])==9
assert m['width']==1672 and m['height']==941

# Left-side wood / base contact areas, authored against the original 1672x941
# baked background. Top sections touch floor near their lower end; long lower
# shelving follows the narrowing side-wall projection in 8–84px tall strips.
left_upper=[
    [134,367,51,19],
    [128,386,58,27],
]
left_lower=[
    [65,410,95,36],
    [65,446,89,21],
    [65,467,87,84],
    [65,551,93,65],
    [65,616,84,16],
    [65,632,75,35],
    [65,667,65,31],
    [65,698,55,23],
    [65,721,40,24],
    [65,745,30,30],
    [65,775,14,21],
]
flip=lambda r:[m['width']-r[0]-r[2],r[1],r[2],r[3]]
segments=left_upper+left_lower+[flip(r) for r in left_upper+left_lower]

# Side walls and front/bottom entrance are genuine physical walls.
# The 2026-11-18 source background's back wall ends at ~y220, whereas
# old y275 created a wall across 55px of otherwise bare tiled floor.
room_shell=[
    [0,0,m['width'],220],
    [0,0,65,m['height']],
    [m['width']-65,0,65,m['height']],
    [0,907,735,34],
    [937,907,735,34],
]
assert m['collision_rects'][:5]==[[0,0,m['width'],275],[0,0,65,941],[1607,0,65,941],[0,907,735,34],[937,907,735,34]]
m['bookshelf_baked_colliders']=segments
m['collision_rects']=room_shell+segments

# Desk top has a solid continuous core; its overhanging edges taper with
# visible alpha and the leg blocks are individually smaller.  The long row
# old-only collision missed the real tabletop at local y48–60.
desk_parts=[
 [53,48,254,13],
 [46,61,268,13],
 [52,74,256,20],
 [55,94,31,33],
 [274,94,30,33],
]
for f in m['furniture']:
    assert f['id'].startswith('classroom_new_double_desk_')
    f['collision_rects']=[p[:] for p in desk_parts]
    f['collision_style']='V9830_tapered_solid_tabletop_and_actual_two_support_legs'

m['collision_calibration_version']='V9830_baked_bookshelf_segmented_floor_contacts_and_desks'
m['collision_stage']='V9830 exact-rect code/grid checks PASS; actual Pygame movement still NOT VERIFIED'
m['collision_metadata']['version']='V9830_BAKED_SHELF_CONTACT_REDESIGN'
m['collision_metadata']['furniture_source']='collision_rects[] for baked wall bookcases; furniture[].collision_rects for desks; chairs[] for seats'
m['collision_metadata']['collision_policy']='profiled bookshelf floor contacts, 5-piece desk top/legs, 24x18 player feet; no image bbox collision'
m['bookshelf_collision_annotation']='Baked background walls: 13 stepped rectangles per side (2 upper grounded parts + 11 lower wall-line parts); mirrored. Alpha transparency of bookshelf upper pixels impossible without separate independently authored foreground.'
m['precise_surface_footprints_v9830']=True
MAP.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
g=save_grid(m,GRID,cell=8)
print('Updated',MAP)
print('Bookcase segments',len(segments),'desk subrectangles',len(desk_parts),'grid fingerprint',g['source_sha256'])
