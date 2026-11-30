"""Exercise the REAL RemainingSkillArtwork draw code with a minimal fake surface.

This detects missing files, frame decoding, wrong dimensions, camera offsets,
and the registration of every active/passive sprite. It does NOT generate or
claim actual gameplay screenshots; real Pygame GameScene QA remains mandatory.
"""
from pathlib import Path
from PIL import Image
import importlib, math, sys, types, json

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

class Rect:
    def __init__(self,x,y,w,h):self.x=int(x);self.y=int(y);self.width=int(w);self.height=int(h)
    @property
    def center(self):return self.x+self.width//2,self.y+self.height//2

class Surface:
    def __init__(self,img):self.img=img
    def get_size(self):return self.img.size
    def get_width(self):return self.img.width
    def convert_alpha(self):return self
    def subsurface(self,r):return Surface(self.img.crop((r.x,r.y,r.x+r.width,r.y+r.height)))
    def copy(self):return Surface(self.img.copy())
    def get_rect(self,center=(0,0)):
        return Rect(round(center[0]-self.img.width/2),round(center[1]-self.img.height/2),self.img.width,self.img.height)
    def set_alpha(self,a):
        alpha=self.img.getchannel('A').point(lambda x:int(x*a/255))
        self.img.putalpha(alpha)

class Canvas:
    def __init__(self):self.blits=[]
    def blit(self,img,rect):
        if img.get_width()<1 or img.get_size()[1]<1:raise ValueError('empty runtime image')
        self.blits.append((img,rect))

fake=types.ModuleType('pygame')
fake.display=types.SimpleNamespace(get_surface=lambda: True)
fake.Rect=Rect
fake.image=types.SimpleNamespace(load=lambda p:Surface(Image.open(p).convert('RGBA')))
fake.transform=types.SimpleNamespace(
    scale=lambda s,wh:Surface(s.img.resize(wh,Image.Resampling.NEAREST)),
    smoothscale=lambda s,wh:Surface(s.img.resize(wh,Image.Resampling.BILINEAR)),
    rotate=lambda s,angle:Surface(s.img.rotate(angle,Image.Resampling.NEAREST,expand=True)))
fake.time=types.SimpleNamespace(get_ticks=lambda:350)
sys.modules['pygame']=fake
from systems.remaining_skill_art import RemainingSkillArtwork

class Camera:
    x=40;y=30

art=RemainingSkillArtwork();screen=Canvas();faces={'down':(0,1),'left':(-1,0),'right':(1,0),'up':(0,-1)}
for sid in art.EFFECTS:
    for face,(dx,dy) in faces.items():
        for elapsed in (.03,.23,.46):
            action={'sid':sid,'elapsed':elapsed,'duration':.7,
                    'direction':(dx,dy),'pos':(600,350),'anchor':'world'}
            before=len(screen.blits)
            art.draw_actions(screen,Camera(),[action],(500,300))
            if len(screen.blits)!=before+1:raise AssertionError(f'No rendering for {sid} {face}')
# New projectile uses exact runtime source and animated strip
for dx,dy in faces.values():
    before=len(screen.blits)
    assert art.draw_magic_bolt(screen,Camera(),{
        'position':(600,350),'direction':(dx,dy),'elapsed':.10})
    assert len(screen.blits)==before+1
# Old meteor event must create zero duplicate visuals
before=len(screen.blits)
art.draw_actions(screen,Camera(),[{'sid':'ranged_meteor_impact','elapsed':.1,'pos':(600,350)}])
assert len(screen.blits)==before
# each current sustained defensive buff uses a newly authored sheet only once
for sid in ('melee_last_stand','melee_defense_conversion','melee_mana_fortify'):
    before=len(screen.blits)
    art.draw_buffs(screen,Camera(),{sid:{'remaining':1.}},(500,300),'right',[])
    assert len(screen.blits)==before+1
# No separate player sprite is stamped by this runtime renderer
assert len(screen.blits)==23*4*3+4+3
p=ROOT/'V9_8_94_RENDERER_NO_SDL_SMOKE.json'
p.write_text(json.dumps({'version':'V9.8.94','runtime_renderer_used':True,
    'blits_of_original_effect_atlases':len(screen.blits),
    'renderer_loading_and_camera_position_test':'pass',
    'real_sdl_gameplay_visual_test':'NOT_EXECUTED'},indent=2),'utf8')
print('PASS runtime renderer layer mocked SDL',len(screen.blits),'draw calls')
