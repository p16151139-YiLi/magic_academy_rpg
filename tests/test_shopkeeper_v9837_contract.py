"""SDL-free test that calls the *real* NPCShopSystem interaction methods.
It stubs only pygame.Vector2; no fake shop/dialogue methods are substituted.
"""
import json,sys,types,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame=types.ModuleType('pygame')
class Vector2:
 def __init__(self,v):
  self.x,self.y=float(v[0]),float(v[1])
 def distance_to(self,b): return math.hypot(self.x-b.x,self.y-b.y)
pygame.Vector2=Vector2
sys.modules['pygame']=pygame
from systems.npc_shop_system import NPCShopSystem
scene=types.SimpleNamespace(
 map_id='item_shop',
 map_data=json.loads((ROOT/'data/maps/item_shop.json').read_text(encoding='utf8')),
 player=types.SimpleNamespace(rect=types.SimpleNamespace(center=(836,458))),
)
unit=NPCShopSystem.__new__(NPCShopSystem)
unit.scene=scene
unit.quests={'ancient_record':False}
unit.dialogue_profiles=json.loads((ROOT/'data/npcs/dialogue_profiles.json').read_text(encoding='utf8'))['profiles']
unit.dialogue=None
unit.shop=None
unit.agents={}
assert unit.nearby()['id']=='erin', 'NPC too far from counter approach'
assert unit.interact() is True
assert unit.dialogue['npc']['id']=='erin'
assert unit.dialogue['mode']=='lines'
for _ in range(len(unit.dialogue['lines'])): unit.interact()
assert unit.dialogue['mode']=='choices'
assert unit._conversation_choices(unit.dialogue['npc'])[0][1]=='shop'
assert unit.interact() is True
assert unit.shop=='item_shop' and unit.dialogue is None
# Two directions at shop counter: central aisle and just left of the carpet.
scene.player.rect.center=(836,700)
unit.shop=None
assert unit.nearby() is None
print('PASS: actual NPCShopSystem.nearby/interact/shop selection called, shop=item_shop; out-of-range rejected')
