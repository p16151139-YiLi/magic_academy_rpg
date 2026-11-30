"""Pure static regression for seated NPC facing, AI exclusion and release version."""
from pathlib import Path
import ast, json
ROOT=Path(__file__).resolve().parents[1]
src=(ROOT/'systems/npc_shop_system.py').read_text(encoding='utf-8')
assert "if npc.get('pose') == 'sit':" in src
assert src.index("if npc.get('pose') == 'sit':") < src.index("elif npc.get('behavior')=='utility':")
assert "direction=seat['facing']" in src
assert "if n.get('behavior')=='utility' and n.get('pose')!='sit'" in src
assert "if npc.get('pose') == 'sit' and direction == 'up':" in src
chair=(ROOT/'systems/chair_system.py').read_text(encoding='utf-8')
assert 'pygame.Rect(13, 48, 57, 10)' in chair
assert 'pygame.Rect(13, 58, 14, 30)' in chair
assert 'pygame.Rect(55, 58, 15, 30)' in chair
assert 'pygame.Rect(13, 17, 57, 54)' not in chair
manifest=json.loads((ROOT/'data/release_manifest.json').read_text(encoding='utf-8'))
game=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
assert manifest['version'] in game
for p in ROOT.rglob('*.py'): ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('PASS V9.7.5 seated direction priority, AI exclusion, lower-only chair occlusion, manifest/build-tag consistency')
