"""Mandatory real SDL regression: each roaming NPC starts with its map-facing direction."""
import os,sys,json
os.environ.setdefault('SDL_VIDEODRIVER','dummy');os.environ.setdefault('SDL_AUDIODRIVER','dummy')
import pygame
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
pygame.init();pygame.display.set_mode((64,64))
from systems.npc_ai.ai_controller import Agent
valid={'down','left','right','up'}
checked=[]
for p in (ROOT/'data/maps').glob('*.json'):
    data=json.loads(p.read_text(encoding='utf-8'))
    for npc in data.get('npcs',[]):
        if npc.get('behavior')!='utility' or npc.get('pose')=='sit':
            continue
        agent=Agent(npc,p.stem,npc['position'])
        expected=npc.get('facing','down')
        assert expected in valid,(p.stem,npc['id'],expected)
        assert agent.direction==expected,(p.stem,npc['id'],'initial facing mismatch',agent.direction,expected)
        assert agent.moving is False,(p.stem,npc['id'],'must start idle')
        checked.append((p.stem,npc['id'],expected))
# Explicitly guard the previously missed guard case (map-authored left-facing).
guard=next(x for x in checked if x[1]=='guard')
assert guard[2]=='left',guard
pygame.quit()
print('PASS real SDL V9.7.5: all roaming NPCs preserve map-authored facing before their first AI tick:',checked)
