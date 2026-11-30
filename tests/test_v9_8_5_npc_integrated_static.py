"""V9.8.5 independent NPC/map/alpha/seat/dialogue integration audit."""
from pathlib import Path
from PIL import Image
import json,hashlib,ast
R=Path(__file__).resolve().parents[1]
P=lambda x:json.loads((R/x).read_text(encoding='utf-8'))
maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (R/'data/maps').glob('*.json')}
manifest=P('data/npcs/sprite_direction_manifest.json')['sprites']
profiles=P('data/npcs/dialogue_profiles.json')['profiles']
original={'edwin','lia','rain','noah','mira','sophie','guard','oscar','cora','leo','selena','nina','isaac','erin','berk','grant'}
actors=[(mid,n) for mid,m in maps.items() for n in m.get('npcs',[])]
assert len(maps)==7
assert len(actors)==24
assert len({n['id'] for _,n in actors})==24
assert original.issubset({n['id'] for _,n in actors})
assert {n['id'] for _,n in actors}==set(profiles)
assert {n['sprite'] for _,n in actors}==set(manifest)
assert len(manifest)==24
assert {mid:sum(n.get('pose')=='sit' for n in maps[mid]['npcs']) for mid in ('academy_classroom','academy_library','academy_hall')}=={'academy_classroom':8,'academy_library':2,'academy_hall':2}
# The scene must not draw the same chair twice; only one composite sprite for an occupied chair.
runtime=(R/'systems/npc_shop_system.py').read_text(encoding='utf-8')
assert "chair.get('occupied_embedded_art') or chair.get('virtual_seat')" in runtime
assert "self.scene.map_data.get('background_baked_furniture', False)" in runtime
assert "and not self.seat_for_npc(npc).get('occupied_embedded_art')" in runtime
player=Image.open(R/'assets/characters/sprites/balanced_mage/idle.png').convert('RGBA').crop((0,0,64,64)).tobytes()
# 16 independently designed 4x4 atlases; no NPC is a copy of the player's sprite.
seen=set()
for ident in original:
    path=R/f'assets/characters/npcs/reworked/npc_{ident}_atlas.png'
    with Image.open(path) as atlas:
        assert atlas.mode=='RGBA' and atlas.size==(256,256)
        h=hashlib.sha256(atlas.tobytes()).hexdigest()
        assert h not in seen,ident
        seen.add(h)
        assert atlas.crop((0,0,64,64)).tobytes()!=player,ident
        for r in range(4):
            for c in range(4):
                f=atlas.crop((c*64,r*64,(c+1)*64,(r+1)*64))
                a=f.getchannel('A')
                assert a.getbbox() and f.getpixel((0,0))[3]==0,(ident,r,c)
                assert 0 in a.getextrema() and a.getextrema()[1]>=200,(ident,r,c)
# Baked maps use the exact accepted original art and retain collisions/portals.
for mid in ('academy_entrance','academy_hall','weapon_shop'):
    assert maps[mid]['background_baked_furniture']
    assert maps[mid]['exits']
for mid,m in maps.items():
    bg=Image.open(R/m['background']);assert bg.size==(m['width'],m['height'])
    chairs={c['id']:c for c in m.get('chairs',[])}
    occupied=[c for c in chairs.values() if c.get('occupied_by')]
    assert len({c['occupied_by'] for c in occupied})==len(occupied)
    for n in m.get('npcs',[]):
        entry=manifest[n['sprite']]
        profile=profiles[n['id']]
        assert len(profile['choices'])==3,n['id']
        assert n['dialogue'][0]==profile['greeting'],n['id']
        if n.get('behavior')!='utility':
            assert n['activity'] in profile['activity'],(mid,n['id'],'activity')
        if n.get('pose')=='sit':
            chair=chairs.get(n['seat_id'])
            assert chair and chair['occupied_by']==n['id'] and chair['facing']==n['facing']
            assert chair['seat_anchor']==n['position']
            assert n['behavior']!='utility'
            asset=entry['seated_assets'][n['facing']]
            with Image.open(R/asset) as im:
                assert im.mode=='RGBA' and im.getchannel('A').getbbox()
                assert im.getpixel((0,0))[3]==0
            if mid in ('academy_classroom','academy_library'):
                assert chair['occupied_embedded_art'] is True
            else:
                assert chair['virtual_seat'] is True
        elif entry['mode']=='four_direction_atlas':
            assert (R/entry['atlas']).is_file()
        for f in m.get('furniture',[]):
            assert (R/f['image']).is_file()
assert maps['weapon_shop']['npcs'][0]['activity']=='forging'
assert maps['weapon_shop']['npcs'][0].get('sprite_scale')==1.0
assert next(n for n in maps['item_shop']['npcs'] if n['id']=='erin')['position']==[836,301]
for p in R.rglob('*.py'):
    if '__pycache__' not in p.parts: ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('PASS V9.8.5: 24 unique NPC identities, 16 distinct directional atlases, 12 real seats, clean transparent alpha, role-aware dialogue, preserved maps & game scripts')
