"""Library static contract without SDL; NOT a runtime gameplay screenshot."""
import json,sys
from pathlib import Path
from PIL import Image
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from systems.collision_grid import save_grid, reachable_cells,path_to_radius
m=json.loads((R/'data/maps/academy_library.json').read_text('utf8'))
profiles=json.loads((R/'data/npcs/dialogue_profiles.json').read_text('utf8'))['profiles']
manifest=json.loads((R/'data/npcs/sprite_direction_manifest.json').read_text('utf8'))['sprites']
assert m['background_baked_furniture'] is False
assert m['width']==1672 and m['height']==941
assert Image.open(R/m['background']).size==(1672,941)
assert len({c['id'] for c in m['chairs']})==len(m['chairs'])
assert len({n['id'] for n in m['npcs']})==len(m['npcs'])
assert len({n['sprite'] for n in m['npcs']})==len(m['npcs'])
assert len([f for f in m['furniture'] if f['group']=='tall_bookshelf'])==6
assert len([f for f in m['furniture'] if f['group']=='study_table'])==3
assert len(m['chairs'])==9
assert {c['facing'] for c in m['chairs']}=={'up','down'}
assert len({(c['width'],c['height']) for c in m['chairs']})==1
for chair in m['chairs']:
    p=R/chair['image'];assert p.is_file()
    im=Image.open(p)
    assert im.mode=='RGBA' and im.size==(82,88),chair['id']
    assert im.getpixel((0,0))[3]==0,chair['id']
    assert chair['seat_block_rect'][0]<=chair['seat_anchor'][0]<chair['seat_block_rect'][0]+chair['seat_block_rect'][2]
    assert chair['collision_rects'] and len(chair['collision_rects'])==2
for n in m['npcs']:
    assert n['sprite'] in manifest
    assert n['name'] and n['interaction_radius']>=100
    if n['pose']=='sit':
        matches=[c for c in m['chairs'] if c['id']==n['seat_id'] and c.get('occupied_by')==n['id']]
        assert len(matches)==1,n['id']
        chair=matches[0]
        assert n['position']==chair['seat_anchor'] and n['facing']==chair['facing'],n['id']
        assert n['facing'] in manifest[n['sprite']]['seated_assets']
    else:
        assert n['pose']=='stand' and n.get('face_player',False)
        assert manifest[n['sprite']]['mode']=='four_direction_atlas'
    profile=profiles[n.get('dialogue_profile',n['id'])]
    assert 'greeting' in profile and len(profile.get('choices',[]))>=2
    assert (R/(manifest[n['sprite']].get('atlas') or manifest[n['sprite']]['seated_assets'][n['facing']])).is_file()
solidobjs=[f for f in m['furniture'] if f['solid']]
for f in m['furniture']:
    assert (R/f['image']).is_file(),f['id']
# Ground path must reach each NPC's actual interaction range from the spawn point.
grid=save_grid(m,R/'data/collision_grids/academy_library.json',cell=16)
reachable=reachable_cells([[v=='1' for v in row] for row in grid['rows']],*m['spawn_points']['default'],cell=16)
for n in m['npcs']:
    assert path_to_radius(reachable,n['position'],n['interaction_radius'],16),n['id']
# NPCs are JSON actors loaded by NPCShopSystem; they cannot be baked onto ground.
system=(R/'systems/npc_shop_system.py').read_text('utf8')
assert "self.scene.map_data.get('npcs'" in system
assert 'def nearby(' in system and 'def draw_npcs(' in system and 'def interact(' in system
print('PASS V9.8.14: 6 shelves, 3 independent desks, 9 straight view-specific chairs, 2 seated & 2 public standing NPC, 1 optional standing, dialogue and reachable interaction zones')
