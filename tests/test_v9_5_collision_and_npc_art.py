"""V9.5: real furniture collision, clear corridors, independent NPC art."""
import json
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]

def blocked(rects,x,y,w=24,h=18):
    left,top,right,bottom=x-w/2,y-h/2,x+w/2,y+h/2
    return any(left<a+width and right>a and top<b+height and bottom>b
               for a,b,width,height in rects)

lib=json.loads((ROOT/'data/maps/academy_library.json').read_text(encoding='utf-8'))
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.furniture_geometry import map_furniture_world_rects
from systems.map_manager import MapManager
manager=MapManager(ROOT); manager.load_map('academy_library')
rects=manager.get_collisions()
assert rects==lib['collision_rects']+map_furniture_world_rects(lib)
assert len(lib['furniture'])>=10
for item in lib['furniture']:
    actual=[[item['x']+x,item['y']+y,w,h] for x,y,w,h in item['collision_rects']]
    assert all(r in rects for r in actual),item['id']
    if 'table' in item['id']:
        assert len(actual)>=6 and max(w for x,y,w,h in actual)<100,'should use small segmented boxes'
        assert blocked(rects,item['x']+item['width']//2,item['y']+36),('should block tabletop',item['id'])
for label,(x,y) in {'entrance spawn':(838,810),
                   'central corridor':(980,450),
                   'left side corridor':(195,635),
                   'right side corridor':(1460,630),
                   'door south aisle':(838,800)}.items():
    assert not blocked(rects,x,y),('must remain passable '+label,(x,y))

expected={'item_shop':{'erin':'npc_erin_wavy'},
          'academy_entrance':{'guard':'npc_guard_cap'},
          'academy_hall':{'rain':'npc_rain_tousled','mira':'npc_mira_teal_waves'}}
for room,ids in expected.items():
    data=json.loads((ROOT/'data/maps'/f'{room}.json').read_text(encoding='utf-8'))
    entities={x['id']:x for x in data['npcs']}
    for who,basename in ids.items():
        assert entities[who]['sprite']==basename
        assert entities[who]['hair_style']
        path=ROOT/'assets/characters/npcs'/f'{basename}.png'
        with Image.open(path) as im:
            assert im.mode=='RGBA' and im.size==(384,384)
            for j in range(4):
                assert im.crop((j*96,0,(j+1)*96,96)).getchannel('A').getbbox()
            for j in range(4):
                assert im.crop((0,j*96,96,(j+1)*96)).getchannel('A').getbbox()

# Leave the complete original cast / dialogue profiles intact.
all_npcs=[]
for path in (ROOT/'data/maps').glob('*.json'):
    data=json.loads(path.read_text(encoding='utf-8'))
    all_npcs.extend(data.get('npcs',[]))
assert len(all_npcs)==16
assert len({n['sprite'] for n in all_npcs})==16, 'all active NPCs must use unique artwork'
profiles=json.loads((ROOT/'data/npcs/dialogue_profiles.json').read_text(encoding='utf-8'))['profiles']
assert all(n.get('dialogue_profile',n['id']) in profiles for n in all_npcs)
print('PASS V9.5: solid shelves & desks, clear walkable aisles, 4 unique generated hair styles, all 16 NPC profiles retained')
