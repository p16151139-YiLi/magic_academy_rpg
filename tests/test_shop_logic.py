"""Headless store regression test without pygame wheel/graphics display.
Runs actual ItemService, InventoryManager, NPCShopSystem with pygame input shim.
"""
import os,sys,types,math,json,tempfile,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame=types.ModuleType('pygame')
class Rect:
    def __init__(self,x,y,w,h):self.x,self.y,self.w,self.h=x,y,w,h;self.center=(x+w/2,y+h/2)
    def collidepoint(self,*args):return False
class Vector2:
    def __init__(self,value,y=None):
        self.x,self.y= (value.x,value.y) if hasattr(value,'x') else ((value[0],value[1]) if y is None else (value,y))
    def distance_to(self,other):return math.hypot(self.x-other.x,self.y-other.y)
    def length_squared(self):return self.x*self.x+self.y*self.y
    def __sub__(self,other):return Vector2((self.x-other.x,self.y-other.y))
pygame.Rect=Rect;pygame.Vector2=Vector2
for name,value in {'K_e':101,'K_RETURN':13,'K_SPACE':32,'K_ESCAPE':27,'K_BACKSPACE':8,'K_TAB':9,
                   'K_DOWN':1001,'K_UP':1002,'K_w':119,'K_s':115,'K_r':114,
                   'K_1':49,'K_2':50,'K_3':51}.items():setattr(pygame,name,value)
sys.modules['pygame']=pygame
import systems.item_service as item_service
import systems.inventory_manager as inventory_manager
import systems.npc_shop_system as npcshop
with tempfile.TemporaryDirectory() as temp:
    temp=Path(temp)
    (temp/'data/player').mkdir(parents=True)
    (temp/'data/items').mkdir(parents=True)
    for path in ['data/items/item_database.json','data/player/player_data.json','data/player/inventory.json']:
        shutil.copy2(ROOT/path,temp/path)
    inventory_manager.ROOT=temp
    item_service.ROOT=temp
    npcshop.ROOT=temp
    npcshop.WORLD_PATH=temp/'data/player/world_state.json'
    class Scene:
        map_id='item_shop'
        map_data={'npcs':[{'id':'erin','name':'艾琳','role':'merchant','shop':'item_shop',
                          'sprite':'merchant','position':[849,395],
                          'interaction_radius':205,'dialogue':['你好，歡迎光臨！']}]}
        ctx=types.SimpleNamespace(font_small=None)
        player=types.SimpleNamespace(rect=types.SimpleNamespace(center=(849,551)))
        player_menu=types.SimpleNamespace(inventory_panel=types.SimpleNamespace(manager=inventory_manager.InventoryManager()))
        player_world=types.SimpleNamespace(show_message=lambda message:None)
        def __init__(self):self._item_service=item_service.ItemService()
        def get_item_service(self):return self._item_service
    scene=Scene()
    system=npcshop.NPCShopSystem(scene)
    assert system.item_service.get_player()['gold']>=500
    assert system.interact() and system.dialogue['mode']=='lines'
    while system.dialogue and system.dialogue['mode']=='lines':
        system.handle_key(pygame.K_RETURN)
    assert system.dialogue['mode']=='choices'
    system.handle_key(pygame.K_RETURN)
    assert system.shop=='item_shop'
    start_gold=system.item_service.get_player()['gold']
    start_qty=system.item_service.inventory.get_item_count('hp_potion_small')
    system.handle_key(pygame.K_RETURN)
    assert system.item_service.get_player()['gold']==start_gold-30
    assert system.item_service.inventory.get_item_count('hp_potion_small')==start_qty+1
    assert scene.player_menu.inventory_panel.manager.get_item_count('hp_potion_small')==start_qty+1
    system.handle_key(pygame.K_DOWN)
    assert system.selected==1
    system.handle_key(pygame.K_3)
    assert system.selected==2
    system.handle_key(pygame.K_r)
    assert system.shop_selling and system.selected == 0
    system.handle_key(pygame.K_RETURN)
    assert system.item_service.get_player()['gold'] == start_gold - 20
    assert system.item_service.inventory.get_item_count('hp_potion_small') == start_qty
    assert scene.player_menu.inventory_panel.manager.get_item_count('hp_potion_small') == start_qty
    system.handle_key(pygame.K_r)
    assert not system.shop_selling and system.selected == 0
    system.handle_key(pygame.K_ESCAPE)
    assert system.shop is None
    assert system.interact() # new conversation can restart, shop doesn't get stuck
    print('PASS: merchant interaction, dialogue choices, shop buy/sell, gold, inventory sync, selection, Esc close, reopen')
