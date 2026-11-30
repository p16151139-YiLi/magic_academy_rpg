# V9.8.38 獨立櫃台 NPC 素材與程式整合

- **底版**：V9.8.37 GitHub 正式包；未修改其他六張地圖。
- **角色**：直接使用使用者最後確認的原創透明 PNG，沒有從任何場景裁切或把 NPC 畫入商店背景。
- **背景**：維持 `item_shop_v9836_no_book.png`，原有櫃台和擺設不動，書本已由前版移除。
- **尺寸**：人物可見素材高度 127 世界像素，寬度 113 世界像素（等比縮放）；帽子和手臂保持原始比例。
- **位置**：NPC ID `erin`，腳部／站位錨點（836, 334），下緣遮擋線 world y=330；帽尖大約在 y=207。
- **繪製方式**：沿用正式程式 `NPCShopSystem.draw_npcs()` → `NPCSpriteLibrary.render()` 的 `clip_bottom_y`，**只繪製一次獨立角色**，不生成第二層櫃台或從背景裁切遮擋物。
- **互動**：保留 `erin` 商人 ID、對話資料、`NPCShopSystem.interact()` 與 `item_shop` 購物功能。
- **碰撞**：不變；原有櫃台 6 個碰撞分段不變。
- **檔案**：`assets/characters/npcs/independent/item_shop_witch_counter_v9838.png`；新增 manifest 鍵 `npc_item_shop_witch_counter_v9838`。
- **圖片說明**：`docs/shop_v9838` 是讀取專案背景和遊戲相同顯示座標／剪裁規則，使用 Pillow 產生的資產比對圖。**並非 Pygame 執行截圖**。
- **限制**：此環境未安裝 Pygame，實際互動鍵盤與鏡頭運行中的遮擋需在可執行 Pygame 的環境驗收。
