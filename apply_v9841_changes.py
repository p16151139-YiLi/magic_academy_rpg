"""V9.8.41 patch finalize: run in the GAME PROJECT root after extracting patch."""
from pathlib import Path
import json
R=Path(__file__).resolve().parent
assert (R/'data/maps/academy_hall.json').is_file(), 'Please run from project root'
assert (R/'data/maps/item_shop.json').is_file(), 'Project data missing'
for rel in ['data/maps/forest_outskirts.json', 'data/collision_grids/forest_outskirts.json', 'assets/maps/backgrounds/forest_outskirts.png', 'assets/maps/furniture/forest_tree.png', 'assets/maps/portals/portal_forest.png', 'assets/maps/forest/.gitkeep']:
 p=R/rel
 if p.is_file():
  p.unlink()
  print('Deleted retired forest asset:',rel)
forest=R/'assets/maps/forest'
if forest.is_dir() and not any(forest.iterdir()):forest.rmdir()
portal=json.loads((R/'data/portals/portal_destinations.json').read_text('utf-8'))
assert all(p.get('target')!='forest_outskirts' for p in portal['portals'])
assert len(list((R/'data/maps').glob('*.json')))==6
print('V9.8.41 patch applied: six maps, old grass map removed.')
