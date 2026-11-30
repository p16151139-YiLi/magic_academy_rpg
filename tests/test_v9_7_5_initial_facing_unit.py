"""Unit test for AI initial facing; uses a tiny Vector2 fallback if SDL is absent."""
from pathlib import Path
import json, sys, types
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
try:
    import pygame  # Real pygame-ce in Colab; no display is required for this constructor test.
except ImportError:
    class Vector2:
        def __init__(self, value):
            self.x=float(value[0]); self.y=float(value[1])
    pygame=types.SimpleNamespace(Vector2=Vector2)
    sys.modules['pygame']=pygame
from systems.npc_ai.ai_controller import Agent
checked=[]
for path in (ROOT/'data/maps').glob('*.json'):
    data=json.loads(path.read_text(encoding='utf-8'))
    for npc in data.get('npcs',[]):
        if npc.get('behavior')!='utility' or npc.get('pose')=='sit':
            continue
        agent=Agent(npc,path.stem,npc['position'])
        expected=npc.get('facing','down')
        assert agent.direction==expected,(path.stem,npc['id'],agent.direction,expected)
        assert agent.moving is False
        checked.append((npc['id'],expected))
assert ('guard','left') in checked
# Missing facing retains the documented down default.
assert Agent({'id':'default_direction'},'unit',(10,20)).direction=='down'
# Invalid map metadata fails loudly instead of selecting an unrelated sprite row.
try:
    Agent({'id':'bad_direction','facing':'diagonal'},'unit',(10,20))
except ValueError:
    pass
else:
    raise AssertionError('invalid initial facing must be rejected')
print('PASS V9.7.5 initial facing unit:',checked)
