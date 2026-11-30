# V9.9.03｜精英怪獨立圖集與攻擊動畫整合

## 版本定位

以使用者已確認的 V9.9.02 專案為基礎，這輪只升級 **3 種精英怪**的移動、四方向與攻擊動畫；**8 種普通怪、玩家、技能、六張學院地圖、Boss 規劃均不更動**。素材以原本各自普通怪的透明 Sprite 圖集為基底重新繪製局部裝甲、核心、符文和攻擊特效，並產生*獨立*的新精英 PNG 圖集，不以假遊戲截圖當成果。

## 新素材與實際接線

- `assets/enemies/v9903/manifest.json`：三種精英資料及原遊戲的腳點、行列順序、動作階段。
- `assets/enemies/v9903/*.png`：**7 張**獨立透明 PNG，總計 **264 個四方向影格**（3 種精英×4向×6移動=72；4 種精英攻擊技能圖集×4向×12=192）。
- 強化訓練魔偶 `elite_training_doll`：金屬護肩、紅色警戒核心，三段揮擊特效對應三次實際命中判定。
- 暴走符文守衛 `elite_rune_guard`：橘紅不穩定核心、四片外圍符甲、雙段衝刺軌跡。
- 禁忌魔導者 `elite_forbidden_arcanist`：深紫金色魔紋法袍；**扇形法彈與封印陣使用不同的攻擊圖集**，實際施放時依 `current_move['id']` 切換。
- `systems/enemy_renderer.py`：普通怪仍讀取 `v9902`，精英怪讀取 `v9903`；不再以 runtime 的加色模式假裝獨立模型。
- `systems/enemy_animation.py`：普通怪仍為 6 格攻擊；精英為 12 格攻擊，前三格蓄力、七格攻擊有效期、最後兩格收招。影格根據遊戲中真正的 `phase_elapsed` 和攻擊參數選擇。
- `tools/build_v9903_elite_sheets.py`：可重現的素材建立程式（僅建立素材需要 Pillow、NumPy，不是遊戲依賴）。
- `tools/capture_v9903_elite_qa.py`：以正式遊戲 PNG 與正式影格選擇器生成四向 GIF **技術預覽**。

## 動畫與碰撞同步

原有 V9.9.01/V9.9.02 幾何碰撞、飛行物、牆壁阻擋與傷害事件處理**完全保留**：

- 訓練魔偶 `elite_doll_combo` 活動期傷害事件分別在 10%、46%、82% 判定，動作使用 12 格獨立攻擊序列。**每段最多一次命中**，並保留障礙物遮擋判定。
- 符文守衛 `elite_rune_double_dash` 的兩段衝刺維持原有「玩家／牆壁先撞到哪個」幾何處理；圖集在衝刺期間呈現相應特效。
- 魔導者 `elite_fan_bolts` 維持三顆扇形彈道；`elite_forbidden_seal` 維持鎖定地面座標與地形限制，兩招使用不同圖集。
- 所有敵人的物理碰撞仍採用**獨立世界座標 hitbox**，不把 PNG 外框當 hitbox；大怪不會被硬縮成玩家大小。

## 驗收紀錄（實際執行）

- 新增精英圖集、透明邊界、12 格時序、三連擊事件、實際渲染器來源選擇：**9／9 通過**。
- 原有敵人幾何碰撞和攻擊：**36／36 通過**。
- 原有八種普通怪動畫：**8／8 通過**。
- 舊版魔力爆發相關回歸（V9.8.88 + V9.8.89）：**11／11 通過**。
- 針對性測試合計：**64／64 通過**。
- V9.9.02 原有 125 個角色、134 個技能素材、25 個普通怪圖集及原始素材檔、6 個地圖檔案，逐檔雜湊一致、未變更。
- `python -m compileall`：本次修改 Python 模組語法檢查通過。
- 動態 QA：`qa/v9903_elite_move_attack_four_direction_NOT_GameScene.gif`。
- 靜態 QA：`qa/v9903_elite_source_atlas_contact_NOT_GameScene.png`。

### 舊版既有失敗，沒有計入通過項目

`test_v9887_burst_range_and_directions.py` 其中一項測試仍引用 `assets/effects/skills/balanced_mage/burst_charge_4dir_12.png`，該檔在 V9.9.02 **本來就不存在**。已在修改前版本重跑確認是相同錯誤；本次未修改玩家技能來掩蓋它。

## 尚未通過的驗收

本環境仍無法取得 Pygame，因此**沒有真正執行 Pygame `GameScene.draw()` 的遊戲畫面**。這輪已實作 production renderer、以 stub 模擬確認指向哪張 PNG，並用 Pillow QA 檢查 4×6/4×12 影格，但不聲稱實際遊戲場景的視覺或遮擋效果已經驗收。角色、地圖、Boss 與掉落詞條系統本輪都沒有新增功能。

## 重跑測試

```bash
python -m unittest discover -s tests -p test_v9901_enemy_collision_runtime.py -v
python -m unittest discover -s tests -p test_v9902_enemy_animation_runtime.py -v
python -m unittest discover -s tests -p test_v9903_elite_animation.py -v
python -m unittest discover -s tests -p test_v9888_new_burst_actor_and_beam.py -v
python -m unittest discover -s tests -p test_v9889_burst_muzzle_alignment.py -v
python tools/capture_v9903_elite_qa.py
```
