"""V9.2 regression checks without pygame (logic only, not browser rendering).

Verify the actual foot-based approach rectangle, near/far E routing, browser
KEYUP fallback, character-free door click and scene transition.
"""
from pathlib import Path
from types import SimpleNamespace
import runpy, ast

root=Path(__file__).resolve().parents[1]
ns=runpy.run_path(str(root/'tests/test_v9_1_hall_entry.py'))
Rect=ns['Rect']; Vector2=ns['Vector2']; pg=ns['pg']
Bridge=ns['PlayerWorldBridge']; Scene=ns['DummyScene']; Player=ns['DummyPlayer']

scene=Scene()
bridge=Bridge.__new__(Bridge)
bridge.scene=scene
bridge.player=Player(835,400)
bridge.transition_cooldown=0
bridge.fade_alpha=0
bridge.message=''
bridge.message_timer=0
bridge.nearby_exit=None
bridge._interaction_prompt_rect=None
scene.player_world=bridge
exit_data=scene.map_manager.get_exits()[0]
assert exit_data['approach_rect']==[742,275,186,170]
assert bridge.is_player_near_exit(exit_data), 'At y400 visual door proximity must count'
assert bridge.find_nearby_exit()['id']=='to_hall'
assert bridge.interact() and scene.map_id=='academy_hall'

scene.map_id='academy_entrance'
scene.map_data=scene.map_manager.load_map(scene.map_id)
bridge.player.teleport(835,700)
bridge.transition_cooldown=0
assert not bridge.is_player_near_exit(scene.map_manager.get_exits()[0]), 'No remote teleport'
assert bridge.find_nearby_exit() is None

# Confirm the visible door can be clicked if the browser blocks keyboard focus.
Rect.move=lambda self,dx,dy: Rect(self.x+dx,self.y+dy,self.w,self.h)
Rect.width=property(lambda self:self.w)
scene.camera.x=scene.camera.y=0
bridge.player.teleport(835,400)
assert bridge.click_exit_artwork((835,180))
assert scene.map_id=='academy_hall', 'Door artwork click should transition'

# Run real GameScene.handle_event method in a tiny event shim. No mock route
# conditions: it must actually call _game_key(E) exactly once per E press.
source=(root/'scenes/game_scene.py').read_text(encoding='utf-8')
cls=next(x for x in ast.parse(source).body if isinstance(x,ast.ClassDef) and x.name=='GameScene')
handle=next(x for x in cls.body if isinstance(x,ast.FunctionDef) and x.name=='handle_event')
exec(compile(ast.Module(body=[handle],type_ignores=[]),'<GameScene.handle_event>','exec'),{'pygame':pg},scope:={})
fn=scope['handle_event']
pg.KEYDOWN=100;pg.KEYUP=101
called=[]
fake=SimpleNamespace(_e_keydown_seen=False,_handled_key_events=set(),
                     _game_key=lambda key: called.append(key))
fn(fake,SimpleNamespace(type=pg.KEYDOWN,key=pg.K_e,unicode='e',repeat=0))
assert called==[pg.K_e]
fn(fake,SimpleNamespace(type=pg.KEYUP,key=pg.K_e))
assert called==[pg.K_e], 'KEYUP must not duplicate the original E'
called.clear()
fn(fake,SimpleNamespace(type=pg.KEYUP,key=pg.K_e))
assert called==[pg.K_e], 'KEYUP fallback should handle a lost browser KEYDOWN'
print('PASS V9.2: foot approach, E transition, far rejection, door click, KEYUP fallback')
