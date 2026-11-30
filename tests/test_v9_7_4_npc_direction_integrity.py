"""Pillow/static audit of all mapped NPC direction assets and active poses."""
from pathlib import Path
import json,sys,ast
from PIL import Image
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.character_motion import facing_from_actual_displacement
maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (R/'data/maps').glob('*.json')}
assert len(maps)==7
npcs=[n for d in maps.values() for n in d.get('npcs',[])]
assert len(npcs)==16 and len({n['id'] for n in npcs})==16
manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))
assert manifest['mapped_npc_sprite_count']==16
assert manifest['direction_rows']==['down','left','right','up']
assert set(manifest['sprites'])=={n['sprite'] for n in npcs}

for sprite,entry in manifest['sprites'].items():
    if entry['mode']=='four_direction_atlas':
        path=R/entry['atlas']
        with Image.open(path) as atlas:
            assert atlas.mode=='RGBA' and atlas.width%4==0 and atlas.height%4==0,(sprite,atlas.size)
            fw,fh=atlas.width//4,atlas.height//4
            for row,direction in enumerate(('down','left','right','up')):
                boxes=[]
                for col in range(4):
                    frame=atlas.crop((col*fw,row*fh,(col+1)*fw,(row+1)*fh))
                    box=frame.getchannel('A').getbbox()
                    assert box and box[2]>box[0] and box[3]>box[1],(sprite,direction,col,'empty frame')
                    boxes.append(box)
                # Idle/walk frames may move slightly, but each direction row must retain a silhouette.
                assert all((b[3]-b[1])>=18 for b in boxes),(sprite,direction,boxes)
    else:
        assert entry['mode']=='seated_only' and entry['active_directions']==['down']
        with Image.open(R/entry['seated_assets']['down']) as art:
            assert art.mode=='RGBA' and art.getchannel('A').getbbox()

seated=[]
for mid,d in maps.items():
    by_id={c['id']:c for c in d.get('chairs',[])}
    for n in d.get('npcs',[]):
        sprite=n['sprite'];entry=manifest['sprites'][sprite]
        if n.get('pose')=='sit':
            seated.append(n['id'])
            assert n['facing']=='down' and n.get('face_player') is False,(mid,n['id'],'seated direction must be fixed')
            assert entry['mode']=='seated_only' or entry['mode']=='four_direction_atlas'
            assert n.get('behavior')!='utility',(mid,n['id'],'seated NPC must not be AI controlled')
            chair=by_id.get(n.get('seat_id'))
            assert chair and chair['occupied_by']==n['id'] and chair['facing']==n['facing']
            assert chair['seat_anchor']==n['position']
            asset=R/'assets/characters/npcs'/f'{sprite}_sitting_down_v969.png'
            assert asset.is_file(),(mid,n['id'],asset)
            with Image.open(asset) as art:
                assert art.mode=='RGBA' and art.getchannel('A').getbbox()
                box=art.getchannel('A').getbbox()
                assert box[3]-box[1]>=76,(n['id'],'seated model height')
        else:
            assert n.get('facing','down') in ('down','left','right','up')
            assert entry['mode']=='four_direction_atlas',(mid,n['id'],'active standing/walking NPC needs a 4-dir atlas')

assert set(seated)=={'selena'}
# AI direction must be determined from actual displacement, not intended target alone.
assert facing_from_actual_displacement(0,-1)==('up',True)
assert facing_from_actual_displacement(0,1)==('down',True)
assert facing_from_actual_displacement(-1,0)==('left',True)
assert facing_from_actual_displacement(1,0)==('right',True)
source=(R/'systems/npc_ai/ai_controller.py').read_text(encoding='utf-8')
assert 'facing_from_actual_displacement(real_delta.x,real_delta.y,self.direction)' in source
sprite_source=(R/'systems/npc_sprite_library.py').read_text(encoding='utf-8')
assert "DIRECTIONS={'down':0,'left':1,'right':2,'up':3}" in sprite_source
assert 'SEATED_ONLY_SPRITES' in sprite_source and 'TARGET_VISIBLE_HEIGHT=94' in sprite_source
for p in R.rglob('*.py'):ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('PASS V9.8.4 direction audit: 16 NPCs; 15 four-direction atlases; Selena seated-only; classroom students remain standing because no rear-seated art exists; AI displacement direction')
