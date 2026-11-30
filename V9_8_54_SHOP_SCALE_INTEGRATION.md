# V9.8.54 商店場景整合／縮放校正

這個版本是真正替換遊戲 `item_shop` 地圖背景與 NPC／碰撞資料，不只是示意圖。

- 使用全新完整場景背景 `assets/maps/backgrounds/item_shop_v9854_player90_forward_counter_no_npc.png`（1672×941）。
- 依玩家站姿實際可見高度約 90px 設計場景家具比例。新中央櫃台 bbox 約 (494,376)-(1161,550)；前後通道與入口保留。
- 獨立女巫 `erin` 位於櫃台後方，使用既有透明角色 PNG，縮放後高 72px（只有上半身，與全身玩家不等高），遊戲以 clip y377 遮擋底部 2px；不畫進背景，也不疊另一張桌子。
- 重設 `collision_rects`、`baked_collision_rects`、`data/collision_grids/item_shop.json`，保留入口切換；商人對話位置移到櫃台前方距離適當的走道 (836,635)，避免玩家頭部壓住正面布幔。
- 將 Berk 移到右前側開放地板，避免與貨架／展示桌重合。
- 其他五張地圖、玩家操作與遊戲系統未更動。

**驗證狀態**：可用原素材像素校對和碰撞／互動靜態測試驗證，但當前環境無法安裝 Pygame，實際 `GameScene.draw()` 影像需在可執行 Pygame 的 Colab／電腦上進一步驗收。請不要把 PNG 的素材合成畫面視為實機截圖。
