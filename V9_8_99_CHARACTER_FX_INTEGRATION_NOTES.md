# V9.8.99 — 原角色與技能動畫的遊戲整合（非最終視覺驗收）

**修改基礎：** V9.8.98 完整遊戲專案。正式角色圖集仍取自 `assets/characters/sprites/`，沒有再生成或替換角色人臉、身形，也沒有改技能傷害、冷卻、戰意值規則與地圖碰撞。

## 已整合項目

- `PlayerEntity.actor_visual_state()`：三種職業的原始角色 `attack` / `cast` 動畫提供唯一的技能名稱、面向及播放進度。
- `RemainingSkillArtwork.draw_actions()`：主動施放動畫的特效方向與影格取自同一個角色進度；有持續時間的護盾改跟隨玩家當下方向。
- `GameScene._draw_game_world()`：正式畫面中的順序固定為**地圖 → 護盾/戰意/強化背層 → 原始角色（只畫一次）→ 攻擊／投射物前層 → 場景前景遮擋**。
- `melee_empowered_slash` 的獨立特效位置前移至角色出手方向，不更改碰撞或攻擊射程。
- 移除會覆蓋新版增益效果的舊程式護盾圈，避免新舊疊加。
- 均衡型法師魔力箭／魔力斬／魔力爆發既有角色動畫及獨立光束不改動。

## 已跑過的檢查

- `python tools/verify_v9899_character_effect_sync.py`：20 組遊戲引用圖集，672 次四方向影格選取、同格分層互斥、人物單次繪製順序與原角色影格同步契約。
- `python tools/verify_v9894_active_skill_game_events.py`：11 項主動技能 52 組事件／方向檢查。
- `python tools/verify_v9898_integrated_assets.py`：原版 20 組圖集與素材格式檢查。
- `QA_v9899_character_with_effects/`：使用遊戲實際的角色 PNG + 正式技能 PNG 進行離線合成；僅用於核對角色與特效相對比例和位置，**不是 GameScene 實機截圖**，不作為最終驗收證明。

## 限制

本執行環境缺少 Pygame，安裝來源也無法連線，沒有成功啟動 `GameScene.draw()`。尚未驗證最終實際遊玩畫面、光效完整遮擋和所有技能逐格美術品質；因此本版本是**可部署／待遊戲實際驗收的整合候選版**，不是「全部技能完美」的完成宣告。
