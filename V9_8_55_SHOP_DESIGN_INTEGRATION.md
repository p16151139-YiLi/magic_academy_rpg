# V9.8.55 — 紫金星輝魔法道具店整合

## 設計與整合
- 新背景由生成圖轉成 1672×941，已直接設定為 `item_shop` 的 ground/background。
- 背景不含 NPC 或玩家；艾琳仍使用 `assets/characters/npcs/independent/item_shop_witch_counter_v9838.png` 的獨立透明 PNG。
- 玩家沿用原本 `balanced_mage` 動畫與控制系統。
- 艾琳以 75px 素材高度繪製，櫃台後緣 y=296 遮住 5px，實際露出 70px；玩家完整站姿基準 90px。
- 艾琳互動錨點移到櫃台前方地毯 `[836,620]`，保留 `item_shop` 對話與商品介面。
- 柏克保留為獨立訪客，移到右側展示桌之間的開放走道。
- `collision_rects` 與 16px collision grid 依新背景重新建立；保留原本商店出口到大廳。
- 其他五張地圖 JSON 未修改。

## 驗證狀態
- 已執行純靜態素材、比例、碰撞與路徑檢查。
- 真正 Pygame/SDL `GameScene.draw()` 驗收腳本：`tools/capture_v9855_shop_real_sdl.py`。
- Colab 執行需安裝 `pygame-ce` 與繁中字型；本建置環境沒有 Pygame，故未宣稱已取得實機截圖或通過 SDL 驗收。
- `tools/render_v9855_shop_asset_placement_preview.py` 只產生素材位置預覽，檔名含 `NOT_SDL`，不能當作實機截圖。
