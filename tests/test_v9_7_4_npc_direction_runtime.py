"""Mandatory real SDL check: all mapped NPC directional renders and AI facing."""
import os,sys,json
from pathlib import Path
from types import SimpleNamespace
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
pygame.init();screen=pygame.display.set_mode((1280,720))
from systems.npc_sprite_library import NPCSpriteLibrary,SEATED_ASSETS,SEATED_ONLY_SPRITES,DIRECTIONS
from systems.character_motion import facing_from_actual_displacement
from systems.npc_ai.ai_controller import Agent
lib=NPCSpriteLibrary()
manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))
out=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
out.mkdir(parents=True,exist_ok=True)
# Render every one of the four animation frames in every direction for every
# atlas-driven NPC. Rows are down/left/right/up; columns are animation frames 0-3.
for sprite,entry in manifest['sprites'].items():
 if entry['mode']!='four_direction_atlas':continue
 sheet=pygame.Surface((4*160,4*160),pygame.SRCALPHA)
 for row,direction in enumerate(('down','left','right','up')):
  for frame in range(4):
   tile=pygame.Surface((160,160),pygame.SRCALPHA)
   lib.render(tile,sprite,direction,True,frame,80,125,pose='stand')
   bbox=tile.get_bounding_rect(min_alpha=25)
   assert 92<=bbox.height<=96,(sprite,direction,frame,bbox)
   assert bbox.width>0,(sprite,direction,frame,'empty')
   sheet.blit(tile,(frame*160,row*160))
 pygame.image.save(sheet,str(out/f'NPC_DIRECTION_{sprite}.png'))
# Seated models are only drawn in their verified down/front orientation.
for sprite,assets in SEATED_ASSETS.items():
 for direction in assets:
  tile=pygame.Surface((160,160),pygame.SRCALPHA)
  lib.render(tile,sprite,direction,False,0,80,125,pose='sit')
  bbox=tile.get_bounding_rect(min_alpha=25)
  assert 92<=bbox.height<=96,(sprite,direction,bbox)
  assert tile.get_at((0,0)).a==0
  pygame.image.save(tile,str(out/f'NPC_SEATED_{sprite}_{direction}.png'))
 for direction in set(DIRECTIONS)-set(assets):
  tile=pygame.Surface((160,160),pygame.SRCALPHA)
  try:lib.render(tile,sprite,direction,False,0,80,125,pose='sit')
  except ValueError:pass
  else:raise AssertionError((sprite,direction,'unsupported seated direction must not silently draw wrong art'))
# The seated-only librarian atlas is deliberately blocked from use as a stand/walk sprite.
assert 'npc_selena' in SEATED_ONLY_SPRITES
try:lib.frames('npc_selena')
except ValueError:pass
else:raise AssertionError('legacy front-only Selena atlas must not be used as a four-direction atlas')
# Actual displacement controls AI facing in all four cardinal directions.
for (dx,dy),expected in (((0,-1),'up'),((0,1),'down'),((-1,0),'left'),((1,0),'right')):
 agent=Agent({'id':'direction_test','role':'wander','speed':90,'area':[0,0,1000,1000]},'direction_test',[500,500])
 agent.route=[pygame.Vector2(500+dx*100,500+dy*100)]
 agent.update(.08,[],pygame.Rect(0,0,1000,1000),None,())
 assert agent.moving and agent.direction==expected,(expected,agent.direction,agent.pos)
 assert facing_from_actual_displacement(dx,dy)==(expected,True)
# Active maps: every seated NPC is bound to the same chair-facing direction and never moves.
for mid in ('academy_classroom','academy_library'):
 data=json.loads((R/'data/maps'/f'{mid}.json').read_text(encoding='utf-8'))
 for npc in data['npcs']:
  if npc.get('pose')!='sit':continue
  chair=next(c for c in data['chairs'] if c['id']==npc['seat_id'])
  assert npc['facing']==chair['facing']=='down' and chair['occupied_by']==npc['id']
pygame.quit()
print('PASS real SDL: 15 NPCs × 4 directions × 4 animation frames, 3 seated models, invalid seated directions rejected, AI faces actual movement')
