"""Independent geometry and input regression, runs without pygame.
These checks do NOT prove full Pygame/Browser visual rendering; run visual runtime too.
"""
import ast, json
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]

def intersects(box_a,box_b):
    x,y,w,h=box_a;a,b,c,d=box_b
    return x<a+c and x+w>a and y<b+d and y+h>b

maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (ROOT/'data/maps').glob('*.json')}
assert len(maps)==7
assert sum(len(m['npcs']) for m in maps.values())==16
for mid,data in maps.items():
    solid=data['collision_rects']+[part for c in data.get('chairs',[]) for part in (c['collision_rects']+[c['seat_block_rect']])]
    for npc in data.get('npcs',[]):
        x,y=npc['position'];foot=(x-11,y-7,22,15)
        # A seated character is allowed to occupy only its own independent chair.
        own_seat = npc.get('seat_id') if npc.get('pose') == 'sit' else None
        filtered = data['collision_rects'] + [part for c in data.get('chairs',[]) if c['id'] != own_seat for part in (c['collision_rects']+[c['seat_block_rect']])]
        assert not any(intersects(foot,r) for r in filtered),(mid,npc['id'],'feet overlap unrelated furniture')
        if own_seat:
            matches = [c for c in data['chairs'] if c['id']==own_seat and c.get('occupied_by')==npc['id']]
            assert len(matches)==1,(mid,npc['id'],'unbound seat')
            assert npc['position']==matches[0]['seat_anchor'],(mid,npc['id'],'seat position')
        # A moving NPC must also have a little clearance to keep its body
        # from appearing inside shelves even with feet on valid floor.
        if npc.get('behavior')=='utility':
            visual=(x-21,y-16,42,32)
            assert not any(intersects(visual,r) for r in solid),(mid,npc['id'],'visual safety margin')
            x0,y0,x1,y1=npc['area'];assert x0<=x<=x1 and y0<=y<=y1,(mid,npc['id'],'home outside area')
    for chair in data.get('chairs',[]):
        image=ROOT/chair['image']
        assert image.is_file(),chair
        alpha=Image.open(image).convert('RGBA')
        assert alpha.getpixel((0,0))[3]==0
        assert alpha.getchannel('A').getbbox() is not None
assert maps['item_shop']['npcs'][0]['position'][1] < 391
assert maps['weapon_shop']['npcs'][0]['position'][1] < 392
berk=next(n for n in maps['item_shop']['npcs'] if n['id']=='berk')
assert 650<=berk['position'][0]<=970
print('PASS: all 16 NPC feet outside 7-map furniture solids; roaming NPC visual margin; chairs RGBA')

class Event:
    def __init__(self,typ,key=None,button=None,pos=None):
        self.type=typ;self.key=key;self.button=button;self.pos=pos
class Pygame:
    K_TAB=1; K_ESCAPE=2; K_BACKSPACE=3; K_i=4;K_c=5;K_k=6;K_m=7;K_h=8
    MOUSEBUTTONDOWN=10;MOUSEMOTION=11
pg=Pygame()
source=(ROOT/'ui/player_menu.py').read_text(encoding='utf-8')
tree=ast.parse(source)
node=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='PlayerMenu')
ns={'pygame':pg}
exec(compile(ast.Module(body=[node],type_ignores=[]),'ui/player_menu.py','exec'),ns)
menu=ns['PlayerMenu'].__new__(ns['PlayerMenu'])
menu.opened=False;menu.tab=-1;menu.hover=-1
class Inv:
    def __init__(self):
        self.back_requested=False;self.closed=False
        self.manager=self
    def reload(self):pass
    def handle_key(self,k):return False
inv=Inv();menu.inventory_panel=inv
menu.open()
assert menu.opened and menu.tab==-1
menu.handle_key(pg.K_i)
assert menu.tab==1
menu.handle_key(pg.K_ESCAPE)
assert menu.opened and menu.tab==-1
menu.handle_key(pg.K_c)
assert menu.tab==0
menu.handle_key(pg.K_ESCAPE)
assert menu.tab==-1 and menu.opened
menu.handle_key(pg.K_TAB)
assert not menu.opened and menu.tab==-1
menu.open()
assert menu.tab==-1,'Opening Tab from world must always show parent menu'
menu.open(1)
inv.back_requested=True
menu.return_from_inventory()
assert menu.tab==-1 and not inv.back_requested
print('PASS: Tab opens parent; Back/Esc from each child return home; close resets UI')
