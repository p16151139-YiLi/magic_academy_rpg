"""Pure regression: fade the PLAYER, never furniture or collision."""
import hashlib,json,sys,ast
from pathlib import Path
R=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(R))
from systems.occlusion_fade import should_fade,ease_alpha,player_visual_box
maps={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in (R/'data/maps').glob('*.json')}
colliders=json.loads((R/'tests/v987_collision_geometry_baseline.json').read_text(encoding='utf-8'))
count=0
for mid,m in maps.items():
 payload={k:m.get(k) for k in ('collision_rects','chairs')}
 payload['furniture']=[{k:v for k,v in f.items() if k not in ('fade_when_overlapping','fade_alpha','fade_category')}
                       for f in m.get('furniture',[])]
 h=hashlib.sha256(json.dumps(payload,sort_keys=True,ensure_ascii=False).encode('utf-8')).hexdigest()
 assert h==colliders[mid],mid
 for f in m.get('furniture',[]):
  if f.get('fade_when_overlapping'):
   assert f['fade_category']=='tall_solid_object' and (R/f['image']).is_file()
   count+=1
  if any(key in f['id'] for key in ('desk','table','counter','bench')):
   assert not f.get('fade_when_overlapping',False),f['id']
 for c in m.get('chairs',[]): assert not c.get('fade_when_overlapping',False)
assert count>=20,count
shelf=next(f for f in maps['academy_library']['furniture'] if f['id']=='library_rear_island_left')
x=shelf['x']+shelf['width']//2;y=shelf['depth_y']-76
assert should_fade(shelf,(x-12,y-9,24,18))
assert not should_fade(shelf,(x-12,shelf['depth_y']+10,24,18))
assert not should_fade(shelf,(shelf['x']-220,y,24,18))
assert player_visual_box((100,90,24,18))==(64,19,96,96)
alpha=255
for _ in range(60): alpha=ease_alpha(alpha,True,1/60,128)
assert alpha==128
for _ in range(60): alpha=ease_alpha(alpha,False,1/60,128)
assert alpha==255
source=(R/'systems/npc_shop_system.py').read_text(encoding='utf-8')
scene=(R/'scenes/game_scene.py').read_text(encoding='utf-8')
bridge=(R/'systems/player_world_bridge.py').read_text(encoding='utf-8')
for s in (source,scene,bridge):ast.parse(s)
# Correct mechanics: sprite NOT drawn during normal pass when translucent,
# and a SINGLE alpha layer is drawn AFTER foreground (but before game HUD).
assert "if not player_translucent:" in source
assert 'self.scene.player.draw(screen,camera_offset=(ox,oy))' in source
assert 'def draw_player_transparency_overlay' in source
assert 'layer.set_alpha(' in source
assert "scene.npc_shop._player_occlusion_alpha=255.0" in bridge
assert scene.index('self.map_renderer.draw_foreground(')<scene.index('self.npc_shop.draw_player_transparency_overlay(screen)')
# Tall object source is drawn unchanged; do not restore the previous fixture fade.
fn=source[source.index('    def _draw_tall_object('):source.index('    def draw_npcs(',source.index('    def _draw_tall_object('))]
assert 'screen.blit(image,' in fn
assert 'set_alpha(' not in fn
assert '_tall_object_opacity' not in fn
print(f'PASS V989: {count} high-object player-fade triggers, seven unchanged map colliders, desk/chairs excluded, single player overlay drawn above foreground')
