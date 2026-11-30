"""SDL regression for chair front/back passes; active seats are front-facing/down."""
import os,sys,json
from pathlib import Path
os.environ.setdefault('SDL_VIDEODRIVER','dummy')
os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from systems.chair_system import ChairSystem
from systems.npc_sprite_library import NPCSpriteLibrary
pygame.init();pygame.display.set_mode((240,220))
chairs=ChairSystem(ROOT);sprites=NPCSpriteLibrary()
output=Path(os.environ.get('RPG_VISUAL_OUTPUT','/content/magic_academy_visual_audit'))
output.mkdir(parents=True,exist_ok=True)
for mid in ('academy_classroom','academy_library'):
 data=json.loads((ROOT/'data/maps'/f'{mid}.json').read_text(encoding='utf8'))
 for npc in data['npcs']:
  if npc.get('pose')!='sit':continue
  seat=next(c for c in data['chairs'] if c['id']==npc['seat_id'])
  assert npc['facing']==seat['facing']=='down'
  frame=pygame.Surface((240,220),pygame.SRCALPHA)
  sx,sy=72,48
  frame.blit(chairs.image(seat),(sx,sy))
  center_x=sx+seat['seat_anchor'][0]-seat['x']
  feet_y=sy+seat['seat_anchor'][1]-seat['y']
  sprites.render(frame,npc['sprite'],seat['facing'],False,0,center_x,feet_y,pose='sit')
  # A down-facing occupied chair is drawn behind the sitter; no back-facing
  # chair overlay is permitted to hide or reverse the front-facing legs.
  assert chairs.front_backrest(seat) is None
  pygame.image.save(frame,str(output/f'ACTUAL_V974_{mid}_{npc["id"]}_front_seated.png'))
# Keep the up-facing chair overlay implementation covered for future furniture,
# but do not allow current seated NPC data to use its unsupported pose.
up=next(c for c in json.loads((ROOT/'data/maps/academy_classroom.json').read_text())['chairs'])
up=dict(up);up['facing']='up';up['image']='assets/maps/furniture/academy_highback_chair_up.png'
front=chairs.front_backrest(up)
assert front is not None and front.get_bounding_rect(min_alpha=10).height>0
pygame.quit()
print('PASS SDL: all active seats use front-facing full-body sprites; high-back overlay remains independently valid')
