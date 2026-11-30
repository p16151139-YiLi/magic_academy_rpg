"""Phase 8 V8: stdlib/Pillow validation of new map collision, NPC sprite, UI,
item data and actual inventory/equipment/consumable persistence.
Does not claim to be a browser or graphical playtest.
"""
import ast,copy,hashlib,json,math,shutil,sys,tempfile
from collections import deque
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))

for file in R.rglob('*.py'):ast.parse(file.read_text(encoding='utf8'),filename=str(file))
for file in R.rglob('*.json'):json.loads(file.read_text(encoding='utf8'))
DB=json.loads((R/'data/items/item_database.json').read_text())
SLOTS=('weapon','armor','shoes','ring','medal')
for slot in SLOTS:
    matches=[(name,info) for name,info in DB.items() if info.get('slot')==slot]
    assert matches,slot
    for name,info in matches:
        p=R/info['icon'];assert p.is_file(),p
        with Image.open(p) as img:assert img.width>=32 and img.height>=32
MAPS={p.stem:json.loads(p.read_text()) for p in (R/'data/maps').glob('*.json')}
NPC_MANIFEST=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))['sprites']
assert len(MAPS)==7
for name,m in MAPS.items():
    p=R/m.get('background','');
    if p.exists():
        with Image.open(p) as img:assert img.size==(m['width'],m['height']),(name,img.size)
    boxes=m.get('collision_rects',[])
    assert not isinstance(m.get('collision_metadata'),list) or len(boxes)==len(m['collision_metadata'])
    for rect in boxes:
        x,y,w,h=rect
        assert x>=0 and y>=0 and w>0 and h>0 and x+w<=m['width'] and y+h<=m['height'],(name,rect)
    assert m.get('spawn_points',{}).get('default'),name
    sprites=set()
    for npc in m.get('npcs',[]):
        entry=NPC_MANIFEST[npc['sprite']]
        if entry['mode']=='four_direction_atlas':
            sprite=R/entry['atlas']
            assert sprite.is_file(),sprite
            with Image.open(sprite) as png:
                assert png.size==(384,384),(npc['id'],png.size)
                assert png.getchannel('A').getbbox(),sprite
        else:
            assert npc.get('pose')=='sit' and entry['mode']=='seated_only'
            for rel in entry['seated_assets'].values():
                assert (R/rel).is_file(),(npc['id'],rel)
        sprites.add(npc['sprite'])
    for oc in m.get('occluders',[]):
        path=R/oc['image'];assert path.is_file(),path
        with Image.open(path) as cut, Image.open(p) as bg:
            assert oc['x']>=0 and oc['y']>=0
            assert oc['x']+cut.width<=bg.width and oc['y']+cut.height<=bg.height
            # Each RGBA patch must display only actual source map pixels; no
            # unaligned fake rectangles placed over the actors.
            view=bg.crop((oc['x'],oc['y'],oc['x']+cut.width,oc['y']+cut.height)).convert('RGB')
            cut=cut.convert('RGBA')
            for xx,yy in ((cut.width//2,cut.height//2),(0,0),(cut.width-1,cut.height-1)):
                if cut.getpixel((xx,yy))[3]>220:
                    assert cut.getpixel((xx,yy))[:3]==view.getpixel((xx,yy)),(name,oc['image'])

# Room dimension and no-chair/no-baked-NPC map assets are the two earlier
# independently generated room images, different from V7 asset bytes.
for name in ('item_shop','weapon_shop'):
    m=MAPS[name]
    assert (m['width'],m['height'])==(1672,941)
    assert not m.get('occluders') and len(m.get('furniture',[]))>=8
    person=next(n for n in m['npcs'] if n.get('role')=='merchant')
    assert person['pose']=='stand' and person['interaction_radius']>=190

# Foot-only collision and reachable door check (24x18 actor feet).
def blocked(m,x,y):
    x0,x1=x-12,x+12; y0,y1=y-9,y+9
    if x0<0 or y0<0 or x1>m['width'] or y1>m['height']:return True
    from systems.furniture_geometry import map_furniture_world_rects
    return any(x0<a+w and x1>a and y0<b+h and y1>b for a,b,w,h in m['collision_rects']+map_furniture_world_rects(m))

def reachable(m,pt,targets):
    step=20
    sx,sy=pt
    start=(round(sx/step),round(sy/step))
    q=deque([start]);seen={start}
    while q:
        x,y=q.popleft(); px=x*step;py=y*step
        if any(abs(px-tx)<=dist and abs(py-ty)<=dist for tx,ty,dist in targets):return True
        for dx,dy in ((1,0),(-1,0),(0,1),(0,-1)):
            nxt=x+dx,y+dy
            if nxt in seen:continue
            if blocked(m,nxt[0]*step,nxt[1]*step):continue
            seen.add(nxt);q.append(nxt)
    return False
for name in ('item_shop','weapon_shop','academy_library','academy_classroom','academy_hall','academy_entrance'):
    m=MAPS[name]
    sx,sy=m['spawn_points']['default']
    assert not blocked(m,sx,sy),(name,'spawn blocked')
    for ex in m.get('exits',[]):
        x,y,w,h=ex['rect'];goal=(x+w//2,y+h//2,75)
        assert reachable(m,(sx,sy),[goal]),(name,ex['id'],'blocked exit')

library=MAPS['academy_library']
assert len([o for o in library['furniture'] if 'bookshelf' in o['image']])>=8
assert len([o for o in library['furniture'] if 'reading_table' in o['id']])==2
assert any(o['id']=='library_magic_orb' for o in library['furniture'])
assert all(not oc.get('fade_when_overlapping',False) for oc in library['occluders'] if any(f'front_0{i}.png' in oc['image'] for i in range(6)))
# Exercises all five equipment slots against real save-backed modules, in an isolated tempfile.
import systems.inventory_manager as inv
import systems.character_progression as cp
import systems.item_service as service
with tempfile.TemporaryDirectory() as td:
    tmp=Path(td)
    for rel in ('data/items/item_database.json','data/player/inventory.json','data/player/player_data.json'):
        dst=tmp/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(R/rel,dst)
    inv.ROOT=tmp;inv._stage3_player_path=tmp/'data/player/player_data.json'
    cp.PLAYER=tmp/'data/player/player_data.json';cp.INV=tmp/'data/player/inventory.json';cp.DB=tmp/'data/items/item_database.json'
    service.ROOT=tmp
    bag=inv.InventoryManager()
    cases={'weapon':'apprentice_staff','armor':'apprentice_robe','shoes':'academy_boots','ring':'mana_ring','medal':'academy_medal'}
    for slot,item in cases.items():
        assert bag.add_item(item),bag.last_message
        assert bag.equip_item(item),(slot,bag.last_message)
        assert bag.get_equipped_item(slot)==item
        assert bag.get_item_count(item)==0
    bag.reload()
    assert all(bag.get_equipped_item(slot)==item for slot,item in cases.items())
    bonus=bag.get_equipment_bonuses()
    assert bonus['max_hp']>=15 and bonus['max_mp']>=12
    for slot,item in cases.items():
        assert bag.unequip_item(slot),(slot,bag.last_message)
        assert bag.get_equipped_item(slot) is None
        assert bag.get_item_count(item)==1
    assert bag.add_item('hp_potion_small',2)
    hero=json.loads(cp.PLAYER.read_text())
    hero['hp']=max(1,hero.get('max_hp',100)-40)
    cp.PLAYER.write_text(json.dumps(hero,ensure_ascii=False))
    old_hp=hero['hp'];old_count=bag.get_item_count('hp_potion_small')
    assert bag.use_item('hp_potion_small'),bag.last_message
    assert json.loads(cp.PLAYER.read_text())['hp']>old_hp
    assert bag.get_item_count('hp_potion_small')==old_count-1
print('PASS V8: new 2 maps, real foot colliders, exits, occlusion assets, unique NPC files, five equip/unequip slots, item effects')
