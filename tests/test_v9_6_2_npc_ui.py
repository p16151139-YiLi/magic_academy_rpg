"""V9.6.2 regression against recurring in-furniture NPC positions and UI drawing regression.
Can run without pygame; full SDL scene smoke stays in the Colab checks.
"""
from pathlib import Path
import json, ast
ROOT=Path(__file__).resolve().parents[1]

def box_hit(npc,box):
    x,y=npc['position']; a,b,w,h=box
    return x-12<a+w and x+12>a and y-9<b+h and y+9>b

for map_id in ('academy_library','item_shop','weapon_shop'):
    data=json.loads((ROOT/'data/maps'/f'{map_id}.json').read_text(encoding='utf-8'))
    colliders=data['collision_rects']+[part for c in data.get('chairs',[]) for part in (c['collision_rects']+[c['seat_block_rect']])]
    for npc in data['npcs']:
        if npc.get('behavior')!='stationary' or npc.get('requires_quest'):
            continue
        if npc.get('pose')=='sit':
            seat_id=npc.get('seat_id')
            chair=next((c for c in data.get('chairs',[]) if c['id']==seat_id),None)
            assert chair is not None and chair.get('occupied_by')==npc['id'] and npc['position']==chair['seat_anchor'],(map_id,npc['id'],'unsupported/unbound seat')
            continue
        assert not any(box_hit(npc,r) for r in colliders),(map_id,npc['id'],'feet inside furniture')
        assert npc.get('interaction_radius',0)>=90,(map_id,npc['id'],'unreachable dialogue')

library=json.loads((ROOT/'data/maps/academy_library.json').read_text(encoding='utf-8'))
selena=next(n for n in library['npcs'] if n['id']=='selena')
assert selena['pose']=='sit' and selena['seat_id']=='academy_library_seat_01'
assert (ROOT/'assets/characters/npcs/npc_selena_sitting_down_v969.png').is_file(), 'librarian needs regenerated full-body seated art'
assert selena['sprite']=='npc_selena' and selena.get('dialogue_profile')=='selena'
for store,npc_id in [('item_shop','erin'),('weapon_shop','grant')]:
    d=json.loads((ROOT/'data/maps'/f'{store}.json').read_text(encoding='utf-8'))
    npc=next(n for n in d['npcs'] if n['id']==npc_id)
    assert npc['shop']==store
    assert npc['draw_depth']==npc['position'][1]

menu=(ROOT/'ui/player_menu.py').read_text(encoding='utf-8')
scene=(ROOT/'scenes/game_scene.py').read_text(encoding='utf-8')
npc=(ROOT/'systems/npc_shop_system.py').read_text(encoding='utf-8')
for string in ('return_from_inventory','self.inventory_panel.draw','self._shade_surface','self._template_scaled'):
    assert string in menu, string
for string in ('self._draw_stage', 'self._last_draw_traceback', 'self.npc_shop.draw_npcs', 'self.player_menu.draw'):
    assert string in scene, string
assert 'self._fade_cache.get(cache_key)' in npc
for f in ROOT.rglob('*.py'):
    ast.parse(f.read_text(encoding='utf-8'), filename=str(f))
print('PASS V9.6.2: NPC solids and seating, preserved dialogues/shops, cached UI/occlusion buffers, stage-aware render errors')
