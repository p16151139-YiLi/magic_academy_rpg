"""Character info rendering contracts without SDL (SDL screenshot tested in Colab)."""
from pathlib import Path
from PIL import Image, ImageFont
import ast, json, sys, types, importlib.util
ROOT=Path(__file__).resolve().parents[1]
MENU=ROOT/'ui/player_menu.py'
PANEL=ROOT/'ui/stat_allocation_panel.py'
FONT=ROOT/'assets/fonts/NotoSansTC-Regular.ttf'
assert FONT.is_file()

# Verify source syntax and dependency paths without launching pygame.
for p in (MENU,PANEL,ROOT/'systems/character_progression.py'):
    ast.parse(p.read_text(encoding='utf-8'),filename=str(p))

class Rect:
    def __init__(self,*args):
        if len(args)==1: args=args[0]
        self.x,self.y,self.width,self.height=map(int,args)
    @property
    def size(self): return (self.width,self.height)
    @property
    def topleft(self): return (self.x,self.y)
    def collidepoint(self,pos): return self.x<=pos[0]<self.x+self.width and self.y<=pos[1]<self.y+self.height

class Glyph:
    def __init__(self,text,font):
        self.width=font.getlength(text)
        self.height=font.getmetrics()[0]+font.getmetrics()[1]

class Font:
    def __init__(self,path,size): self.f=ImageFont.truetype(str(FONT),size)
    def size(self,text): return (round(self.f.getlength(text)),sum(self.f.getmetrics()))
    def render(self,text,antialias,color): return Glyph(text,self.f)

class FakeSurface:
    def __init__(self): self.events=[]
    def blit(self,glyph,pos): self.events.append(('text',int(pos[0]),int(pos[1]),int(glyph.width),int(glyph.height)))

class Drawing:
    @staticmethod
    def rect(surface,color,rect,width=0,**kwargs):
        if isinstance(rect,Rect): x,y,w,h=rect.x,rect.y,rect.width,rect.height
        else:x,y,w,h=rect
        surface.events.append(('rect',int(x),int(y),int(w),int(h)))
    @staticmethod
    def line(surface,color,start,end,width=1):
        surface.events.append(('line',*map(int,start),*map(int,end)))

# Import the actual character panel with a tiny headless pygame substitute.
pygame=types.ModuleType('pygame')
pygame.Rect=Rect;pygame.draw=Drawing();pygame.font=types.SimpleNamespace(Font=Font)
pygame.MOUSEBUTTONDOWN=1
sys.modules['pygame']=pygame
sys.path.insert(0,str(ROOT))
spec=importlib.util.spec_from_file_location('ui_v9810_panel', PANEL)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
assert module.PANEL_SIZE==(880,226)
assert module.DERIVED_STATS_Y>=module.STAT_ROWS_Y[1]+22

class Progress:
    def __init__(self, data): self.data=data;self.calls=[]
    def snapshot(self):
        return {'player':self.data,'stats':{'max_hp':100,'max_mp':72,
            'physical_attack':23,'magic_attack':32.5,
            'physical_defense':18,'magic_defense':26}}
    def allocate(self,key): self.calls.append(key);return True

original=json.loads((ROOT/'data/player/player_data.json').read_text(encoding='utf-8'))
for player_class in ('balanced_mage','melee_mage','ranged_mage'):
    data={**original,'class_id':player_class,'class_name':'非常非常非常長的法師職業名稱測試',
          'name':'長名字文字不應該碰到旁邊職業欄位測試', 'unspent_points':2}
    panel=module.StatAllocationPanel.__new__(module.StatAllocationPanel)
    panel.progress=Progress(data)
    panel.buttons={};panel.fonts={};panel._text_cache={};panel._portrait_cache={}
    panel.message='';panel._snapshot_cache=None
    panel.portrait=lambda cid:None
    surface=FakeSurface()
    panel.draw(surface,(0,0,880,226))
    assert len(panel.buttons)==6,player_class
    assert set(panel.buttons)==set(module.STATS)
    # every rect, text and line falls entirely inside the 880x226 logical canvas
    for ev in surface.events:
        if ev[0]=='line':
            _,x1,y1,x2,y2=ev
            assert min(x1,x2,y1,y2)>=0 and max(x1,x2)<880 and max(y1,y2)<226,ev
        else:
            _,x,y,w,h=ev
            assert x>=0 and y>=0 and x+w<=880 and y+h<=226,(player_class,ev)
    for name,button in panel.buttons.items():
        assert button.x>=0 and button.y>=0 and button.x+button.width<=880 and button.y+button.height<=226
        ev=types.SimpleNamespace(type=pygame.MOUSEBUTTONDOWN,button=1,pos=(button.x+12,button.y+10))
        assert panel.handle_event(ev)
    assert len(panel.progress.calls)==6

# Check the physical backing image, not just the PNG extension.
for cls in ('balanced_mage','melee_mage','ranged_mage'):
    p=ROOT/f'assets/characters/portraits/{cls}_portrait.png'
    im=Image.open(p)
    assert im.mode=='RGBA',cls
    assert im.getchannel('A').getbbox() is not None
    assert im.getpixel((0,0))[3]==0 and im.getpixel((191,0))[3]==0,cls
    assert sum(a==0 for a in im.getchannel('A').getdata())>1000,cls

src=MENU.read_text(encoding='utf-8')
assert 'pygame.Surface((880, 226), pygame.SRCALPHA)' in src
assert 'self.stat_allocation_panel.draw(self._info_canvas' in src
assert 'logical_x=' in src and 'logical_y=' in src
print('PASS V9.8.10: three portraits transparent, all text and six buttons inside 880x226, input mapped to logical canvas')
