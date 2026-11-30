"""Test REAL bridge and chair implementation against JSON without SDL.

Re-evaluates the actual class method bodies under a minimal Rect stand-in,
not a duplicate manually coded obstacle builder. Full Pygame collisions and
browser interaction remain separately required SDL tests.
"""
from pathlib import Path
from types import SimpleNamespace
import ast, json, sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.chair_geometry import chair_walking_obstacles,chair_solid_rects
from systems.furniture_geometry import map_furniture_world_rects

class Rect:
    def __init__(self,*args):
        if len(args)==1: args=tuple(args[0])
        assert len(args)==4
        self.coords=tuple(args)
    def copy(self):return Rect(*self.coords)

pg=SimpleNamespace(Rect=Rect)

def get_method(path,classname,method):
    tree=ast.parse(path.read_text('utf8'))
    klass=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==classname)
    method_ast=next(n for n in klass.body if isinstance(n,ast.FunctionDef) and n.name==method)
    code=compile(ast.fix_missing_locations(ast.Module(body=[method_ast],type_ignores=[])),str(path),'exec')
    namespace={'pygame':pg,'chair_walking_obstacles':chair_walking_obstacles}
    exec(code,namespace)
    return namespace[method]

get_obstacles=get_method(ROOT/'systems/player_world_bridge.py','PlayerWorldBridge','get_obstacles')
chair_rects=get_method(ROOT/'systems/chair_system.py','ChairSystem','rects')

for name in ('academy_classroom','academy_library'):
    data=json.loads((ROOT/'data/maps'/f'{name}.json').read_text('utf8'))
    expected=[tuple(box) for c in data['chairs'] for box in chair_walking_obstacles(c)]
    # The player's actual get_obstacles uses this map manager and scene.
    holder=SimpleNamespace(scene=SimpleNamespace(map_data=data,
        map_manager=SimpleNamespace(get_collisions=lambda:data['collision_rects']+map_furniture_world_rects(data))))
    actual=get_obstacles(holder)
    assert [r.coords for r in actual]==[tuple(r) for r in data['collision_rects']+map_furniture_world_rects(data)]+expected,(name,'player ignores real segmented chair geometry')
    chairs=SimpleNamespace(placements=lambda map_data:map_data.get('chairs',[]))
    assert [r.coords for r in chair_rects(chairs,data)]==expected,(name,'chair system and player bridge disagree')
    assert len(expected)==3*len(data['chairs']) and all(len(chair_solid_rects(c))==2 for c in data['chairs']),(name,'missing chair segments')
    assert not any((c['x']+18,c['y']+60,58,34) in expected for c in data['chairs']),(name,'obsolete large collider')
    print('PASS actual runtime obstacle methods agree:',name,len(expected),'segmented chair parts')

assert len(json.loads((ROOT/'data/maps/academy_classroom.json').read_text())['npcs'])==3
teacher=next(n for n in json.loads((ROOT/'data/maps/academy_classroom.json').read_text())['npcs'] if n['id']=='oscar')
assert teacher['position']==[835,449],(teacher['position'],'teacher not at front of lectern')
print('PASS lecture teacher placed at lectern front on a grounded walkable gap')
