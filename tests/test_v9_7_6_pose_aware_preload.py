"""Static/data regression for pose-aware NPC asset preloading (V9.7.6)."""
from pathlib import Path
import ast, json, copy

ROOT = Path(__file__).resolve().parents[1]
game_source = (ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
sprite_source = (ROOT/'systems/npc_sprite_library.py').read_text(encoding='utf-8')

game_tree = ast.parse(game_source, filename='scenes/game_scene.py')
sprite_tree = ast.parse(sprite_source, filename='systems/npc_sprite_library.py')

def method(tree, class_name, method_name):
    cls = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == class_name)
    return next(node for node in cls.body if isinstance(node, ast.FunctionDef) and node.name == method_name)

queue_method = method(game_tree, 'GameScene', '_build_npc_preload_queue')
ensure_method = method(game_tree, 'GameScene', 'ensure_map_loaded')
preload_method = method(sprite_tree, 'NPCSpriteLibrary', 'preload')

queue_calls = [node for node in ast.walk(queue_method) if isinstance(node, ast.Call)]
assert any(isinstance(c.func, ast.Attribute) and c.func.attr == 'seat_for_npc' for c in queue_calls), 'seated direction must come from assigned chair'
assert any(isinstance(c.func, ast.Attribute) and c.func.attr == 'append' for c in queue_calls), 'preload tasks must be queued'
ensure_calls = [node for node in ast.walk(ensure_method) if isinstance(node, ast.Call)]
assert any(isinstance(c.func, ast.Attribute) and c.func.attr == 'preload' for c in ensure_calls), 'GameScene must use pose-aware preload API'
assert not any(isinstance(c.func, ast.Attribute) and c.func.attr == 'frames' for c in ensure_calls), 'GameScene must not force every NPC through standing atlas loader'
preload_calls = [node for node in ast.walk(preload_method) if isinstance(node, ast.Call)]
assert any(isinstance(c.func, ast.Attribute) and c.func.attr == '_seated_sprite' for c in preload_calls), 'sit pose must load dedicated seated PNG'
assert any(isinstance(c.func, ast.Attribute) and c.func.attr == 'frames' for c in preload_calls), 'stand/roam pose must load four-direction atlas'
assert "entry.get('mode')!='four_direction_atlas'" in sprite_source, 'seated-only guard in frames() must remain active'

# Execute the extracted pure-Python methods against small fakes. This checks
# routing behavior without requiring SDL in the local build environment.
def extracted_method(node):
    node = copy.deepcopy(node)
    node.decorator_list = []
    module = ast.Module(body=[node], type_ignores=[])
    namespace = {}
    exec(compile(module, '<extracted-method>', 'exec'), namespace)
    return namespace[node.name]

queue_fn = extracted_method(queue_method)
preload_fn = extracted_method(preload_method)
class QueueFake:
    def __init__(self):
        self.map_data = {'npcs': [
            {'id':'selena','sprite':'npc_selena','pose':'sit','seat_id':'chair_selena'},
            {'id':'guard','sprite':'npc_guard_cap','pose':'roam'},
            {'id':'isaac','sprite':'npc_isaac','pose':'stand'},
            {'id':'guard_copy','sprite':'npc_guard_cap','pose':'roam'},
        ]}
        self.npc_shop = type('ShopFake', (), {
            'seat_for_npc': lambda _self, npc: {'facing':'down','id':npc['seat_id']}
        })()
q = queue_fn(QueueFake())
assert q == [
    ('npc_selena','sit','down'),
    ('npc_guard_cap','stand','down'),
    ('npc_isaac','stand','down'),
], q
class PreloadFake:
    def _seated_sprite(self, name, direction): return ('seated',name,direction)
    def frames(self, name): return ('atlas',name)
fake = PreloadFake()
assert preload_fn(fake,'npc_selena','sit','down') == ('seated','npc_selena','down')
assert preload_fn(fake,'npc_guard_cap','roam','down') == ('atlas','npc_guard_cap')
assert preload_fn(fake,'npc_isaac','stand','down') == ('atlas','npc_isaac')
try:
    preload_fn(fake,'npc_selena','fly','down')
except ValueError:
    pass
else:
    raise AssertionError('unknown NPC pose must be rejected')

manifest = json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))
assert manifest['sprites']['npc_selena']['mode'] == 'seated_only'
assert 'down' in manifest['sprites']['npc_selena']['seated_assets']
for map_path in sorted((ROOT/'data/maps').glob('*.json')):
    data = json.loads(map_path.read_text(encoding='utf-8'))
    chairs = {c['id']: c for c in data.get('chairs', [])}
    class ActualMapFake:
        map_data = data
        npc_shop = type('ActualShopFake', (), {
            'seat_for_npc': lambda _self, npc: chairs[npc['seat_id']]
        })()
    actual_tasks = queue_fn(ActualMapFake())
    assert len(actual_tasks) <= len(data.get('npcs', [])), (map_path.name, actual_tasks)
    for npc in data.get('npcs', []):
        entry = manifest['sprites'][npc['sprite']]
        pose = npc.get('pose', 'stand')
        if pose == 'sit':
            chair = chairs[npc['seat_id']]
            assert chair['occupied_by'] == npc['id']
            assert chair['facing'] == npc['facing']
            assert chair['facing'] in entry.get('seated_assets', {}), (map_path.name, npc['id'], chair['facing'])
            assert (npc['sprite'], 'sit', chair['facing']) in actual_tasks, (map_path.name, npc['id'], actual_tasks)
        else:
            assert pose in ('stand', 'roam')
            assert entry['mode'] == 'four_direction_atlas' or (map_path.stem == 'item_shop' and npc['id'] == 'erin' and entry['mode'] == 'front_static_png'), (map_path.name, npc['id'], entry['mode'])
            assert (npc['sprite'], 'stand', 'down') in actual_tasks, (map_path.name, npc['id'], actual_tasks)

for path in ROOT.rglob('*.py'):
    if '__pycache__' not in path.parts:
        ast.parse(path.read_text(encoding='utf-8'), filename=str(path))

print('PASS V9.7.6 pose-aware preload: seated NPCs use dedicated pose assets; seated-only Selena never enters standing atlas loader; chair direction is authoritative')
