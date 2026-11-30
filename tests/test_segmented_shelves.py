"""V9.8.4: fine furniture footprints, organized library shelves and clear aisles."""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from systems.furniture_geometry import map_furniture_world_rects

def collision_at(rects,x,y,ww=24,hh=18):
    return any(x-ww/2<a+w and x+ww/2>a and y-hh/2<b+h and y+hh/2>b for a,b,w,h in rects)
count=0
for path in (ROOT/'data/maps').glob('*.json'):
    d=json.loads(path.read_text('utf8'))
    rects=d['collision_rects']+map_furniture_world_rects(d)
    meta=d.get('collision_metadata')
    if isinstance(meta,list): assert [x['rect'] for x in meta]==d['collision_rects']
    for x,y,w,h in rects:
        assert 0<=x<d['width'] and 0<=y<d['height'] and 0<w<=d['width']-x and 0<h<=d['height']-y
        count+=1
lib=json.loads((ROOT/'data/maps/academy_library.json').read_text('utf8'))
rects=lib['collision_rects']+map_furniture_world_rects(lib)
assert len([o for o in lib['furniture'] if 'reading_table' in o['id']])==2
assert len([o for o in lib['furniture'] if 'bookshelf' in o['image']])>=8
assert any(o['id']=='library_magic_orb' for o in lib['furniture'])
for name,(x,y) in {'side aisle':(180,580),'center aisle':(835,570),'exit approach':(836,800)}.items():
    assert not collision_at(rects,x,y),(name,x,y)
for obj in lib['furniture']:
    if obj['id'].startswith('library_reading_table'):
        assert len(obj['collision_rects'])>=6
        assert collision_at(rects,obj['x']+55,obj['y']+35),obj['id']
print(f'PASS V9.8.4: {count} world rectangles; 8+ library shelves, 2 reading tables, mixed seating and clear aisle checks')
