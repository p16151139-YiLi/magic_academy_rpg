# V9.8.86 — 均衡型法師魔力箭正式素材引用整合

## 起點／此次真正變動

以 **V9.8.84 完整遊戲專案**為基礎。只替換：

- `assets/characters/sprites/balanced_mage/combat_action_ranged.png`：最新確認的四方向持書→召弓→拉弦→放箭→持書動作，4×12 (1920×448 RGBA)，每格160×112。
- `scenes/game_scene.py`：畫面上方版本標籤更新至 V9.8.86，方便辨識 GitHub Pages 是否仍是快取舊版。
- 此版本新增原始核准圖、製作程式、Pillow 靜態驗收程式、真實 Pygame 截圖腳本及 Colab 驗收筆記本。

**未修改**魔力斬、魔力爆發、其他職業技能、碰撞格、地圖、NPC、戰鬥傷害／MP／冷卻／技能時間。特別沒有使用較早 V9.8.85 的不合格圖集。

## 原始圖與 12 格對應

這次使用經使用者確認的透明源圖 `docs/arrow_v9886/approved_magic_arrow_4dir_11frames.png`。它原生有四方向 × 11 張影格；不是 12 張不同畫作。

遊戲先前已設定 **12 格 / 0.40s，F10 = 索引9 / 0.300s 放箭**。因此新增一個弓弦拉滿「停頓」格：新 F08 與 F07 共用同一原始已核准畫面，接著 F09 準備射出，F10 發射，F11 弓消散，F12 恢復持書。沒有假稱這個停頓格是新繪的獨立角色動作。

圖片被以固定縮放比例、固定腳底錨點轉為160×112 RGBA 格，避免左右拉弓人物跳高。**160×112 是含弓效果的整個繪圖格，不是人物本體尺寸。**

## Runtime 引用／施放

- `BalancedSkillArtwork.load()` 仍透過 `combat_action_ranged.png` 讀取4方向×12格。
- `PlayerEntity.draw()` 只在 `balanced_arrow` 施放期間以動作圖集替換正常玩家，避免角色重影。平時遠程型態維持原本持書模型；魔法弓不會常駐。
- `BalancedSkillArtwork.draw_actions()` 不額外疊第二層魔法弓，使用這張圖中已帶有的特效。
- `SkillTimeline` 保持0.40秒、F10發射，原本實際飛行箭矢的程式不變。

## 驗收狀態

- 已通過 Pillow 尺寸、真透明背景、48格有內容、固定人物縮放與腳底錨點、遊戲素材路徑、施放判斷及放箭事件等靜態驗證。執行 `python tools/verify_v9886_approved_magic_arrow.py`。
- 已編譯 Python 程式語法；參閱檢查輸出。
- **未執行真正的 Pygame / `GameScene.draw` 遊戲畫面驗收**：目前執行環境沒有 Pygame，而且無法下載安裝。附帶 `Magic_Academy_RPG_V9_8_86_Colab_Real_GameScene_Arrow_Review.ipynb`，可在 Google Colab 安裝 pygame-ce 後直接執行真正的 `GameScene.draw()`，產生16張四方向×四個關鍵影格的實際畫面。這些截圖尚未產生，不應當成已驗收。

## 部署

使用本次 `Full_Project.zip` 的內容更新 GitHub Pages 遊戲專案。不要只更新預覽圖片：遊戲實際使用的是上述 `assets/.../combat_action_ranged.png`。確認遊戲畫面上方顯示 `V9.8.86 MAGIC ARROW`，若仍顯示 V9.8.69 等舊標籤，代表尚未載入這次程式內容或快取仍是舊版。
