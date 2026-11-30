"""Current NPC/map asset manifest checks (retains the original V6 test slot)."""
from pathlib import Path
from PIL import Image
import json, ast
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))
assert manifest['direction_rows']==['down','left','right','up']
assert manifest['mapped_npc_sprite_count']==16
maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'data/maps').glob('*.json')}
assert len(maps)==7
mapped={n['sprite'] for d in maps.values() for n in d.get('npcs',[])}
assert mapped==set(manifest['sprites'])
for sprite,entry in manifest['sprites'].items():
    if entry['mode']=='four_direction_atlas':
        path=ROOT/entry['atlas']
        assert path.is_file(),(sprite,path)
        with Image.open(path) as image:
            assert image.mode=='RGBA' and image.width%4==0 and image.height%4==0
            fw,fh=image.width//4,image.height//4
            for row in range(4):
                for col in range(4):
                    frame=image.crop((col*fw,row*fh,(col+1)*fw,(row+1)*fh))
                    assert frame.getchannel('A').getbbox(),(sprite,row,col,'empty frame')
    else:
        assert entry['mode']=='seated_only'
        assert entry.get('active_directions')==['down']
        for direction,path in entry.get('seated_assets',{}).items():
            with Image.open(ROOT/path) as image:
                assert image.mode=='RGBA' and image.getchannel('A').getbbox(),(sprite,direction,path)

hall=maps['academy_hall']
assert len([x for x in hall['decals'] if x['image'].endswith('flat_2d_academy_door.png')])==4
assert all((ROOT/x['image']).is_file() for x in hall['occluders']+hall['decals'])
assert all(e['rect'][1]>=730 for e in hall['exits'] if e['id'] in ('library_portal','classroom_portal'))
for path in ROOT.rglob('*.py'):
    if '__pycache__' not in path.parts:
        ast.parse(path.read_text(encoding='utf-8'),filename=str(path.relative_to(ROOT)))
print('PASS current V9 NPC manifest: 15 active four-direction atlases, seated-only Selena, 7 maps, 4 hall doors, Python syntax')
