"""Graphics-free regression: hall imagery is scheduled rather than synchronously
loaded in one update; old MapRenderer.load remains compatible with test/tools.
"""
import ast
import sys
import types
from pathlib import Path
from PIL import Image
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))

pg = types.ModuleType('pygame')
pg.error = type('PygameError', (Exception,), {})
pg.display = types.SimpleNamespace(get_surface=lambda: object())
pg.draw = types.SimpleNamespace(rect=lambda *args, **kwargs: None)
image_calls = []
class DummyImage:
    def __init__(self, path):
        with Image.open(path) as im:
            self.size = im.size
    def convert_alpha(self): return self
    def get_size(self): return self.size
class ScaledImage:
    def __init__(self,size): self.size=size
    def get_size(self): return self.size
pg.transform = types.SimpleNamespace(scale=lambda image,size: ScaledImage(size))
pg.image = types.SimpleNamespace(load=lambda p: (image_calls.append(p), DummyImage(p))[1])
sys.modules['pygame'] = pg
from systems.map_manager import MapManager
from systems.map_renderer import MapRenderer
manager = MapManager(root)
renderer = MapRenderer(root)
info = manager.load_map('academy_hall')
renderer.begin_load(info)
assert renderer.loading and renderer.load_progress == 0
assert len(image_calls) == 0, 'begin_load must NOT decode any image'
steps = 0
while renderer.loading:
    before = len(image_calls)
    renderer.step_load()
    assert len(image_calls) - before <= 1, 'only one image may be decoded in one frame'
    steps += 1
    assert steps < 100
assert renderer.map_data['id'] == 'academy_hall'
assert renderer.ground is not None
assert len(renderer.occluders) == len(info['occluders'])
assert len(renderer.decals) == len(info['decals'])
assert steps >= 10, 'hall images should be streamed across many frames'

# No rewrite of original API: tooling and other tests can still load synchronously.
image_calls.clear()
renderer.load(manager.load_map('academy_entrance'))
assert renderer.ground is not None and not renderer.loading
assert renderer.map_data['id'] == 'academy_entrance'

# Verify real GameScene update/draw route uses loading phase and does not call the
# old synchronous map renderer method at the moment of transition.
source = (root/'scenes/game_scene.py').read_text(encoding='utf8')
cls = next(n for n in ast.parse(source).body if isinstance(n, ast.ClassDef) and n.name == 'GameScene')
methods = {n.name:n for n in cls.body if isinstance(n, ast.FunctionDef)}
for method in ('ensure_map_loaded','draw_loading','update','_draw_game_world','handle_event'):
    assert method in methods, method
ensure = ast.get_source_segment(source,methods['ensure_map_loaded'])
assert '.begin_load(' in ensure and '.step_load(' in ensure
assert '.sprites.preload(' in ensure, 'NPC sprites must be staged through the pose-aware preload API'
queue_source = ast.get_source_segment(source, methods['_build_npc_preload_queue'])
assert 'seat_for_npc' in queue_source and "pose in ('stand', 'roam')" in queue_source, 'seated and roaming NPCs must be routed to their correct asset loaders'
assert '.load(' not in ensure, 'render should not synchronously load complete map'
update = ast.get_source_segment(source,methods['update'])
assert 'if not self.map_loaded' in update and 'self.ensure_map_loaded()' in update
print('PASS V9.4.2 regression: hall assets + pose-aware NPC assets stream across frames, old synchronous API retained')
