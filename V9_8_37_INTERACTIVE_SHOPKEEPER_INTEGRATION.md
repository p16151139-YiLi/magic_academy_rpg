# V9.8.37 商店互動 NPC 真正整合紀錄

- **基底**：V9.8.36，未更動其他六張地圖、劇情與購物系統。
- **背景**：保留 `item_shop_v9836_no_book.png`：櫃台中央沒有書本也沒有 NPC；沒有使用任何含 NPC 的整張 AI 合成商店圖當遊戲背景。
- **角色**：使用之前已獨立生成的 `紫金魔法学院女巫店主.png`，不是從完整地圖裁出。獨立原圖儲存在 `assets/characters/npcs/independent/item_shop_witch_standalone_source_v9837.png`；遊戲用依照原始比例等比縮放的 `item_shop_witch_front_v9837.png`。
- **遊戲資料**：艾琳 `erin` 的角色 ID、購物服務與對話保留；換成 `npc_item_shop_witch_independent_v9837` 的 `front_static_png` 獨立角色。
- **互動**：玩家靠近櫃台後按 E，維持原本 `NPCShopSystem.interact()` → 對話 → `shop` 選項 → 商品購買。互動半徑 188 世界像素；沒有將角色畫死進背景。
- **遮擋**：站位（836,349），NPC 只顯示在櫃台桌面的遮擋線 y=311 以上，前方櫃台本身仍屬原背景；不額外疊一張櫃台。
- **碰撞**：補上櫃台六段物理阻擋，保持入口與中央通道暢通；其他背景家具碰撞仍須後續獨立驗證。
- **測試**：地圖及素材存在性、七張地圖內容保留、透過 SDL-free pygame.Vector2 替身直接執行原始 NPCShopSystem 的 nearby → interact → shop 選項操作（互動通過）、E 鍵處理程式關聯、24×18 腳部碰撞取樣、出生點至櫃台／出口靜態可達性、P​​ython 語法檢查。
- **限制**：此工作環境無法安裝或執行 Pygame；docs 的 PNG 是用當前遊戲資產＋地圖座標進行的配置檢查，**不是** Pygame 執行截圖，實際 E 鍵操作、UI 與播放時遮擋尚待在遊戲執行環境驗收。
