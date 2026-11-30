"""Pure-Python/Pillow seated sprite and regression audit, not SDL proof."""
from pathlib import Path
from PIL import Image
import json,ast,sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.chair_geometry import chair_solid_rects, chair_walking_obstacles
STANDING_H=94
SEATED_H=94
EXPECT={'npc_cora':('down',),'npc_leo':('down',),'npc_selena':('down',)}
for sprite,facings in EXPECT.items():
 for facing in facings:
  path=ROOT/f'assets/characters/npcs/{sprite}_sitting_{facing}_v969.png'
  with Image.open(path) as image:
   assert image.mode=='RGBA',(path,'not true RGBA')
   assert image.getpixel((0,0))[3]==0 and image.getpixel((image.width-1,0))[3]==0
   alpha=image.getchannel('A')
   box=alpha.getbbox()
   assert box and 76<=box[3]-box[1]<=82,(sprite,facing,'scale',box)
   center=(box[0]+box[2])//2
   bottom=[x for yy in range(box[3]-11,box[3]) for x in range(image.width) if alpha.getpixel((x,yy))>90]
   assert any(x<center-4 for x in bottom) and any(x>center+4 for x in bottom), (sprite,facing,'feet missing')
   assert box[2]-box[0]<=65,(sprite,'larger than other characters')

maps={p.stem:json.loads(p.read_text('utf8')) for p in (ROOT/'data/maps').glob('*.json')}
SPRITES=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert len(maps)==7 and sum(len(d.get('npcs',[])) for d in maps.values())==16
for mid,d in maps.items():
 assert d.get('id',mid)==mid,(mid,'map mismatched')
 for npc in d.get('npcs',[]):
  entry=SPRITES[npc['sprite']]
  if entry['mode']=='four_direction_atlas': assert (ROOT/entry['atlas']).exists(),(mid,npc['id'])
  else: assert npc.get('pose')=='sit' and entry['mode']=='seated_only'
  if npc.get('pose')=='sit':
   c=next(c for c in d['chairs'] if c['id']==npc['seat_id'])
   assert c['occupied_by']==npc['id'] and c['facing']==npc['facing']
   assert npc['position']==c['seat_anchor']
   assert npc['seated_visual_height_px']==SEATED_H
   assert 'seat_sprite_offset_y' not in npc and c['seated_foot_offset_y']==0 and npc['facing']=='down'
   assert (ROOT/'assets/characters/npcs'/f"{npc['sprite']}_sitting_{npc['facing']}_v969.png").exists()
 for chair in d.get('chairs',[]):
  with Image.open(ROOT/chair['image']) as image:
   assert image.mode=='RGBA' and image.getpixel((0,0))[3]==0
  assert len(chair_solid_rects(chair))==2
  assert len(chair_walking_obstacles(chair))==3
  assert all(box[2]<=35 and box[3]<=36 for box in chair_solid_rects(chair))
  for box in chair_walking_obstacles(chair):
   x,y,w,h=box
   assert w>0 and h>0 and x>=0 and y>=0 and x+w<=d['width'] and y+h<=d['height']

# Character page must not allocate new font surfaces per frame for standard labels.
ui=(ROOT/'ui/player_menu.py').read_text('utf8')
stats=(ROOT/'ui/stat_allocation_panel.py').read_text('utf8')
npc_src=(ROOT/'systems/npc_sprite_library.py').read_text('utf8')
assert "self._cached_text('關閉'" in ui and "self._cached_text('返回選單'" in ui
assert 'self.stat_allocation_panel.invalidate()' in ui
assert 'self._snapshot_cache' in stats and 'self.invalidate()' in stats
assert 'TARGET_VISIBLE_HEIGHT=94' in npc_src and 'target_w=max(1,round(visible.width*target_h/visible.height))' in npc_src and 'SEATED_ASSETS' in npc_src
for p in ROOT.rglob('*.py'):
 if '.git' not in p.parts:ast.parse(p.read_text('utf8'))
print('PASS 3 active seated assets, original maps 7/NPC 16, feet, alpha, scale, split chair solids and UI allocation guards')
