# V9.8.47：26 位 NPC 與玩家實際像素比例校正（尚待 Pygame 畫面驗收）

基底是 **V9.8.46 完整專案**；原版本已處理 5 位 NPC 個別透明素材及坐姿。本次沒有另外生成或裁切 NPC、家具圖片，更沒有從合成地圖切物件。地圖背景、桌子、椅子、碰撞、長櫃、出口、NPC 身分／對話／位置等均維持相同。

## 真實校正基準

遊戲來源 `assets/characters/sprites/balanced_mage/idle.png` 的 64×64 幀縮放至遊戲 96×96 後，最近鄰縮放及 alpha>=25 的可見範圍為 `(15, 3, 81, 93)`，**最近鄰縮放後，真實可見高度 90px**，不是 V9.8.46 約 90px 的估值（現經來源像素核對）。
NPC 正常基準值為 `TARGET_VISIBLE_HEIGHT=94`；縮放比例依 `target_px/94` 寫回各 NPC `sprite_scale`，不改玩家及 NPC 碰撞盒。

## 校正結果

| 地圖 | NPC 可見高度（px） |
|---|---|
| academy_classroom | oscar 100、cora 94、leo 94、student_anya 94、student_fio 94、student_kati 94、student_iven 94、student_vira 94、student_ron 94 |
| academy_entrance | guard 95 |
| academy_hall | edwin 96、lia 94、rain 92、noah 92、mira 92、sophie 92、visitor_faye 84、visitor_arden 84 |
| academy_library | selena 84、isaac 94、nina 85、lib14_library_assistant 94、lib14_standing_scholar 94 |
| item_shop | erin 108、berk 92 |
| weapon_shop | grant 94 |

- 老師 Oscar 原設定 94×1.2=112.8px，調整為約 100px，與 90px 玩家相差約 11%（保留成年老師些微身高差）。
- 教室 8 位背對黑板的坐姿學生，原本 99px 降到 94px，但**椅背與座位的原始遮擋及位置完全不動**，需看實際畫面確認頭部露出量。
- 先前 5 位獨立角色 PNG、其椅子與櫃台遮擋不動；採用原 V9.8.46 的 84/85/108px 設定。
- 其餘站姿或漫遊角色採相對玩家 90px 作校正，保留人物年齡／角色差異。

## 認證範圍與限制

`docs/scale_v9847/all_26_npcs_vs_real_player_art_scale_NOT_SDL.png` 是以來源圖生成的 **26 名人物與玩家同比例檢查表**，不是遊戲截圖。`tools/capture_npc_scale_v9847_real_sdl.py` 需在有 pygame 的 Colab 執行，使用 `GameScene.draw()` 生成真實 1280×720 遊戲截圖，並檢查每位 NPC 與玩家在同張畫面中的位置。原有 `tests/test_v9844_map_transition_sdl.py` 另驗證 E 鍵六圖載入及地圖切換。**未完成真正 SDL 截圖的人工確認前，不得宣稱全部 NPC 美術與遊戲畫面已驗收，更不要直接推送 GitHub。**

注意：這版做的是與玩家的大小校正，**不等於全部角色插畫已重新製作**；尚需針對教室背影的頭部是否露出、圖書館桌面、商店櫃台、原有 NPC 造型及高櫃遮擋逐一觀看實機圖片。原本桌子的碰撞沒有異常，本版也沒有改。
