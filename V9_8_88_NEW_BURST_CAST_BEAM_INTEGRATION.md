# Magic Academy RPG V9.8.88 — 魔力爆發獨立施法與獨立光束整合

基礎：V9.8.87 完整遊戲專案。保留 V9.8.86 已核准「魔力箭」與「魔力斬」及其他技能機制；**不再沿用魔力爆發舊人物動作與舊光束的載入路徑**。

## 已實作（程式與檔案）

| 用途 | 遊戲載入檔案 | 規格 |
|---|---|---|
| 魔力爆發專屬人物施法 | `assets/characters/sprites/balanced_mage/burst_cast_actor_4dir_12.png` | RGBA、4方向×12格、每格160×112；與戰鬥角色腳部座標一致 |
| 新版四向光束／法陣素材 | `assets/effects/skills/balanced_mage/burst_beam_4dir_12.png` | RGBA、4方向×12格；渲染時用於四方向獨立魔法陣 |
| 新版長光束本體 | `assets/effects/skills/balanced_mage/burst_plasma_new_6.png` | RGBA、6格；由新素材建立完整電漿紋理，按實際碰撞線段長度繪製 |
| 動畫與攻擊程式 | `systems/balanced_skill_art.py`, `systems/skill_animation_timeline.py` | 魔力爆發用獨立 `burst` 動作而非舊 `combat_cast_ranged.png`，光束不再載入舊 `burst_beam.png` |

### 素材來源與格子數

使用對話中已確認的施法與光束分開設計圖。新施法來源畫面每排實際有 **11 個互相獨立的人物姿勢**，不是 12 個等間距的標準格；不能直接以原圖寬度除12裁切，否則會造成半個人物／兩個人物的錯誤。已逐方向重新對齊原圖人物中心，保留這11個姿勢，再以恢復持書的第一姿勢補上第12格。因此 4×12 動畫最後一格是合理的待機回復，而非聲稱來源圖片有額外第12種動作。新角色外觀遵循使用者已確認的畫面，但它是這次新生成的施法模型，**尚待正式 GameScene 逐格比對原始角色臉部／比例**。

光束原稿部分格子的上下方向有跨格／空白，**不能把整張來源圖直接當成遊戲固定距離的子彈**。實際渲染從新版素材萃取連續電漿核心，並按 `fx['start']` 與 `fx['end']` 的真正碰撞線段縮放、旋轉。四方向金色法陣仍使用新版方向性素材，不會再使用舊 `burst_beam.png`。四方向無障礙物時光束有效繪製長度為 **650 px**；遇到障礙物則縮到同一碰撞終點。**寬度 72 px**，主要光束與判定寬度對應；命中時刻維持施放後 **0.35秒**。保留戰意／Combo消耗及原本傷害公式。

## 已執行的非圖形環境驗證

1. `tests.test_v9888_new_burst_actor_and_beam` 5項通過：獨立素材與RGBA、四方向12格、獨立人物動作選擇、無舊素材路徑、射程／遮蔽物、0.35秒。
2. `tests.test_v9887_burst_range_and_directions` 7項通過：650px四方向、72px、超距離不命中、牆體截斷。
3. `tests.test_v9867_balanced_weapon_keyframes` 6項通過：原本魔力箭／斬、魔力爆發傷害時刻與消耗。
4. 另有一些較早版本的廣泛測試因既有素材／版本期待不一致而失敗（與本次未修改的其他職業技能有關），不得宣稱全部回歸測試皆通過。
5. `docs/burst_v9888/V9_8_88_NEW_Actor_Beam_650px_Visual_QA_NOT_GameScene.png` 為 **Pillow合成的四方向視覺/650px距離檢查**，**不是**遊戲實際截圖。

## 尚待實際遊玩畫面驗收

目前離線環境缺少Pygame，無法執行 `GameScene.draw`，因此不能聲稱實際遊戲渲染或角色/NPC比例、遮擋已通過。可在有Pygame的電腦執行 `python tools/capture_v9888_burst_gamescene.py`，或在 Colab 執行 `Magic_Academy_RPG_V9_8_88_Colab_Real_GameScene_Burst_Review.ipynb`，輸出四方向蓄力／發射／終點真實遊戲畫面。需要依實際畫面檢查角色樣貌、腳位、NPC比例及障礙物截斷。

## 安裝

完整ZIP：直接解壓到新資料夾後從專案根目錄執行。差異ZIP：僅適用於原版 V9.8.87，在原版根目錄解壓並覆蓋同路徑檔案。既有角色技能和其他素材不變。完整ZIP內仍含先前舊爆發素材以維持歷史測試／專案相容性，但新程式**完全不會載入它們**。
