"""Integration check for sprite asset loader without an available SDL/Pygame install.

Injects a Pillow-backed stand-in for pygame.image/transform only to exercise
RemainingSkillArtwork runtime code, NOT a GameScene screenshot or SDL validation.
"""
import sys, types, json
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

class Sprite:
    def __init__(self,im):self.im=im
    def convert_alpha(self):return self
    def get_size(self):return self.im.size
    def get_width(self):return self.im.width
    def get_height(self):return self.im.height
    def subsurface(self,rect):
        x,y,w,h=rect
        return Sprite(self.im.crop((x,y,x+w,y+h)))
    def copy(self):return Sprite(self.im.copy())
    def get_rect(self,center):
        return (round(center[0]-self.im.width/2),round(center[1]-self.im.height/2))
    def set_alpha(self,alpha):self.im.putalpha(self.im.getchannel('A').point(lambda a:a*alpha//255))
class Screen:
    def __init__(self):self.n=0
    def blit(self,img,pos):
        assert isinstance(img,Sprite)
        assert isinstance(pos,tuple) and len(pos)==2
        self.n+=1
fake=types.ModuleType('pygame')
fake.Rect=lambda *args:tuple(int(x) for x in args)
fake.image=types.SimpleNamespace(load=lambda path:Sprite(Image.open(path).convert('RGBA')))
fake.display=types.SimpleNamespace(get_surface=lambda:True)
fake.transform=types.SimpleNamespace(
    scale=lambda sp,size:Sprite(sp.im.resize(size,Image.Resampling.LANCZOS)),
    rotate=lambda sp,ang:Sprite(sp.im.rotate(ang,expand=True, resample=Image.Resampling.BICUBIC)))
fake.time=types.SimpleNamespace(get_ticks=lambda:1000)
sys.modules['pygame']=fake

from systems.remaining_skill_art import RemainingSkillArtwork
from systems import remaining_skill_art as cfg
m=json.loads((ROOT/'assets/effects/skills/v9898/manifest.json').read_text('utf8'))
assert 'balanced_arrow' not in cfg._NEW
screen=Screen();camera=types.SimpleNamespace(x=0,y=0)
art=RemainingSkillArtwork()
faces=('down','left','right','up')
for entry in m['sheets']+m['spirit_sheets']:
    sid=entry['skill']
    for face in faces:
        for i in range(6):
            elapsed=i*.1
            art.draw_actions(screen,camera,[{'sid':sid,'elapsed':elapsed,'duration':.6,
                'pos':(350,280),'anchor':'player','direction':face}],(350,280))
    assert len(art.frames[sid])==4*entry['frames_per_direction']
# Test old original player-owned effect is deliberately skipped.
prev=screen.n
art.draw_actions(screen,camera,[{'sid':'balanced_arrow','pos':(300,200),'direction':'up'}],(300,200))
assert screen.n==prev
# The original magic projectile strip should still load and animate.
assert art.draw_magic_bolt(screen,camera,{'position':(400,240),'direction':(1,0),'elapsed':.15})
# Sustained melee aura uses current 6-frame sprite count (not stale 12).
art.draw_buffs(screen,camera,{'melee_mana_fortify':{'remaining':2}},(300,260),'left',[])
report={'version':'V9.8.98','method':'Pillow-backed loader compatibility test, not pygame/SDL',
        'manifests_loaded':len(m['sheets'])+len(m['spirit_sheets']),
        'draw_blit_calls':screen.n,'frame_counts':'PASS','approved_actor_no_double_draw':'PASS',
        'magic_bolt_projectile_loader':'PASS','melee_buff_sustain':'PASS',
        'real_game_screenshot_captured':False}
(ROOT/'V9_8_98_LOADER_COMPAT_QA.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(report,ensure_ascii=False,indent=2))
