"""V9.8.38: Approved counter NPC source, manifest and interaction regression (headless)."""
from pathlib import Path
import json, math, sys, types
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
scene=json.loads((ROOT/'data/maps/item_shop.json').read_text(encoding='utf8'))
n=next(x for x in scene['npcs'] if x['id']=='erin')
sprites=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf8'))['sprites']
assert n['sprite']=='npc_item_shop_witch_counter_v9838'
assert n['position']==[824,275] and n['counter_clip_world_y']==321
assert 55<n['sprite_scale']*94<57 and n['scale_check_v9857']['merchant_exposed_height_px']==52
entry=sprites[n['sprite']]
assert entry['mode']=='front_static_png'
sprite=Image.open(ROOT/entry['image']).convert('RGBA')
assert sprite.getpixel((0,0))[3]==0
assert sprite.getbbox() and sprite.getbbox()[3]>sprite.getbbox()[1]
assert scene['background']=='assets/maps/backgrounds/item_shop_v9857_user_approved_clean_background.png'
assert scene['background_baked_furniture'] and len(scene['baked_collision_rects'])==0
# Real method calls from NPCShopSystem: stub only pygame.Vector2; no gameplay methods replaced.
pygame=types.ModuleType('pygame')
class V:
 def __init__(self,v): self.x,self.y=map(float,v)
 def distance_to(self,b): return math.hypot(self.x-b.x,self.y-b.y)
pygame.Vector2=V
sys.modules['pygame']=pygame
from systems.npc_shop_system import NPCShopSystem
S=types.SimpleNamespace(map_id='item_shop',map_data=scene,player=types.SimpleNamespace(rect=types.SimpleNamespace(center=(824,515))))
u=NPCShopSystem.__new__(NPCShopSystem)
u.scene=S;u.quests={'ancient_record':False};u.dialogue_profiles=json.loads((ROOT/'data/npcs/dialogue_profiles.json').read_text(encoding='utf8'))['profiles']
u.dialogue=None;u.shop=None;u.agents={}
assert u.nearby()['id']=='erin'
assert u.interact() and u.dialogue['npc']['id']=='erin'
for _ in range(len(u.dialogue['lines'])): u.interact()
assert u.dialogue['mode']=='choices'
assert u._conversation_choices(u.dialogue['npc'])[0][1]=='shop'
assert u.interact() and u.shop=='item_shop'
S.player.rect.center=(500,730)
u.dialogue=None;u.shop=None
assert u.nearby() is None
print('PASS: independent V9.8.57 transparent shopkeeper with updated front-counter interaction')
