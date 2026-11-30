# V9.8.56 — Pygame 真正遊戲畫面驗收

- 先把完整專案 ZIP 解壓，安裝 pygame-ce（或 pygame）和 Pillow。
- 於專案根目錄執行：`python tools/capture_v9856_shop_real_sdl.py`
- 會真正啟動 `GameScene`，經過地圖載入與 `GameScene.draw()` 擷取 1280×720。
- 輸出 01（NPC 出現）、02（只移除 NPC）、03（入口）、04（對話）、05（商店 UI）及 REPORT.json。
- 腳本會比較有／無 NPC 的真實 SDL 圖像：NPC 必須出現在櫃台上緣、不可蓋住桌面正面。
- 如果 Pygame 無法安裝，**禁止將 PIL 預覽圖當作實機截圖交付**。
