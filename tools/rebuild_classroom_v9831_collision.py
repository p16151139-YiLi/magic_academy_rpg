"""V9.8.31: revised baked rear bookshelves and complete independent desk contact.

All contact data is authored against the actual 1672x941 background and the
independently generated 360x144 desk PNG; no assets cut from a full scene.
"""
from pathlib import Path
import json,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.collision_grid import save_grid
p=ROOT/'data/maps/academy_classroom.json'
m=json.loads(p.read_text('utf-8'))
assert m['background']=='assets/maps/classroom_v9829/classroom_with_bookshelves_baked_1672x941.png'
assert m['width']==1672 and m['height']==941 and len(m['furniture'])==6
# Back/rear wall shelves on the left: narrow strips following the diagonal
# lower wood/contact edge as it approaches the front of the scene.
# This is not the tall image's bounding box or an opaque wall around the books.
rear_left=[
 [184,223,25,18], [181,241,28,18], [178,259,29,18],
 [176,277,27,18], [171,295,29,18], [165,313,37,18],
 [158,331,46,18], [151,349,45,18], [139,367,52,18],
 [131,385,56,18], [126,403,55,12],
]
# Nearer long shelf: graded base width as the wall projects toward entrance.
front_left=[
 [65,410,95,36],[65,446,89,21],[65,467,87,84],
 [65,551,93,65],[65,616,84,16],[65,632,75,35],
 [65,667,65,31],[65,698,55,23],[65,721,40,24],
 [65,745,30,30],[65,775,14,21],
]
mirror=lambda r:[m['width']-r[0]-r[2],r[1],r[2],r[3]]
left=rear_left+front_left
right=[mirror(r) for r in left]
assert len(left)==22 and len(right)==22
m['collision_rects']=m['collision_rects'][:5]+left+right
m['bookshelf_baked_colliders']=left+right
m['rear_bookcase_baked_contact_left']=rear_left
m['rear_bookcase_baked_contact_right']=[mirror(r) for r in rear_left]
m['front_bookcase_baked_contact_left']=front_left
m['front_bookcase_baked_contact_right']=[mirror(r) for r in front_left]
# True visible desk tabletop starts near local y=20 (not y=48).  Nine
# stepped rectangles cover the *physical* rear/top, front apron and legs,
# avoiding empty pixels outside the table and open space between its legs.
parts=[
 [68,20,224,5], [60,25,240,10], [56,35,248,11],
 [52,46,256,12], [48,58,264,13], [49,71,262,6],
 [54,77,252,15], [58,92,29,35], [274,92,29,35],
]
for f in m['furniture']:
 assert f['id'].startswith('classroom_new_double_desk_') and (f['width'],f['height'])==(360,144)
 f['collision_rects']=[r[:] for r in parts]
 f['collision_style']='V9831_full_tabletop_stair_step_body_and_two_contact_legs'
assert len(m['chairs'])==12 and len(m['npcs'])==9
m['collision_calibration_version']='V9831_rear_wall_bookshelves_and_full_tabletop'
m['collision_stage']='V9831 geometry/route tests; Pygame movement NOT VERIFIED'
m['collision_metadata']['version']='V9831_REAR_BOOKCASES_AND_DESK_CONTACTS'
m['collision_metadata']['collision_policy']='22 anchored staircase rectangles per wall (11 rear + 11 near), 9 tapered rectangles per tabletop/leg, foot box 24x18; no PNG bounding boxes'
m['bookshelf_collision_annotation']='44 baked shelf contact strips, mirrored: each rear-wall bookshelf has 11 narrow diagonal contact bands (y223..415); each nearer long shelf has 11. No upper visual art as entire collision.'
m['precise_surface_footprints_v9831']=True
p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
grid=save_grid(m,ROOT/'data/collision_grids/academy_classroom.json',cell=8)
print('V9831 bookshelf rectangles',len(left)+len(right),'desktop/leg rectangles',len(parts)*6,'fingerprint',grid['source_sha256'])
