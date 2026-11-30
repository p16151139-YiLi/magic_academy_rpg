"""Regression: loading/draw exceptions must remain actionable, not trap the player.
No display is needed; the method is exercised with the existing V9 input shim.
"""
from pathlib import Path
from types import SimpleNamespace
import ast,runpy
ROOT=Path(__file__).resolve().parents[1]
base=runpy.run_path(str(ROOT/'tests/test_v9_1_hall_entry.py'))
pg=base['pg']
pg.K_r=114
pg.K_BACKSPACE=8
pg.KEYDOWN=4000
pg.KEYUP=4001
pg.MOUSEBUTTONDOWN=4002
pg.MOUSEMOTION=4003
source=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
tree=ast.parse(source)
klass=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name=='GameScene')
node=next(x for x in klass.body if isinstance(x,ast.FunctionDef) and x.name=='handle_event')
namespace={'pygame':pg}
exec(compile(ast.Module(body=[node],type_ignores=[]),'game_scene.py','exec'),namespace)
handle=namespace['handle_event']
key=lambda k: SimpleNamespace(type=pg.KEYDOWN,key=k,unicode='',repeat=0)

# Recover from a failed world drawing without throwing away player menu state.
menu=SimpleNamespace(opened=True,close=lambda:None)
def close():menu.opened=False
menu.close=close
scene=SimpleNamespace(map_loaded=True,_draw_error="ValueError('bad draw')",player_menu=menu)
assert handle(scene,key(pg.K_ESCAPE)) is None
assert not scene._draw_error and not menu.opened
scene._draw_error='ValueError synthetic'
assert handle(scene,key(pg.K_r)) is None
assert not scene._draw_error
scene._draw_error='ValueError synthetic'
assert handle(scene,key(pg.K_ESCAPE))=='title'

# A bad asset must not endlessly restart decoding; R clears the state.
scene=SimpleNamespace(map_loaded=False,_load_error='Missing NPC art',
                      _loading_map_ref='prior',_loading_npc_queue=['npc_old'])
assert handle(scene,key(pg.K_r)) is None
assert scene._load_error=='' and scene._loading_map_ref is None
assert scene._loading_npc_queue==[]
scene._load_error='Missing NPC art'
assert handle(scene,key(pg.K_ESCAPE))=='title'

assert 'self.draw_recovery_screen()' in source
assert 'if self._load_error:' in source
print('PASS V9.5.1: drawing error Esc returns out of panel, R retries, broken asset loading does not trap user')
