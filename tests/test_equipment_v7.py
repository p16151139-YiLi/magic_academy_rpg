"""Actual save-backed equip/unequip regression without Pygame dependencies."""
import json,shutil,tempfile
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import systems.inventory_manager as inventory_manager
with tempfile.TemporaryDirectory() as d:
    tmp=Path(d)
    (tmp/'data/player').mkdir(parents=True)
    (tmp/'data/items').mkdir(parents=True)
    for name in ('data/items/item_database.json','data/player/inventory.json','data/player/player_data.json'):
        shutil.copy2(ROOT/name,tmp/name)
    inventory_manager.ROOT=tmp
    manager=inventory_manager.InventoryManager()
    item='apprentice_staff'
    assert manager.add_item(item,1),manager.last_message
    count=manager.get_item_count(item)
    assert manager.equip_item(item),manager.last_message
    assert manager.get_equipped_item('weapon')==item
    assert manager.get_item_count(item)==count-1
    assert manager.unequip_item('weapon'),manager.last_message
    assert manager.get_equipped_item('weapon') is None
    assert manager.get_item_count(item)==count
    manager.reload()
    assert manager.get_equipped_item('weapon') is None
    assert manager.get_item_count(item)==count
    assert not manager.unequip_item('weapon')
    print('PASS: equip, unequip, restore exact item quantity, reload persistent inventory')
