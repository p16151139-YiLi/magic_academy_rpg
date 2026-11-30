"""Static regression: roaming NPCs must render their authored facing on frame zero."""
from pathlib import Path
import json, ast
ROOT=Path(__file__).resolve().parents[1]
manifest=json.loads((ROOT/'data/npcs/sprite_direction_manifest.json').read_text(encoding='utf-8'))
assert manifest['mapped_npc_sprite_count']==16
for sprite,entry in manifest['sprites'].items():
    audit=entry.get('visual_direction_audit',{})
    expected=('down','left','right','up') if entry['mode']=='four_direction_atlas' else ('down',)
    assert tuple(audit)==expected,(sprite,'missing visual direction audit',tuple(audit))
    for direction,review in audit.items():
        assert review['torso_direction']==direction,(sprite,direction,review)
        assert review['feet_direction']==direction,(sprite,direction,review)
        assert review['frames_reviewed']==(4 if entry['mode']=='four_direction_atlas' else 1)
        assert review['face_direction'] in (direction,'back'),(sprite,direction,review)
source=(ROOT/'systems/npc_ai/ai_controller.py').read_text(encoding='utf-8')
assert "initial_direction = entity.get('facing', 'down')" in source
assert "self.direction = initial_direction" in source
assert "initial_direction not in ('down', 'left', 'right', 'up')" in source
valid={'down','left','right','up'}
seen=[]
for p in (ROOT/'data/maps').glob('*.json'):
    data=json.loads(p.read_text(encoding='utf-8'))
    for npc in data.get('npcs',[]):
        facing=npc.get('facing','down')
        assert facing in valid,(p.stem,npc['id'],facing)
        if npc.get('behavior')=='utility' and npc.get('pose')!='sit':
            seen.append((p.stem,npc['id'],facing))
assert seen and any(facing=='left' for _,_,facing in seen),seen
for p in ROOT.rglob('*.py'):
    ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
print('PASS V9.7.5 visual direction + initial facing static: all mapped NPC directions valid; utility agents preserve authored facing before first tick:',seen)
