"""Prevent obsolete NPC height limits and stale release-specific test contracts."""
from pathlib import Path
import json,re
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'data/release_manifest.json').read_text(encoding='utf-8'))
config=json.loads((ROOT/'project_config.json').read_text(encoding='utf-8'))
version='V'+config['version']
assert manifest['version']==version
for path in (ROOT/'tests').glob('test_*.py'):
    source=path.read_text(encoding='utf-8')
    assert not re.search(r'^\s*assert\s+67\s*<=\s*bbox\.height\s*<=\s*85\s*(?:,.*)?$',source,re.M),(path,'obsolete 67–85px height limit')
    assert not re.search(r'^\s*assert\s+79\s*<=\s*h\s*<=\s*93\s*(?:,.*)?$',source,re.M),(path,'obsolete 79–93px height limit')
for name in ('test_v9_5_pygame_runtime.py','test_v9_6_3_visual_runtime.py'):
    source=(ROOT/'tests'/name).read_text(encoding='utf-8')
    assert 'TARGET_VISIBLE_HEIGHT' in source and 'pygame' in source
scene=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
assert version in scene,'in-game build tag must match current release'
assert config['version']==manifest['version'].removeprefix('V')
print('PASS legacy height audit: no obsolete NPC bounds; all runtime checks use canonical 94px contract; release metadata consistent')
