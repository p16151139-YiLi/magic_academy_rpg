"""Phase8 V9: test actual dialogue selection against current animation/AI activity.
This uses a lightweight pygame shim, so it is not a browser graphics test.
"""
import json,sys,types,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame=types.ModuleType('pygame')
class Vector2:
    def __init__(self,value,y=None):
        self.x,self.y=(value.x,value.y) if hasattr(value,'x') else ((value[0],value[1]) if y is None else (value,y))
    def __sub__(self,other):return Vector2((self.x-other.x,self.y-other.y))
    def length_squared(self):return self.x*self.x+self.y*self.y
pygame.Vector2=Vector2
for k,v in {'K_e':101,'K_RETURN':13,'K_SPACE':32,'K_ESCAPE':27,'K_BACKSPACE':8,'K_TAB':9,
            'K_DOWN':1001,'K_UP':1002,'K_w':119,'K_s':115,'K_1':49,'K_2':50,'K_3':51}.items():setattr(pygame,k,v)
sys.modules['pygame']=pygame
import systems.npc_shop_system as mod
from systems.npc_shop_system import NPCShopSystem
profiles=json.loads((ROOT/'data/npcs/dialogue_profiles.json').read_text(encoding='utf-8'))['profiles']
maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'data/maps').glob('*.json')}
all_ids={n['id'] for data in maps.values() for n in data.get('npcs',[])}
assert len(all_ids)==25 and all_ids.issubset(set(profiles)) and set(profiles)-all_ids=={'sophie'},(all_ids-set(profiles),set(profiles)-all_ids)

class FakeAgent:
    def __init__(self,n):
        self.pos=Vector2(n['position']);self.intent='idle';self.moving=False;self.route=[];self.paused=False
    def pause_for_dialogue(self,player):
        self.paused=True;self.intent='observe';self.moving=False;self.route=[]

class Scene:
    def __init__(self,mid,npc):
        self.map_id=mid;self.map_data={'npcs':[npc]}
        self.player=types.SimpleNamespace(rect=types.SimpleNamespace(center=(400,400)))

def system(mid,npc,activity='idle',moving=False):
    obj=NPCShopSystem.__new__(NPCShopSystem)
    obj.scene=Scene(mid,npc);obj.dialogue_profiles=profiles
    obj.quests={'ancient_record':True}
    obj.shop=None;obj.dialogue=None;obj.selected=0;obj.notice=''
    obj.agents={}
    if npc.get('behavior')=='utility':
        a=FakeAgent(npc);a.intent=activity;a.moving=moving
        obj.agents[(mid,npc['id'])]=a
    obj.nearby=lambda: npc
    return obj

for mid,m in maps.items():
    for npc in m.get('npcs',[]):
        id=npc['id'];p=profiles[id]
        assert npc.get('dialogue_profile')==id
        assert len(p['choices'])==3,id
        assert p['greeting']==npc['dialogue'][0]
        if npc.get('behavior')=='utility':
            states=['idle','walk','rest','observe','social','review']
            if npc.get('role')=='guard':states=['idle','patrol','rest','observe']
            for state in states:
                assert state in p['activity'],(id,state)
                obj=system(mid,npc,'explore' if state in ('walk','patrol') else state,
                           moving=state in ('walk','patrol'))
                assert obj.interact()
                assert obj.dialogue['activity']==state,(id,state,obj.dialogue)
                assert obj.dialogue['lines']==[p['greeting'],p['activity'][state]],(id,state)
                assert obj.agents[(mid,id)].paused
                # Dialogue stays about the snapshot when AI pauses for chatting.
                while obj.dialogue['mode']=='lines':obj.handle_key(pygame.K_RETURN)
                assert obj.dialogue['mode']=='choices'
                assert obj._conversation_choices(npc)==[tuple(x) for x in p['choices']]
                obj.handle_key(pygame.K_ESCAPE)
                assert obj.dialogue is None
        else:
            state=npc['activity']
            assert state in p['activity'],(id,state)
            obj=system(mid,npc)
            assert obj.interact()
            assert obj.dialogue['activity']==state
            assert obj.dialogue['lines']==[p['greeting'],p['activity'][state]]
            assert obj._conversation_choices(npc)==[tuple(x) for x in p['choices']]
            obj.handle_key(pygame.K_ESCAPE)
            assert obj.dialogue is None

# The guard must say different things during actual patrol and a stop.
guard=maps['academy_entrance']['npcs'][0]
for state in ('patrol','rest','observe'):
    obj=system('academy_entrance',guard,'explore' if state=='patrol' else state,
               moving=state=='patrol')
    obj.interact();obj.dialogue['mode']='choices';obj.dialogue['selected']=0;obj._choose_dialogue()
    assert obj.dialogue['mode']=='reply'
    assert obj.dialogue['reply']==profiles['guard']['replies']['patrol'][state]

# Quest unlock remains intact, including the hidden scholar's requirement.
edwin=next(n for n in maps['academy_hall']['npcs'] if n['id']=='edwin')
obj=system('academy_hall',edwin);obj.quests={'ancient_record':False}
saved=[];original=mod.write_json;mod.write_json=lambda path,data:saved.append(dict(data))
try:
    obj.interact();obj.dialogue['mode']='choices';obj._choose_dialogue()
    assert obj.quests['ancient_record'] and saved[-1]['ancient_record']
    assert '圖書館' in obj.dialogue['reply']
    obj.dialogue['mode']='choices';obj._choose_dialogue()
    assert '調查還在進行中' in obj.dialogue['reply']
finally:mod.write_json=original

# Every role has a meaningful distinct greeting and specific response choices.
assert len({p['greeting'] for p in profiles.values()})==24
assert all(any(action!='leave' for label,action in p['choices']) for p in profiles.values())
print('PASS V9.8.5: 24 unique NPCs, all live AI activity lines, 3 options per character, actions, guard role, quest unlock, pause/close')
