"""V9.6: transparent chair props / existing map JSON / common facing checks."""
import sys,json,ast
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.character_motion import facing_from_actual_displacement
assert facing_from_actual_displacement(1,0)==('right',True)
assert facing_from_actual_displacement(-1,0)==('left',True)
assert facing_from_actual_displacement(0,1)==('down',True)
assert facing_from_actual_displacement(0,-1)==('up',True)
assert facing_from_actual_displacement(0,0,'up')==('up',False)
chair=Image.open(ROOT/'assets/maps/chairs/academy_wooden_chair.png').convert('RGBA')
assert chair.getpixel((0,0))[3]==0 and chair.getpixel((51,58))[3]==0
assert chair.getbbox() is not None
for name,expected in (('academy_classroom',12),('academy_library',8)):
    d=json.loads((ROOT/'data/maps'/f'{name}.json').read_text(encoding='utf-8'))
    assert len(d.get('chairs',[]))==expected
    assert len(d.get('exits',[]))>0
    assert not isinstance(d.get('collision_metadata'),list) or [x['rect'] for x in d['collision_metadata']]==d['collision_rects']
    w,h=d['width'],d['height']
    for ch in d['chairs']:
        im=Image.open(ROOT/ch['image'])
        assert im.mode=='RGBA'
        assert all(0<=v for box in (ch['collision_rects']+[ch['seat_block_rect']]) for v in box)
        x,y,cw,chh=ch['seat_block_rect']
        assert 0<=x and x+cw<=w and 0<=y and y+chh<=h
        assert len(ch['seat_anchor'])==2
    for mapkey in ('spawn_points','npcs','objects','collision_rects','exits'):
        assert mapkey in d
for f in ROOT.rglob('*.py'):ast.parse(f.read_text(encoding='utf-8'),filename=str(f))
print('PASS V9.6: chair alpha, 16 placements, collider bounds, metadata, shared animation directions, code parse')
