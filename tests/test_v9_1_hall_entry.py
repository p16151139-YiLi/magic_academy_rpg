"""V9.1 hall-entry regression test without a graphics backend.

Tests map geometry, E-key routing and on-screen prompt click. This is a
logic simulation; it cannot replace an actual GitHub Pages browser test.
"""
import ast
import math
import sys
import types
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))

class Rect:
    def __init__(self,*items):
        if len(items)==1:items=tuple(items[0])
        self.x,self.y,self.w,self.h=items
    @property
    def left(self):return self.x
    @property
    def right(self):return self.x+self.w
    @property
    def top(self):return self.y
    @property
    def bottom(self):return self.y+self.h
    @property
    def center(self):return (round(self.x+self.w/2),round(self.y+self.h/2))
    @property
    def centerx(self):return self.center[0]
    @property
    def centery(self):return self.center[1]
    @center.setter
    def center(self,xy):self.x=xy[0]-self.w/2;self.y=xy[1]-self.h/2
    def copy(self):return Rect(self.x,self.y,self.w,self.h)
    def collidepoint(self,point):return self.left<=point[0]<self.right and self.top<=point[1]<self.bottom
    def colliderect(self,other):return self.left<other.right and other.left<self.right and self.top<other.bottom and other.top<self.bottom
    def inflate(self,dx,dy):return Rect(self.x-dx/2,self.y-dy/2,self.w+dx,self.h+dy)
    def contains(self,other):return self.left<=other.left and self.right>=other.right and self.top<=other.top and self.bottom>=other.bottom

class Vector2:
    def __init__(self,p,y=None):
        if y is None:
            self.x,self.y=(p.x,p.y) if hasattr(p,'x') else p
        else:
            self.x,self.y=p,y
    def distance_to(self,p):return math.hypot(self.x-p[0],self.y-p[1])

pg=types.ModuleType('pygame')
pg.Rect,pg.Vector2=Rect,Vector2
for idx,key in enumerate(('K_e','K_TAB','K_c','K_i','K_k','K_m','K_h','K_ESCAPE','K_1')):
    setattr(pg,key,1000+idx)
sys.modules['pygame']=pg
# Imported by WorldBridge but used only in __init__ (bypassed in this simulation).
player_mod=types.ModuleType('systems.player_entity')
player_mod.PlayerEntity=object
sys.modules['systems.player_entity']=player_mod
from systems.map_manager import MapManager
from systems.player_world_bridge import PlayerWorldBridge

class DummyPlayer:
    def __init__(self,x,y):
        self.rect=Rect(x-12,y-9,24,18)
        self.controller=self
        self.animator=self
        self.direction='down'
    def teleport(self,x,y):self.rect.center=(x,y)
    def set_animation(self,*args):pass

class DummyScene:
    def __init__(self):
        self.root=ROOT
        self.map_manager=MapManager(ROOT)
        self.map_id='academy_entrance'
        self.map_data=self.map_manager.load_map(self.map_id)
        self.spawn=self.map_manager.get_spawn()
        self.map_loaded=True
        self.npc_shop=types.SimpleNamespace(_fade_cache={},_occluder_masks={})
        self.camera=types.SimpleNamespace(follow=lambda *a: None)

scene=DummyScene()
bridge=PlayerWorldBridge.__new__(PlayerWorldBridge)
bridge.scene=scene
bridge.player=DummyPlayer(835,305)
bridge.transition_cooldown=0
bridge.fade_alpha=0
bridge.message=''
bridge.message_timer=0
bridge.nearby_exit=None
bridge._interaction_prompt_rect=None
scene.player_world=bridge
assert bridge.find_nearby_exit()['id']=='to_hall','玩家靠近門時應找到大廳入口'
assert bridge.interact() and scene.map_id=='academy_hall','E 鍵必須切換到大廳'
assert scene.map_manager.current_map_id=='academy_hall'

# Click the prompt after returning to entrance. Click must actually transition.
scene.map_id='academy_entrance'
scene.map_data=scene.map_manager.load_map(scene.map_id)
bridge.player.teleport(835,305)
bridge.transition_cooldown=0
bridge._interaction_prompt_rect=Rect(450,610,380,48)
assert bridge.click_interaction_prompt((640,634))
assert scene.map_id=='academy_hall','畫面下方提示點擊必須進入大廳'

# Click far away must not teleport.
scene.map_id='academy_entrance'
scene.map_data=scene.map_manager.load_map(scene.map_id)
bridge.player.teleport(835,700)
bridge.transition_cooldown=0
assert bridge.find_nearby_exit() is None
assert not bridge.click_interaction_prompt((640,634))
assert scene.map_id=='academy_entrance'

# E routing: entrance first when near door; NPC conversation otherwise.
source=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
cls=next(node for node in ast.parse(source).body if isinstance(node,ast.ClassDef) and node.name=='GameScene')
method=next(node for node in cls.body if isinstance(node,ast.FunctionDef) and node.name=='_game_key')
code=compile(ast.Module(body=[method],type_ignores=[]), '<GameScene._game_key>', 'exec')
space={'pygame':pg}
exec(code,space)
route=space['_game_key']
called=[]
shop=types.SimpleNamespace(shop=None,dialogue=None,interact=lambda:called.append('npc') or True)
world=types.SimpleNamespace(find_nearby_exit=lambda: {'id':'to_hall'},interact=lambda:called.append('hall'))
self=types.SimpleNamespace(npc_shop=shop,player_world=world,
                            player_menu=types.SimpleNamespace(opened=False),
                            quickbar=types.SimpleNamespace(KEYS=()))
assert route(self,pg.K_e)
assert called==['hall'],called
print('PASS V9.1: entrance E, bottom prompt click, distance check, hall priority over NPC')
