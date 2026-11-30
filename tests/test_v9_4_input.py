"""V9.4 deterministic input-routing regression, no pygame renderer required."""
import ast
from pathlib import Path
from types import SimpleNamespace
import runpy

ROOT = Path(__file__).resolve().parents[1]
# Reuse the previous test's lightweight pygame-compatible Rect/vector shim.
base = runpy.run_path(str(ROOT/'tests/test_v9_1_hall_entry.py'))
pg = base['pg']
for key in ('K_BACKSPACE','K_RETURN','K_SPACE','K_UP','K_DOWN','K_LEFT','K_RIGHT','K_a','K_d','K_s','K_w','K_2','K_3','K_6'):
    setattr(pg,key,1900+len(pg.__dict__))
pg.KEYDOWN=4000;pg.KEYUP=4001;pg.MOUSEBUTTONDOWN=4002;pg.MOUSEMOTION=4003

def method(path, cls_name, name):
    source=(ROOT/path).read_text(encoding='utf-8')
    tree=ast.parse(source)
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name==cls_name)
    node=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name==name)
    scope={'pygame':pg}
    exec(compile(ast.Module(body=[node],type_ignores=[]),str(path),'exec'),scope)
    return scope[name]

route=method('scenes/game_scene.py','GameScene','_game_key')
event=method('scenes/game_scene.py','GameScene','handle_event')

# Strict priority: NPC/shop receives each mouse click only ONCE.
clicks=[]
npc=SimpleNamespace(shop='item_shop',dialogue=None,handle_event=lambda e:clicks.append(e),handle_key=lambda k:clicks.append(k))
menu=SimpleNamespace(opened=False)
obj=SimpleNamespace(npc_shop=npc,player_menu=menu,_e_keydown_seen=False,_handled_key_events=set(),
                    _game_key=lambda k:route(obj,k))
click=SimpleNamespace(type=pg.MOUSEBUTTONDOWN,button=1,pos=(600,300))
event(obj,click)
assert clicks==[click],f'Mouse click delivered {len(clicks)} times'
clicks.clear()
event(obj,SimpleNamespace(type=pg.KEYDOWN,key=pg.K_ESCAPE,unicode='',repeat=0))
assert clicks==[pg.K_ESCAPE], 'Esc must be received exactly once by shop'

# While bag is open, E or world hotkeys must not leak into map interactions.
world_called=[]
menu.opened=True
menu.handle_key=lambda k: True
npc.shop=None
obj.player_world=SimpleNamespace(find_nearby_exit=lambda:world_called.append('lookup'))
event(obj,SimpleNamespace(type=pg.KEYDOWN,key=pg.K_e,unicode='e',repeat=0))
assert world_called==[],world_called

# Menu clicks must be routed only to menu; never world UI.
menu_events=[]
menu.handle_event=lambda e:menu_events.append(e)
event(obj,click)
assert menu_events==[click]

# Inventory Back returns to the player menu; the separate Close returns to world.
menu_event=method('ui/player_menu.py','PlayerMenu','handle_event')
back=method('ui/player_menu.py','PlayerMenu','return_from_inventory')
status=SimpleNamespace(back_requested=False,closed=False,handle_event=lambda e,r: setattr(status,'back_requested',True))
closed=[]
player_menu=SimpleNamespace(opened=True,tab=1,set_layout=lambda:None,
                            inventory_panel=status, inventory_rect=lambda:None,
                            return_from_inventory=lambda:back(player_menu),
                            close=lambda:closed.append(True))
assert menu_event(player_menu,click)
assert player_menu.tab==-1 and player_menu.opened, 'Back must return to player menu'
assert not closed, 'Back must not close entire player menu'
assert not status.back_requested
# The close button still returns directly to the world.
player_menu.tab=1
status.handle_event=lambda e,r: setattr(status,'closed',True)
assert menu_event(player_menu,click)
assert closed==[True], 'Close must exit the overlay'

# Dedicated scene owns Esc: main must not bypass it with global scene switch.
main=(ROOT/'main.py').read_text(encoding='utf-8')
assert 'if event.key == pygame.K_ESCAPE:' not in main

# All key handlers parse and versions are unmistakable.
for path in ROOT.rglob('*.py'):
    if 'build' not in path.parts:
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))
game_source=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
manifest=__import__('json').loads((ROOT/'data/release_manifest.json').read_text(encoding='utf-8'))
release=manifest.get('version','')
assert release.startswith('V9.'), release
assert release in game_source, f'game build tag must match release manifest: {release}'
assert 'V9.7.1 FINAL CANDIDATE' not in game_source, 'stale release tag remains'
print(f'PASS {release}: NPC once, original Back/Close, world input priority, Esc, release tag')
