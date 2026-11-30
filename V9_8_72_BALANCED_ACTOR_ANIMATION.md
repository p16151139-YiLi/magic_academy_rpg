# V9.8.72 均衡型法師｜真正角色動作整合

基礎版本：V9.8.71。僅處理均衡型法師**人物的動作**，不修改其他職業、地圖、NPC、商店及存檔；完整專案是解壓後上傳的檔案結構，不是單一圖片展示。

## 主要修正

V9.8.71 的戰鬥人物一直顯示 `combat_ready_{form}.png` 單張圖，即使 `animator` 在播放原本的技能動作也會被固定角色站姿覆蓋。V9.8.72 更新 `systems/player_entity.py` 和 `systems/balanced_skill_art.py`，建立角色動作的優先順序：

1. **正在使用魔力斬／魔力箭**：用 12 格真正人物動作替代靜態站姿，角色與手持武器同步改變姿勢。
2. **戰鬥中走路**：使用持武走路影格，靴子與衣襬有移動變化。
3. **戰鬥中待機**：仍使用 V9.8.71 手持武器、沒有魔導書的角色模型。
4. **探索狀態**：恢復原本的探索精靈圖（含魔導書），不修改原圖。

## 新增素材

全部位於 `assets/characters/sprites/balanced_mage/`，透明 RGBA PNG，四方向順序：`down, left, right, up`。

| 檔案 | Sprite Sheet | 一個方向格數 | 用途 |
|---|---:|---:|---|
| `combat_action_melee.png` | 1920 × 448 px | 12 格，160×112 | 魔力斬，持刃蓄力→斬出→收招 |
| `combat_action_ranged.png` | 1920 × 448 px | 12 格，160×112 | 魔力箭，拉弓→放箭→收招 |
| `combat_walk_melee.png` | 576 × 384 px | 6 格，96×96 | 近戰持刃走路 |
| `combat_walk_ranged.png` | 576 × 384 px | 6 格，96×96 | 遠程持弓走路 |
| `v9872_motion_manifest.json` | JSON | — | 動畫規格與限制 |

### 判定精度

- 魔力斬：沿用 `BALANCED_TIMELINES['balanced_slash']`，總長 0.70 秒，第 8 格（索引 7）觸發傷害，`0.70 × 7 / 12 ≈ 0.408s`；仍是**近戰扇形**，不產生飛行劍。
- 魔力箭：總長 0.40 秒，在第 10 格（索引 9）的 0.30 秒放弦，原有飛行的能量箭獨立播放。
- 技能加速改變動作時長時，角色動畫依 `animator.action_total` 共同縮放，不設第二組自行猜測的命中時鐘。
- Combo、戰意、MP、冷卻、攻擊距離和數值均未修改。

## 美術製作說明與現有侷限

- **近戰左右**：採用本輪生成的連續持刃姿勢，左向由對應影格鏡像，與原有藍色劍氣分層播放。
- **遠程左右**：沿用前面已確認的真正拉弓連續角色姿勢，裁掉左側魔導書示範物件，與原本獨立投射物搭配。
- **上下方向**：為了嚴格維持遊戲原有棕髮、藍金衣服、視角與比例，沿用原遊戲四向戰鬥人物並製作逐格持武動作調整；尚未達到左右方向的獨立手繪精細程度。
- **持武走路**：把原有本職業走路下半身步伐與無書戰鬥上半身合成，手持武器不會變成旁邊漂浮的另一張圖。
- PNG 已整理成遊戲可讀取格式；**未執行 Pygame 實際視窗／遊玩測試**。檢查圖、GIF 是素材合成，不是實機截圖。

## 驗證方式

```bash
python -m unittest tests.test_v9872_balanced_actor_motion tests.test_v9871_balanced_combat_pose_vfx tests.test_v9870_balanced_slash_game_ready tests.test_v9869_balanced_energy_vfx tests.test_v9867_balanced_weapon_keyframes -q
```

預覽與 ZIP 在本次對話另行提供，遊戲內操作沿用原本熱鍵與角色系統。
