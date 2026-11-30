"""Guard the shared NPC visible-height contract without pinning a release number."""
from pathlib import Path
import ast,json,re
ROOT=Path(__file__).resolve().parents[1]
lib=(ROOT/'systems/npc_sprite_library.py').read_text(encoding='utf-8')
manifest=json.loads((ROOT/'data/release_manifest.json').read_text(encoding='utf-8'))
config=json.loads((ROOT/'project_config.json').read_text(encoding='utf-8'))
tree=ast.parse(lib)
height=None
for node in tree.body:
    if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='TARGET_VISIBLE_HEIGHT' for t in node.targets):
        height=ast.literal_eval(node.value); break
assert height==94,('canonical NPC visible height changed unexpectedly',height)
assert manifest['npc_scale'].startswith('standing and seated visible height 94px')
assert config['version']==manifest['version'].removeprefix('V')
for test_name in ('test_v9_5_pygame_runtime.py','test_v9_6_3_visual_runtime.py'):
    source=(ROOT/'tests'/test_name).read_text(encoding='utf-8')
    assert 'TARGET_VISIBLE_HEIGHT' in source,(test_name,'must use canonical target')
    assert '67 <= bbox.height <= 85' not in source
    assert '79<=h<=93' not in source
print('PASS NPC height contract: canonical 94px target, config/manifest versions aligned, all SDL height checks use shared constant')
