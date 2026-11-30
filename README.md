# Magic Academy: The Lost Ancient Magic

目前為 Pygame 整合試玩版。安裝 Python 3.12、Pygame 2.6.1 與繁體中文字型後，執行 `python main.py`。Linux 可使用系統 Noto CJK 字型，亦可執行 `python tools/install_tc_font.py` 安裝專案字型。

- 遊戲含三職業、三存檔槽、11 區探索、兩間商店、遺跡守門人與可錯過的 Lv.50 隱藏 Boss 赫洛。
- 劇情脈絡及後續伏筆見 `data/story/chronicle.json`。遺跡篇以「未完待續」收尾。
- 施放職業技能用 Z／X／V／B，解鎖後可按 G 使用守門人技能、T 使用幻步分身。商店按 R 切換買賣，←／→ 調整數量。
- 上傳 GitHub 使用交付的 Colab 筆記本與 `GITHUB_TOKEN` 密鑰。

以下為歷史版本紀錄。

## V9.9.03 精英怪移動／攻擊動畫整合（待實機視覺驗收）

新增 3 種精英怪獨立四向透明圖集（共 7 張 PNG），12 格攻擊對應實際蓄力／出手／收招；禁忌魔導者扇形法彈與地面封印分開圖集。保留 V9.9.02 的 8 種普通怪及原有玩家、技能與六張安全學院地圖，不新增 Boss／戰鬥地圖。新舊合計 64 項針對性測試通過；未取得 Pygame 實際遊玩畫面，詳見 `V9_9_03_ELITE_ENEMY_ANIMATION_INTEGRATION_AND_QA.md`。

## V9.9.02 敵人四方向「移動／攻擊」動畫重新整理（遊戲畫面待實機驗收）

使用原先的 8 種敵人**同一份原始圖集**校正非等距切格與透明背景，產生 16 張 v9902 實際載入 PNG；移動按真實位移走幀，攻擊依蓄力、有效傷害時段、收招走幀，不動舊碰撞或角色技能。60 項針對性自動測試通過，原角色/技能/地圖 265 檔未改。詳見 `V9_9_02_ENEMY_MOVE_ATTACK_ANIMATION_FIX_QA.md`，動態檢查 `qa/v9902_enemy_move_attack_4direction_preview_NOT_GameScene.gif` **不是實際遊玩截圖**。本環境無 Pygame，所以真正 GameScene.draw() 畫面仍待驗收。

---

## V9.9.01 敵人碰撞與攻擊判定（程式測試通過，實機視覺待驗收）
本版新增 8 種普通怪、3 種精英怪資料及共用敵人戰鬥核心；攻擊、碰撞、地形遮擋已整合進 GameScene，但學院六張安全地圖仍不生成怪物。詳見 `V9_9_01_ENEMY_COLLISION_IMPLEMENTATION_AND_QA.md`。
測試：`python -m unittest discover -s tests -p test_v9901_enemy_collision_runtime.py -v`。未完成 Pygame 實際畫面驗收；Boss、武器隨機詞條、戰鬥地圖暫未實作。

# V9.9.00｜均衡型法師原角色刃／弓形態 × 技能特效整合（實機驗收待完成）

本次只調整已存在的遊戲整合程式，**保留**原始均衡型法師四方向人物圖集與刃型、弓型、魔力爆發動作。新增效果不含人物、絕不以 AI 新人物取代原遊戲 Sprite。型態轉換時改用原戰鬥角色無書影格，戰意、生命萃取、技能加速及魔力驅動特效跟隨原角色的當下面向播放，避免角色改方向但特效朝舊方向。

- `systems/player_entity.py`：只修正均衡型切換／施法時的人物素材選擇，不改弓、刃角色圖集。
- `systems/remaining_skill_art.py`：改善原角色方向與特效方向連動，繼續使用 V9.8.98 正式透明圖集。
- `tools/verify_v9900_balanced_original_actor_and_effects.py`：核對原角色圖集 SHA-256、型態切換是否閃回持書角色、32 項效果方向追蹤。
- `V9_9_00_BALANCED_ORIGINAL_ACTOR_ONLY_INTEGRATION.md`：完整修改範圍與驗收說明。

遊戲畫面應以真正執行 Pygame 的 `GameScene.draw` 擷取；目前環境沒有 Pygame 且套件來源無法連線，因此此版本是**完成程式修改／靜態驗證的整合候選版**，不能冒充已通過實際視覺驗收。

---

# V9.8.99｜原角色 × 技能動畫同步整合（需 Pygame 實機驗收）

這版以 V9.8.98 完整專案延續，修正僅有獨立特效、沒有與原遊戲角色視覺同步的問題。三職業原始角色模型不變。

- 技能施放後 `PlayerEntity.actor_visual_state()` 輸出真正角色動作、四方向與動作進度。
- 近戰／遠程主技能的 AI 特效改與人物共用方向與播放進度；斬擊前移至原角色武器前方（不動命中判定）。
- 人物保留單次繪製，護盾、魔力強化、戰意光環等特效先畫在人物後方；斬擊、光束／投射物則在人物前方。
- 均衡型法師已確認的魔力箭／魔力斬／魔力爆發人物動畫和光束維持原樣，避免新舊特效疊加。
- `tools/verify_v9899_character_effect_sync.py` 為不依賴 Pygame 的角色／效果同步契約測試。

**注意：**本環境無法取得 pygame wheel，因此尚未執行真正的 GameScene 畫面測試。本版是角色／技能整合候選版，不是假稱已完成視覺驗收的最終遊戲版本。

---

# V9.8.98｜AI 技能素材整合到正式遊戲播放路徑（實機畫面仍待驗證）

本版從 V9.8.97 完整專案延續，不是獨立素材包。運行時使用 `assets/effects/skills/v9898/manifest.json` 與 `systems/remaining_skill_art.py`，整合 14 組技能效果、6 組戰意／觸發事件效果，並維持原有攻擊／護盾／戰意遊戲規則。

已接入 AI 透明四方向逐格圖集：近戰法師的強化斬擊、防禦轉化、魔力強化、絕地反擊；遠程法師的魔力盾；均衡型法師的生命萃取、技能加速、魔力驅動及戰意累積／衰退／消耗。原先已確認的均衡型魔力箭、魔力斬、魔力爆發角色動畫與獨立光束，保留原始檔並**停用重複的泛用效果播放**。其餘沒有合格 AI 新素材的魔法彈／流星雨等既存效果照舊保留，未假稱全數已重製。

### 自動核對

```bash
python tools/verify_v9898_integrated_assets.py
python tools/smoke_v9898_sprite_loader_offline.py
python tools/verify_v9894_active_skill_game_events.py
```

在有 pygame 的本機或 Colab，可執行：

```bash
pip install pygame-ce Pillow
SDL_VIDEODRIVER=dummy SDL_AUDIODRIVER=dummy python tools/capture_v9898_full_skill_gamescene.py
```

**限制：**這次執行環境缺少 Pygame 且無法從套件來源安裝；上列影格與事件測試已過，但未執行真正的 `GameScene.draw()`，因此不宣稱實際遊玩畫面或最終視覺品質已通過驗收。`tools/capture_v9898_full_skill_gamescene.py` 會以真正 GameScene 畫面取圖（未執行時不會輸出假截圖）。

---

## V9.8.95 AI 素材持續整合（非最終驗收版）

# V9.8.95 AI 素材整合中｜尚未通過完整驗收

此版本**僅**把 AI 真正生成的「強化斬擊」四方向×六格效果，接入遊戲原本的施放路徑。圖片是單獨透明精靈圖，並非海報或遊戲畫面假圖。為保留 AI 的六個原生逐格影格，載入器支援每個技能獨立的影格數；其他技能仍保留 V9.8.94 的效果，**尚未全數重新生成**。原角色及攻擊判定保持原樣。

這是持續開發候選版，不是 11 個主動技能與戰意全數完成的最終版。這個環境缺少 `pygame`，無法取得可宣稱為真正 Pygame 遊戲畫面的 `GameScene.draw()` 截圖。專案含 `tools/capture_v9895_full_skill_gamescene.py`，在有 Pygame 的執行環境才能執行驗證。

**不可**把 AI 生成的 RPG 宣傳風遊戲圖當成實機截圖，這些假畫面沒有被納入遊戲。

## V9.8.94｜全部 11 主動技能＋戰意事件素材整合（實機視覺驗收尚未完成）

11 個主動技能皆接入新版透明四方向動畫效果，另整合戰意增減／消耗、生命萃取、技能加速及魔力驅動事件動畫、真實戰意 HUD。保留既有原始角色及已核准的魔力箭、魔力斬、魔力爆發施法／攻擊判定。參閱 `V9_8_94_ALL_SKILLS_INTEGRATION_STATUS.md`。

**這仍是候選版，不是已通過 `GameScene.draw()` 實際遊玩畫面驗收的最終版。** 此環境沒有 Pygame，未提供任何冒充實機截圖的示意圖。真人遊戲畫面擷取工具：`tools/capture_v9894_full_skill_gamescene.py`。

## V9.8.90｜剩餘技能特效：8個主動技能整合與被動顯示

以 V9.8.89 為基礎新增獨立施法／攻擊／護盾效果，近戰沿用原始角色（不替換合成角色）、流星雨130px判定可視化、魔法彈真實飛行特效、型態轉換四方向可視化。魔力箭、魔力斬、魔力爆發保持原貌。局部55項測試已通過；完整舊測試仍有歷史失敗，真正GameScene畫面仍待在有Pygame的環境驗收。詳見 `V9_8_90_REMAINING_SKILL_VFX_INTEGRATION_AND_QA.md`。

## V9.8.86｜均衡型法師魔力箭：採用已確認四方向動畫

以 2026/11/25 使用者確認的原始四方向 11 格透明動畫圖為唯一來源，建立 4×12、1920×448 的遊戲圖集；原始 11 格新增 1 個蓄力停頓格，F10（0.300 秒）施放與原本遊戲事件一致。僅更換魔力箭動畫圖集與場景版本標籤，**不更動魔力斬、傷害、冷卻或 NPC/地圖**。靜態驗收／Pillow 素材比對完成；此運行環境缺少 Pygame，所以真正的 GameScene.draw 運行截圖仍需在 Colab/本機測試。詳情請看 `V9_8_86_APPROVED_MAGIC_ARROW_INTEGRATION.md`。

## V9.8.78｜恢復原始人物臉部、統一近戰斬擊劍氣（實際遊玩待驗收）

詳見 `V9_8_78_FACE_AND_MELEE_SLASH.md`。

## V9.8.77｜正面角色眼睛修正（Pygame 待驗收）

修正 V9.8.76 攻擊素材誤生成的黑色眼罩。詳見 `V9_8_77_EYE_VISUAL_FIX.md`。

## V9.8.76｜角色真實橫劈／橫向拉弓動畫修正（SDL 待驗收）

修正 V9.8.75 前後武器貼胸、手部缺少動作、背面遮擋與人物姿勢跳變；保留原本所有技能機制。詳見 `V9_8_76_ANIMATION_FIX.md`。

## V9.8.75｜均衡／近戰法師橫劈與橫拉動畫（待 SDL 最終驗收）

本版修正均衡型法師上下朝向的魔力斬橫劈、魔力箭橫向拉弓，近戰法師強化斬擊以相同的橫劈視覺處理；原本傷害、彈道、判定與技能時序不變。角色身體不旋轉或拼接；詳見 `V9_8_75_HORIZONTAL_SKILL_ANIMATION.md`。**局部靜態測試通過，不代表全專案測試或實際 Pygame 動畫驗收通過。**

## V9.8.74｜技能前後身體扭曲修正（尚待 SDL 實繪驗收）

均衡型魔力斬／魔力箭：取消上半身旋轉拼接，攻擊首尾影格回到原本持武姿勢；一般施法也不再扭曲軀幹。近戰法師：持續使用同一個正式人物精靈，技能外觀改由獨立透明特效提供，避免 185px 人物在技能期間突然取代 96px 人物。其餘遊戲數值和時間不變。此為角色穩定優先修正，並非上下方向完整新繪定稿。

詳見 `V9_8_74_STABLE_SKILL_BODY_FIX.md`。

## V9.8.73：均衡型法師四方向角色動作／施法優先權修正

修正上下方向的角色動作變化，延續左右方向原先素材；魔力斬和魔力箭依原 12 格事件時序進行，額外加入其它技能的 8 格施法姿勢。顯示優先序為受擊＞技能動作＞施法＞走路＞待機。完整說明請見 `V9_8_73_BALANCED_ACTOR_PRIORITY_FIX.md`，Pygame 實機未經本機驗收，不應視為完全完成最終美術。

## V9.8.70：均衡型法師魔力斬／魔力箭飛行動畫

新增 12 格藍色近戰弧形魔力斬（第 8 格命中，前方 90px／90°，不產生遠程投射物），魔力劍跟隨角色揮擊；遠程魔力箭加入 8 格飛行動畫並按飛行時間循環。沿用原有技能機制、地圖、NPC、商店和其他職業。詳見 `V9_8_70_BALANCED_MELEE_SLASH_AND_ARROW_FLIGHT.md`。

## V9.8.69：均衡型法師型態轉化／魔力箭透明特效整合

以 112×144 RGBA 逐格藍色魔力光效重新接入弓↔光束刃轉換與魔力箭發射；保留四方向角色模型及 0.30 秒放箭判定。詳見 `V9_8_69_BALANCED_FORM_AND_ARROW_GAME_READY.md`。

# V9.8.67 — 均衡型法師雙型態武器與技能動畫整合

新增魔法弓／光束刃幻化、魔力箭／魔力斬／魔力爆發關鍵幀與技能視覺貼圖、被動提示，保留既有地圖／商店／近戰／遠程內容。詳細限制請見 `V9_8_67_BALANCED_DUAL_FORM_SKILLS.md`。

## V9.8.63 — 三職業完整模型與行動動畫整合

以 V9.8.62 為基礎，將本次確認的三張四方向職業精靈圖轉成遊戲可直接載入的 64×64 RGBA 動畫，三職業分別擁有 `idle`、`walk`、`attack`、`cast`、`hurt`。新增技能施放成功後的一次性角色動作（含不同職業節奏）、均衡型近戰／遠程造型提示，保留原本 96×96 顯示比例與 24×18 腳部碰撞，未改動技能數值、地圖／NPC／商店。

其中攻擊／施法／受傷目前是根據既有姿勢加工的**基礎過渡動畫**；實際敵人受擊事件與正式技能特效仍待後續實作，且本環境缺少 Pygame，尚未完成實機 SDL 畫面驗收。詳見 `V9_8_63_PROFESSION_ANIMATION_INTEGRATION.md`。

## V9.8.62 — 近戰與遠程法師玩家精靈圖

已新增兩職業四方向 `idle`（4格）／`walk`（6格）獨立透明 PNG，沿用原本角色載入方式，遊戲其餘素材不變。詳見 `V9_8_62_PROFESSION_SPRITES.md`。目前尚缺所有職業的正式 `attack`／`cast`／`hurt` 動畫，且需後續 Pygame SDL 遊玩畫面驗收。

## V9.8.61 — 依職業切換技能樹頁籤

打開玩家選單的「技能樹」後，會自動顯示**目前角色職業**：近戰或遠程法師各有通用／專屬兩個頁籤；均衡型法師則有通用、均衡核心、遠程型態、近戰型態四個頁籤。滑鼠可點選頁籤，`PgUp / PgDn` 也能切換；方向鍵選擇技能、`Enter` 消耗 SP 升級。**此功能不允許藉由切換技能頁籤取得其他職業技能**；技能仍須通過新手任務及職業突破任務解鎖。請見 `V9_8_61_PROFESSION_SKILL_TREE.md`。

## V9.8.58 — Skill tree available

The player menu (K / Tab → 技能樹) now contains class-specific passive skills with persistent skill points, prerequisite unlocks, and real derived-stat bonuses. This stage does **not** alter the V9.8.57 shop, its independent shopkeeper, or the six map backgrounds. See `V9_8_58_SKILL_TREE_STAGE.md`. SDL validation via Colab is still required.

# V9.8.41｜六張地圖精準碰撞總驗證、移除森林地圖

- 正式地圖：學院入口、大廳、圖書館、教室、道具商店、鐵匠鋪（共六張）。森林／草地場景已刪除，相關入口與來源已清理。
- 以 24×18 像素玩家腳部碰撞，全部使用真實小矩形與 8px 檢查網格；大廳舊網格指紋已修正。
- 中央可繞行的高物件額外處理上部遮擋；靠牆及地圖邊緣的高物件只維持精準底座碰撞，不再多做半透明。
- 通過六地圖、10 個出入口及 26 位 NPC 互動區靜態驗證，**尚無 Pygame 實際遊玩驗收**。
- 完整說明與真實專案素材碰撞圖見 `V9_8_41_SIX_MAP_PRECISE_COLLISION_AND_FOREST_REMOVAL.md` 和 `docs/collision_v9841/`。

---

# V9.8.32｜教室左右書櫃側緣碰撞整合（桌子沿用精準碰撞）

以 V9.8.29 為基礎，只調整教室碰撞資料及更新檢查工具，不重新生成場景或替換 NPC／椅子圖。

- 沿牆書櫃：每側 13 段斜向佔地小矩形，不再用兩個大碰撞框。
- 學生桌：每桌 3 段連續桌體和 2 個支撐腳碰撞，依原始透明 PNG 校準。
- 教室後牆：碰撞底界由 y=275 調到 y=220，對上新背景牆地交界。
- 玩家使用原本 24×18 像素腳部碰撞，不增加新的圖層或素材。
- 靜態 8px 網格及 10 個 NPC／出口目標連通性已檢查；**實際 Pygame 遊玩尚未驗證**。

最新修正請見 `V9_8_32_CLASSROOM_EDGE_COLLISION_INTEGRATED.md` 與 `docs/classroom_v9832/`。

# V9.8.22｜家具精準碰撞與遊戲畫面交叉檢查

依照最新圖書館地圖、原始家具透明 PNG 與遊戲 `PlayerController.update()` 進行碰撞校準。
表面會阻擋玩家的桌身與櫃台補上精確區域；書櫃、星象儀、花盆仍以落地底座碰撞，其上半部於遮擋玩家時才半透明。
請先閱讀 `V9_8_22_VISUAL_COLLISION_REPORT.md`。

本地完成非 SDL 測試和 Pillow 靜態交叉比對；未通過真實 Pygame / SDL 操作驗收，不能聲稱實際遊玩完全無空氣牆。

# V9.8.18 圖書館坐姿 NPC / 統一椅子尺寸整合

參閱 `V9_8_18_LIBRARY_CHAIR_SIZE_AND_NPC_INTEGRATION.md`。檔案內附靜態渲染及真實 Pygame 截圖腳本，尚未在本環境完成 Pygame 驗收。

# Magic Academy: The Lost Ancient Magic — V9.8.11

最新更新：玩家選單紫金學院手冊重製；保留角色、裝備、背包、NPC、地圖碰撞與任務功能。

詳見 V9_8_11_RELEASE.md。

# V9.8.10 角色資訊面板修正版

請先參考 `V9_8_10_RELEASE.md`。本版本保留 V9.8.9 原有地圖與遊戲功能。

# Magic Academy: The Lost Ancient Magic — V9.8.9

**本版改為玩家半透明，並非書櫃、石柱等物件半透明；碰撞格完整保留。**

# Magic Academy: The Lost Ancient Magic — V9.8.9

本版為 **玩家透明化修正版**：角色位於書櫃、柱子、樹木等高物件後方時，只有玩家半透明顯示；高物件完全不透明。移出遮擋範圍後，玩家恢復正常。

- 舊遊戲內容保留：NPC、任務、商店、對話、背包、裝備、場景切換及其他既有系統。
- **桌椅與全部七張地圖的碰撞區、碰撞檢查格皆未修改。**
- 透明僅影響玩家 PNG 顯示；不可因此穿越書櫃或柱子。
- 用像素 Alpha 與人物腳部深度判斷真正的前景遮擋，並且玩家只繪製一次以避免疊影。
- 本地完成 23 項非 SDL 測試（0 失敗）；2 項 SDL 測試需在 Colab 安裝 pygame-ce 後執行。不能把它們標記為通過。

詳細修正：[`V9_8_9_RELEASE.md`](V9_8_9_RELEASE.md)。

## 使用方式
1. 在 Google Colab 開啟 `Magic_Academy_RPG_V9_8_9_Colab_Full_Test_Deploy.ipynb`。
2. 上傳 `Magic_Academy_RPG_V9_8_9_Player_Transparency_Full_Project.zip`。
3. 依序執行測試與畫面比對，得到 25 PASS、0 FAIL 後才進行 Pygbag 建置。

舊版測試、說明留存於 `docs/history` 及歷代 RELEASE 文件，**不可拿舊版 V9.8.8 的物件透明化測試作為本版驗收依據**。


本次說明：[`V9_8_9_RELEASE.md`](V9_8_9_RELEASE.md)。完整測試：`python tests/run_v989_tests.py`（必須可使用 pygame-ce）。


## V9.8.16 - 圖書館獨立素材審核版（非正式驗收）

這次的書櫃為全新獨立生成 PNG，NPC 為獨立從零繪製 PNG；未從地圖截取家具或角色。
請見 `V9_8_16_INDEPENDENT_ASSETS_REVIEW.md` 與 `docs/visual_qa_v9816`。
使用 `python tools/capture_library_v9816_live.py` 在有 pygame-ce 的電腦取得真正遊戲截圖，
靜態 Pillow 檢查圖不能當作實際運行畫面。碰撞格仍待場景驗收。


## V9.8.17 圖書館已確認 NPC 坐姿整合
詳見 `V9_8_17_APPROVED_SEATED_NPCS_INTEGRATION.md`；本次只更新坐姿 NPC 獨立素材及使用路徑，暫不固定最後碰撞格。


## V9.8.19 圖書館更新
完整改動記錄見 `V9_8_19_LIBRARY_LAMP_AND_COLLISION_RELEASE.md`。碰撞 QA 圖在 `docs/visual_qa_v9819/`。


## V9.8.39 商店精準碰撞

商店櫃台、展示桌、左右貨架及背景障礙使用 26 組精準小矩形碰撞；詳見 `V9_8_39_SHOP_PRECISE_COLLISION_REPORT.md`。


## V9.8.60 技能系統（本次新增）

- `K` 或 Tab → 技能樹：查看技能等級、SP 與任務解鎖狀態。點選升級；方向鍵移動、Enter 升級。
- `Q`：通用魔法彈；`Z`：主要攻擊；`X`：第二技能；`V`：第三技能／均衡型態切換；`B`：近戰絕地反擊。
- 遠程：Z 流星雨、X 魔力盾；近戰：Z 強化斬擊、X 魔力強化、V 防禦轉化、B 絕地反擊；均衡：Z 目前型態攻擊、X 魔力爆發、V 變換型態。
- 新角色 1 級，最高 30 級，每升級 +5 AP +3 SP；通用技能上限 3 級，職業技能為 3 或 5 級。
- 專屬技能必須完成職業突破任務後才解鎖；通用技能完成新手任務後取得，隱藏技能固定不可升級。
- 既有任務內容尚未完成：本次提供 `systems/skill_quest_events.py` 供未來任務系統在完成任務時呼叫；**現在不會無條件贈送技能**。測試真實 Pygame 畫面請看 `tools/capture_v9860_skill_game_sdl.py`。
- 敌人 AI 尚未實裝。本次具有可運作的攻擊／範圍／減傷計算和敵人接入接口，但沒有自行放置新魔物或修改原地圖。正式像素風特效與敵人系統留待後續階段。

## V9.8.64 近戰法師技能特效與判定影格

已整合最新三張棕髮持劍近戰法師 12 幀像素精靈圖，**強化斬擊／防禦轉化／絕地反擊共用唯一關鍵幀時間軸**，傷害與增益只在指定影格生效一次。請參考 `V9_8_64_PRECISE_MELEE_SKILL_FRAMES.md`，包含準確毫秒數、預覽、已知視角限制和測試結果。此版本未更換其他職業模型、地圖、商店與 NPC。

## V9.8.65 遠程法師技能動畫（增量更新）
本版延續 V9.8.64，新增遠程法師流星雨、魔力盾的透明逐格像素特效與精準關鍵幀判定；被動聚精會神、魔力強化加入短暫狀態星光。不變更職業技能效果數值，且不修改地圖、NPC、商店。詳細見 `V9_8_65_RANGED_SPELL_ANIMATION_INTEGRATION.md`。

## V9.8.66 — 遠程法師方向與星術特效修正
- 沿用 V9.8.65 的華麗流星雨影格，修正角色四方向施法、水晶施法起點、法陣與傷害中心對位。
- 魔力盾改為以角色身體為中心的 12 格球形星術護罩；施法方向隨角色面向，0.26 秒才建立護盾。
- 詳見 `V9_8_66_RANGED_DIRECTION_AND_GIF_STYLE.md`；不更動其他職業與地圖美術。


## V9.8.71 戰鬥姿態與四方向技能素材

均衡型法師在戰鬥中改為無書、直接手持藍色能量弓／光束刃模型；魔力斬採四方向近距離劍氣，魔力箭改成更顯眼的飛行能量箭。詳見 `V9_8_71_BALANCED_COMBAT_POSE_AND_DIRECTIONAL_FX.md`。

## V9.8.72 均衡型法師持武角色動作

已接入 12 格近戰持光束刃揮斬、12 格遠程拉弓放箭及四方向 6 格持武行走；戰鬥時由角色動作圖替代上一版固定站姿。保留 0.408 秒魔力斬命中和 0.30 秒魔力箭放箭，技能與其他系統數值不變。完整規格及注意事項：`V9_8_72_BALANCED_ACTOR_ANIMATION.md`。目前只有程式／素材及靜態測試，尚無 Pygame 實際遊玩驗收。


> V9.8.79 RECOVERY CHECKPOINT: see V9_8_79_RECOVERY_NOT_FINAL.md. Not approved gameplay animation art.

## V9.8.91 Skill FX QA candidate

Quality fix from V9.8.90: removed obsolete composite actor/beam assets, enforced
one authored effect path for existing buffs/shields, and redrew the direction-
correct, range-clipped melee empowered slash VFX (100px/100°). The approved
balanced mage character art, arrow, slash, and burst mechanics stay unchanged.
This is **not final gameplay-visual acceptance**: see
`V9_8_91_SKILL_VFX_QA_AND_LIMITATIONS.md` for honest per-requirement status.


### V9.9.04 敵人動畫與數值整合

已接入 8 種普通怪 + 3 種精英怪的 AI 原始圖集攻擊動作，並啟用 `data/enemies/enemy_stats_v1.json` 的獨立數值與擊敗經驗值。**此版並未建立戰鬥地圖或實作武器掉落，也未完成真實 GameScene 視覺驗收**。詳見 `V9_9_04_ENEMY_AI_ART_STATS_INTEGRATION_AND_QA.md`。
