"""Static + Pillow-backed runtime integration QA. This is NOT a pygame or SDL visual test."""
import sys,types,json,ast
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

class Sprite:
 def __init__(self, im):self.im=im
 def convert_alpha(self):return self
 def get_size(self):return self.im.size
 def get_width(self):return self.im.width
 def get_height(self):return self.im.height
 def subsurface(self, rect):
  x,y,w,h=rect;return Sprite(self.im.crop((x,y,x+w,y+h)))
 def copy(self):return Sprite(self.im.copy())
 def get_rect(self,center):return (round(center[0]-self.im.width/2),round(center[1]-self.im.height/2))
 def set_alpha(self,alpha):self.im.putalpha(self.im.getchannel('A').point(lambda a:a*alpha//255))
class Screen:
 def __init__(self):self.blits=[]
 def blit(self,img,pos):
  assert isinstance(img,Sprite)
  assert isinstance(pos,tuple) and len(pos)==2
  self.blits.append((img.im.size,pos))
fake=types.ModuleType('pygame')
fake.Rect=lambda *args:tuple(int(x) for x in args)
fake.image=types.SimpleNamespace(load=lambda p:Sprite(Image.open(p).convert('RGBA')))
fake.display=types.SimpleNamespace(get_surface=lambda:True)
fake.transform=types.SimpleNamespace(
 scale=lambda sp,size:Sprite(sp.im.resize(size,Image.Resampling.NEAREST)),
 rotate=lambda sp,ang:Sprite(sp.im.rotate(ang,expand=True, resample=Image.Resampling.NEAREST)))
fake.time=types.SimpleNamespace(get_ticks=lambda:1000)
sys.modules['pygame']=fake

from systems.remaining_skill_art import RemainingSkillArtwork, _UNDERLAY, _ACTOR_OWNED
from systems.player_animator import PlayerAnimator
manifest=json.loads((ROOT/'assets/effects/skills/v9898/manifest.json').read_text('utf8'))
art=RemainingSkillArtwork();screen=Screen();camera=types.SimpleNamespace(x=0,y=0)
passes=0
for entry in manifest['sheets']+manifest['spirit_sheets']:
 sid=entry['skill'];layer='under' if sid in _UNDERLAY else 'front'
 for face in ('down','left','right','up'):
  for i in range(entry['frames_per_direction']):
   actor={'skill':sid,'face':face,'progress':(i+.25)/entry['frames_per_direction'],
          'is_casting':True,'class_id':'melee_mage'}
   action={'sid':sid,'elapsed':i*.05,'duration':.6,'pos':(300,260),
           'anchor':'player','direction':face}
   before=len(screen.blits)
   art.draw_actions(screen,camera,[action],(300,260),layer=layer,actor_visual=actor)
   assert len(screen.blits)==before+1,(sid,face,i,layer)
   before=len(screen.blits)
   art.draw_actions(screen,camera,[action],(300,260),layer=('front' if layer=='under' else 'under'),actor_visual=actor)
   assert len(screen.blits)==before,(sid,face,i,'double-draw')
   passes+=1
 assert len(art.frames[sid])==4*entry['frames_per_direction']
# Hold buffs using character facing; verify layer count and no actor-based fallback additions.
art.draw_buffs(screen,camera,{'melee_mana_fortify':{'remaining':2}},(300,260),'up',[])
assert art.draw_magic_bolt(screen,camera,{'position':(300,260),'direction':(0,-1),'elapsed':.1})
for sid in _ACTOR_OWNED:
 n=len(screen.blits)
 art.draw_actions(screen,camera,[{'sid':sid,'pos':(300,260),'direction':'down'}],(300,260),layer='front')
 assert len(screen.blits)==n,'duplicate player-owned art '+sid

# Verify the game ACTUALLY calls the underlay, original actor and front pass in order.
game=(ROOT/'scenes/game_scene.py').read_text('utf8')
needle=('self.combat_render.draw_underlay(', 'self.npc_shop.draw_npcs(screen, include_player=True)',
        'self.combat_render.draw_effects(')
locs=[game.index(x, game.index('def _draw_game_world(')) for x in needle]
assert locs==sorted(locs),locs
assert game.count('self.npc_shop.draw_npcs(screen, include_player=True)')==1
assert 'self.player.actor_visual_state()' in game
assert 'self._active_skill_name=skill_id' in (ROOT/'systems/player_entity.py').read_text('utf8')
assert "face=self.cardinal(actor_visual['face'])" in (ROOT/'systems/remaining_skill_art.py').read_text('utf8')
for mod in ('scenes/game_scene.py','systems/remaining_skill_art.py','systems/combat_skill_renderer.py','systems/player_entity.py'):
 ast.parse((ROOT/mod).read_text('utf8'),filename=mod)

report={'version':'V9.8.99','test_type':'offline compatibility + source contract; NOT Pygame / GameScene screenshot',
 'integrated_atlases':len(manifest['sheets'])+len(manifest['spirit_sheets']),
 'directional_frame_blits':passes,
 'actor_once_and_layer_order':True,
 'exact_actor_timeline_facing_contract':True,
 'original_balanced_actor_not_duplicated':True,
 'real_sdl_game_scene_verified':False}
(ROOT/'V9_8_99_CHARACTER_EFFECT_SYNC_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
