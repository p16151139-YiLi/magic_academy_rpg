"""V9.8.32: amend visible left/right bookshelf side edges in actual loaded map.

All coordinates are in original 1672x941 classroom background space, not
in a resized QA picture. No image extraction, asset change, or scene edit.
"""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import save_grid
p=ROOT/'data/maps/academy_classroom.json'
m=json.loads(p.read_text('utf8'))
assert m['collision_calibration_version']=='V9831_rear_wall_bookshelves_and_full_tabletop'
assert m['background']=='assets/maps/classroom_v9829/classroom_with_bookshelves_baked_1672x941.png'
assert len(m['furniture'])==6 and len(m['chairs'])==12 and len(m['npcs'])==9
# Follow the actual inward-facing wooden shelf side: previously the rectangles
# stopped 10-35px short of the visible diagonal wooden edge (both walls).
# Keep inner/back edge unchanged, extend only as far as brown/gold solid wood.
# Edges are symmetric on the baked classroom background.
rear_left=[
 [184,223,59,18], [181,241,64,18], [178,259,61,18],
 [176,277,56,18], [171,295,55,18], [165,313,54,18],
 [158,331,55,18], [151,349,53,18], [139,367,58,18],
 [131,385,58,18], [126,403,56,12],
]
# The nearer shelf base gets a short angular cap (x~177 at y~415), and a
# real wooden foot continuing to y~807. Its remaining profile is preserved.
# Splitting the long y410..446 band prevents a rectangular air-wall in the
# upper corner where the angled shelf withdraws toward the wall.
front_left=[
 [65,410,113,12], [65,422,101,10], [65,432,90,14],
 [65,446,89,21], [65,467,87,84], [65,551,93,65],
 [65,616,84,16], [65,632,75,35], [65,667,65,31],
 [65,698,55,23], [65,721,40,24], [65,745,30,30],
 [65,775,14,21], [65,796,8,12],
]
mir=lambda r:[m['width']-r[0]-r[2],r[1],r[2],r[3]]
left=rear_left+front_left
right=[mir(r) for r in left]
assert len(rear_left)==11 and len(front_left)==14
assert len(left)==25 and len(right)==25
# Single collision source for the game and saved occupancy grid.
m['collision_rects']=m['collision_rects'][:5]+left+right
m['bookshelf_baked_colliders']=left+right
m['rear_bookcase_baked_contact_left']=rear_left
m['rear_bookcase_baked_contact_right']=[mir(r) for r in rear_left]
m['front_bookcase_baked_contact_left']=front_left
m['front_bookcase_baked_contact_right']=[mir(r) for r in front_left]
m['bookshelf_side_edges_v9832']={
 'rear_left_inward':[r[:] for r in rear_left],
 'rear_right_inward':[mir(r) for r in rear_left],
 'front_left_wall_foot':[r[:] for r in front_left[:3]]+[front_left[-1][:]],
 'front_right_wall_foot':[mir(r) for r in front_left[:3]]+[mir(front_left[-1])],
 'coordinate_system':'original background pixel positions 1672x941; left-right mirror',
 'note':'continuous solid footprint including both visible wooden side edges, not top-of-image bounds',
}
# Preserve desk colliders (9 segmented parts/desk), seats, NPCs, doors and layout.
assert all(len(f['collision_rects'])==9 for f in m['furniture'])
m['collision_calibration_version']='V9832_bookshelf_outer_edges_and_desk_verified'
m['collision_stage']='V9832 integrated map collision and route/visual QA; Pygame movement NOT VERIFIED'
m['collision_metadata']['version']='V9832_REAL_BACKGROUND_TWO_OUTER_BOOKCASE_EDGES'
m['collision_metadata']['collision_policy']='25 contiguous bookcase-footprint strips/side (rear 11, near 14 with corner and bottom foot), mirrored; 9 desk contact parts; player feet 24x18'
m['bookshelf_collision_annotation']='V9832: 50 symmetric bookshelf contact bands, including both rear inward-facing diagonal wooden sides and near wooden corner/base feet. Desk colliders retained from V9831.'
m['precise_surface_footprints_v9832']=True
p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
grid=save_grid(m,ROOT/'data/collision_grids/academy_classroom.json',cell=8)
print('V9.8.32 saved game map and collision grid',len(left)+len(right),'bookcase rectangles; SHA256',grid['source_sha256'])
