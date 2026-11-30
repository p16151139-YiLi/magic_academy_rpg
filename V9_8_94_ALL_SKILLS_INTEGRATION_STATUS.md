# Magic Academy RPG V9.8.94｜全部主動技能與戰意動畫整合候選版

## 修改範圍

- 本版以使用者提供的 V9.8.92 完整專案及上一版 V9.8.93 戰意、被動技能程式和素材為基礎，**保留原始遊戲角色、場景、攻擊判定及先前已確認的均衡型魔力箭、魔力斬與魔力爆發施法角色／射線素材**。
- **11 個主動技能全部納入**：魔法彈、近戰魔力強化、近戰防禦轉化、強化斬擊、絕地反擊、遠程流星雨、遠程魔力盾、均衡型態轉換、魔力箭、魔力爆發、魔力斬。
- **17 套新版透明 RGBA 4方向×12格技能／事件特效圖集，共816格**；另有12格獨立魔法彈彈體。原始角色動畫仍由 PlayerEntity 一次繪出；沒有把合成圖或陌生角色取代玩家，也沒有把背景寫死進技能圖集。
- 保留 V9.8.93 的 **6 套戰意增加、衰退、消耗、生命萃取、技能加速及魔力驅動 4方向×12格圖集，共288格**，且 HUD 與實際戰意數值／事件相連。
- 新版效果透過 `systems/remaining_skill_art.py` 和 `systems/combat_skill_renderer.py` 進入遊戲顯示流程，停用舊版遠程第二層效果，避免重複光圈／流星雨。4方向、動畫時間與既有技能事件配對；攻擊判定及玩家原素材保留。

## 自動檢查紀錄

- `python tools/verify_v9894_all_skill_assets.py`：通過（新圖集尺寸、真透明、影格差異、所有技能及原玩家素材校驗）。
- `python tools/verify_v9894_active_skill_game_events.py`：通過（11 種主動技能、52 個跨職業／方向實際施放邏輯案例）。
- `python tools/smoke_v9894_renderer_without_sdl.py`：通過（替代 SDL 的渲染器路徑煙霧測試，共283次繪圖事件；不是實機截圖）。
- `python -m pytest -q tests/test_v9893_spirit_and_skill_animation.py tests/test_v9892_real_game_qa_coverage.py`：9通過，17項子測試通過。
- `python -m compileall -q systems scenes tools`：通過。

## 正式遊戲畫面驗收狀態

**尚未通過最終視覺驗收；此為可整合的候選專案，不是最終已驗收成品。**

此執行環境缺少 `pygame` 套件且無法連線安裝，**無法在本機執行 `GameScene.draw()`**。因此目前沒有能誠實稱為「實際遊戲畫面」的 1280×720 截圖。本版刻意未附上假的「遊戲畫面」，也不把素材排版檢查圖當成實機截圖。

專案內 `tools/capture_v9894_full_skill_gamescene.py` 是真正的 SDL `GameScene.draw()` 擷取腳本，涵蓋56個主動技能×方向／型態案例與3個戰意狀態，用於具備 Pygame 的執行環境完成真實遊戲驗證。**它尚未在本環境成功執行，因此不得推論全部效果已達使用者指定的完美畫面驗收。**
