
import copy
from pathlib import Path

from systems.inventory_manager import InventoryManager
from systems.save_store import read_json, write_json

ROOT = Path(__file__).resolve().parents[1]


class ItemService:
    def __init__(self, inventory=None):
        self.inventory = inventory or InventoryManager()
        self.player_path = (
            ROOT / "data/player/player_data.json"
        )

    def get_player(self):
        return read_json(self.player_path, {})

    def refresh(self):
        self.inventory.reload()
        return self.get_snapshot()

    def get_snapshot(self):
        return {
            "player": self.get_player(),
            "inventory": self.inventory.data,
            "equipment_bonuses":
                self.inventory.get_equipment_bonuses()
        }

    def give_item(self, item_id, amount=1):
        success = self.inventory.add_item(
            item_id, amount
        )
        return self.result(success)

    def take_item(self, item_id, amount=1):
        success = self.inventory.remove_item(
            item_id, amount
        )
        return self.result(success)

    def use_item(self, item_id):
        success = self.inventory.use_item(item_id)
        return self.result(success)

    def equip_item(self, item_id):
        success = self.inventory.equip_item(item_id)
        return self.result(success)

    def unequip_item(self, slot):
        success = self.inventory.unequip_item(slot)
        return self.result(success)

    def result(self, success):
        return {
            "success": bool(success),
            "message": self.inventory.last_message,
            "snapshot": self.get_snapshot()
        }

    def get_item_count(self, item_id):
        return self.inventory.get_item_count(item_id)

    def get_equipment_bonuses(self):
        return self.inventory.get_equipment_bonuses()

    def grant_starting_gold_once(self):
        """One-time migration from Phase 8's memory-only coins to the real player save."""
        player = self.get_player()
        if not player.get('phase8_wallet_initialized', False):
            player['gold'] = max(0, int(player.get('gold', 0))) + 500
            player['phase8_wallet_initialized'] = True
            write_json(self.player_path, player)
        return int(player.get('gold', 0))

    def buy_price(self, item_id):
        price = self.inventory.database.get(item_id, {}).get('buy_price')
        return price if type(price) is int and price > 0 else None

    def buy_item(self, item_id, price=None, *, amount=1):
        """All-or-nothing purchase; respects inventory capacity and real wallet."""
        listed_price = self.buy_price(item_id)
        if listed_price is None or (price is not None and price != listed_price):
            return {'success': False, 'message': '此物品未上架或價格已變更'}
        price = listed_price
        if type(amount) is not int or not 1 <= amount <= 99:
            return {'success': False, 'message': '交易數量不正確'}
        self.inventory.reload()
        player = self.get_player()
        gold = int(player.get('gold', 0))
        total = price * amount
        if gold < total:
            return {'success': False, 'message': '金幣不足'}
        before = copy.deepcopy(self.inventory.data)
        after = copy.deepcopy(before)
        if not self.inventory._add_to(after, item_id, amount):
            return {'success': False, 'message': '背包已滿'}
        updated = copy.deepcopy(player)
        updated['gold'] = gold - total
        if not self._save_trade(before, after, updated):
            return {'success': False, 'message': '儲存失敗，未完成購買'}
        return {'success': True, 'message': f'已購買 {self.inventory.database[item_id]["name"]} ×{amount}，花費 {total} 金幣',
                'gold': updated['gold'], 'count': self.inventory.get_item_count(item_id)}

    def sell_price(self, item_id):
        info = self.inventory.get_item_info(item_id)
        price = info.get('sell_price', 0)
        return price if type(price) is int and price > 0 else 0

    def sell_item(self, item_id, *, amount=1):
        if type(amount) is not int or not 1 <= amount <= 99:
            return {'success': False, 'message': '交易數量不正確'}
        self.inventory.reload()
        price = self.sell_price(item_id)
        if not price:
            return {'success': False, 'message': '這項物品無法出售'}
        name = self.inventory.get_item_info(item_id)['name']
        before = self.inventory.data
        after = copy.deepcopy(before)
        if not self.inventory._remove_from(after, item_id, amount):
            return {'success': False, 'message': '背包中沒有此物品'}
        if (not any(entry['item_id'] == item_id for entry in after['items'])
                and item_id not in after['equipment'].values()):
            after.get('weapon_rolls', {}).pop(item_id, None)
        total = price * amount
        updated = self.get_player()
        updated['gold'] = int(updated.get('gold', 0)) + total
        if not self._save_trade(before, after, updated):
            return {'success': False, 'message': '儲存失敗，未完成出售'}
        return {'success': True, 'message': f'已出售 {name} ×{amount}，獲得 {total} 金幣',
                'gold': updated['gold'], 'count': self.inventory.get_item_count(item_id)}

    def _save_trade(self, before, after, player):
        try:
            self.inventory._write_json(self.inventory.save_path, after)
            try:
                write_json(self.player_path, player)
            except Exception:
                self.inventory._write_json(self.inventory.save_path, before)
                raise
        except Exception:
            return False
        self.inventory.data = after
        return True
