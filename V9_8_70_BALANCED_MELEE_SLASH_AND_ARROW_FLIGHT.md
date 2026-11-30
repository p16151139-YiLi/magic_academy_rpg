# V9.8.70｜均衡型法師：近戰魔力斬與魔力箭飛行動畫

## 本版範圍

從 V9.8.69 完整遊戲專案增量修改：新增**近戰魔力斬**的專屬 12 格藍色弧形劍氣，並修正**遠程魔力箭**飛行動畫的影格循環。保留型態轉換、既有藍色光束刃、角色、職業技能樹、地圖、NPC、商店與原本技能數值。

## 近戰「魔力斬」（balanced_slash）

- 僅近戰型態可使用，持有藍色魔力光束刃；**不生成任何飛行武器／飛行投射物**。
- `assets/effects/skills/balanced_mage/slash_swing_12_fx.png`：128×128 RGBA，12 格水平排列，角色與特效分層。
- 視覺流程：武器向後蓄勢→藍色能量聚集→光束刃向前斬出→**第 8 格（索引 7）主要弧形劍氣**→碎光消散→收招。
- `systems/player_entity.py`：施放期間顯示角色 `attack` 動作，並讓持有的光束刃依動作進度旋轉；不再疊一把靜止的待機武器。
- `systems/balanced_skill_art.py`：弧形魔法特效跟隨**玩家當前位置**，依四方向定位；不會向地圖遠方移動。
- **原始命中規則完整保留**：前方 90° 扇形、90 世界像素、約 0.7 秒動作、無技能冷卻、每次命中同一敵人一次，MP 2。當技能加速 Lv.1 啟用（6%）時，攻擊動作與命中影格按相同比例提早；傷害和吸血規則不變。
- **時序**：`BALANCED_TIMELINES['balanced_slash']` 維持 `event_frame=7`、`seconds=0.70`，因此未加速時約 0.4083 秒結算；下一次 `CombatSkills.update` 跨過此界線後才觸發。畫面實際呈現仍須 Pygame 測試。

## 遠程「魔力箭」（balanced_arrow）

- 仍是獨立遠程技能：**拉弓 0.30 秒後**於放弦關鍵影格建立飛行魔力箭。
- `arrow_projectile_8.png`：使用原本藍色魔力箭的美術影格作過渡插值，輸出 8 格 96×48 RGBA；不使用近戰的光束刃當投射物。
- 新增投射物 `elapsed` 飛行時鐘，按 16 FPS 循環顯示箭矢影格，直到命中或射程耗盡。修正舊版以固定兩秒壽命切換動畫造成箭矢較早到達目標時只播出少數影格的問題。
- **既有規則不變**：單體魔法攻擊、550px 射程、650px/s 速度、0.8 秒冷卻、MP 3，以及敵人與障礙物命中判定。

## 素材清單

- `assets/effects/skills/balanced_mage/slash_swing_12_fx.png`
- `assets/effects/skills/balanced_mage/arrow_projectile_8.png`
- `assets/effects/skills/balanced_mage/v9870_slash_and_arrow_manifest.json`
- `systems/balanced_skill_art.py`
- `systems/combat_skills.py`
- `systems/player_entity.py`
- `tests/test_v9870_balanced_slash_game_ready.py`

## 素材及測試狀態

- 近戰藍色弧形魔法劍氣源於先前本對話生成的原創精緻像素特效素材，切割與重排成一致的透明 12 格；不是簡單程式線條。角色模型來源仍為遊戲 V9.8.63 既有角色精靈圖。
- 以 Pillow 合成的 GIF 與四方向檢查畫面**不是 Pygame／SDL 實際遊玩截圖**。
- 對應技能時序、傷害範圍、單次命中、魔力箭投射物生成和 RGBA 素材的 19 項回歸／新增測試已通過。
- 本環境沒有安裝 Pygame 且無法從網路取得套件，**尚未執行真正的 Pygame 遊戲視窗驗收**。遊戲素材與程式已接線、但實際手部角度與場景疊層仍建議實機確認。
- 不代表已完成其他技能的最終美術；魔力爆發光束與雙方向型態轉換的獨立手繪動畫仍沿用 V9.8.69 狀態。
