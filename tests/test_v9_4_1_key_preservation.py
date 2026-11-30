"""V9.4.1: preserve all V9.2 Back/Close actions and V9.4 input fixes.
Logic regression without pygame rendering; visual mouse targets are checked
by the original Pygame smoke test in Colab.
"""
import ast
from pathlib import Path
from types import SimpleNamespace
import runpy
ROOT=Path(__file__).resolve().parents[1]
pg=runpy.run_path(str(ROOT/'tests/test_v9_1_hall_entry.py'))['pg']
for i,name in enumerate(('K_TAB','K_ESCAPE','K_BACKSPACE','K_i','K_c','K_k','K_m','K_h','K_u','K_1','K_2','K_3','K_4','K_5','K_6','K_RETURN','K_SPACE','K_UP','K_DOWN','K_LEFT','K_RIGHT','K_w','K_s','K_e','K_a','K_d')):
    if not hasattr(pg,name):setattr(pg,name,5000+i)
pg.KEYDOWN=101;pg.KEYUP=102
for i in range(1,7):setattr(pg, 'K_'+str(i), 48+i)

def method(path,klass,name):
    tree=ast.parse((ROOT/path).read_text('utf8'))
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==klass)
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    ns={'pygame':pg}
    exec(compile(ast.Module(body=[fn],type_ignores=[]),str(path),'exec'),ns)
    return ns[name]

back=method('ui/player_menu.py','PlayerMenu','return_from_inventory')
key=method('ui/player_menu.py','PlayerMenu','handle_key')
closed=[]
inv=SimpleNamespace(back_requested=False,closed=False,handle_key=lambda k:False)
menu=SimpleNamespace(opened=True,tab=1,inventory_panel=inv,
                     return_from_inventory=lambda:back(menu),
                     return_home=lambda:setattr(menu,'tab',-1),
                     open=lambda tab:setattr(menu,'tab',tab),
                     close=lambda:closed.append('close'))
for k in (pg.K_ESCAPE,pg.K_BACKSPACE,pg.K_i):
    menu.tab=1;menu.opened=True
    assert key(menu,k)
    assert (menu.tab,menu.opened)==(-1,True) and not closed, (k,menu.tab)
menu.tab=1;menu.opened=True
assert key(menu,pg.K_TAB) and closed==['close']
closed.clear()
menu.tab=0;menu.opened=True
assert key(menu,pg.K_ESCAPE) and menu.tab==-1 and not closed
assert key(menu,pg.K_ESCAPE) and closed==['close']

# GameScene keyboard routing: hotkeys never reach world when an overlay exists.
game_key=method('scenes/game_scene.py','GameScene','_game_key')
world=[]; shop=[]
menu.opened=True; menu.handle_key=lambda k: world.append(('menu',k)) or True
obj=SimpleNamespace(player_menu=menu, npc_shop=SimpleNamespace(shop=None,dialogue=None,
    handle_key=lambda k:shop.append(k)), quickbar=SimpleNamespace(KEYS=(pg.K_1,pg.K_2,pg.K_3,pg.K_4,pg.K_5,pg.K_6),use=lambda i:world.append(('quickbar',i))),
    player_world=SimpleNamespace(find_nearby_exit=lambda:world.append('exit'),interact=lambda:world.append('interact')))
assert game_key(obj,pg.K_e)
assert world==[('menu',pg.K_e)]
menu.opened=False;obj.npc_shop.shop='item_shop'
assert game_key(obj,pg.K_ESCAPE)
assert shop==[pg.K_ESCAPE] and world==[('menu',pg.K_e)]
obj.npc_shop.shop=None
assert game_key(obj,pg.K_3)
assert world[-1]==('quickbar',2)

# Fallback polls rising edges; events routed through KEYDOWN suppress duplicates.
poll=method('scenes/game_scene.py','GameScene','_poll_keyboard')
pressed=set()
from collections import defaultdict
pg.key=SimpleNamespace(get_pressed=lambda:defaultdict(bool,{k:True for k in pressed}))
calls=[]
fake=SimpleNamespace(_previous_game_keys=set(),_handled_key_events=set(),
                     _e_keydown_seen=False,_game_key=lambda k:calls.append(k))
pressed.add(pg.K_e)
fake._handled_key_events.add(pg.K_e)
poll(fake)
assert not calls and fake._e_keydown_seen is False
poll(fake)
assert not calls
pressed.clear();poll(fake)
pressed.add(pg.K_e);poll(fake)
assert calls==[pg.K_e] and fake._e_keydown_seen
poll(fake)
assert calls==[pg.K_e]
print('PASS V9.4.1: Back/Close, shortcuts, NPC priority, E fallback de-duplication')
