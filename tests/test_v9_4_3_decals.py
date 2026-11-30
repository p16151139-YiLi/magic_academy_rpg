"""V9.4.3 regression: draw all hall decals after streamed loading.

The V9.4.2 freeze was caused by a 4-field decal record being read as
3 fields. Test both current and legacy records without needing SDL.
"""
import sys
import types
from pathlib import Path
from types import SimpleNamespace
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pg=types.ModuleType('pygame')
pg.error=type('PygameError',(Exception,),{})
pg.display=SimpleNamespace(get_surface=lambda: object())
pg.draw=SimpleNamespace(rect=lambda *a,**k:None)

class Sprite:
    def __init__(self,path):
        with Image.open(path) as im:
            self.size=im.size
    def convert_alpha(self):return self
    def get_size(self):return self.size

class ScaledSprite:
    def __init__(self,size): self.size=size
    def get_size(self): return self.size
pg.transform=SimpleNamespace(scale=lambda image,size:ScaledSprite(size))
pg.image=SimpleNamespace(load=lambda path:Sprite(path))
sys.modules['pygame']=pg
from systems.map_manager import MapManager
from systems.map_renderer import MapRenderer
m=MapManager(ROOT)
r=MapRenderer(ROOT)
map_data=m.load_map('academy_hall')
r.begin_load(map_data)
while r.loading:
    r.step_load()
assert len(r.decals)==len(map_data['decals'])==4
assert all(len(entry)==4 for entry in r.decals), 'new streamed format must retain metadata'

class Screen:
    def __init__(self):self.calls=[]
    def blit(self,sprite,pos):self.calls.append((sprite,pos))

camera=SimpleNamespace(x=13.5,y=24.5)
screen=Screen()
r.draw_decals(screen,camera)
assert len(screen.calls)==len(map_data['decals']), 'all hall door decals must render'
for i,(sprite,pos) in enumerate(screen.calls):
    item=map_data['decals'][i]
    assert sprite is r.decals[i][0]
    assert pos==(round(item['x']-camera.x),round(item['y']-camera.y)),(i,pos)

# Legacy 3-value decal format still works (no removed art / no API regression).
legacy=[entry[:3] for entry in r.decals]
r.decals=legacy
screen.calls.clear()
r.draw_decals(screen,camera)
assert len(screen.calls)==len(legacy)
print('PASS V9.4.3: all academy_hall decals render in both 4-field and 3-field formats')
