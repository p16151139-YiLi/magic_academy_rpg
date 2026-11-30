# V9.8.65 遠程法師星術技能動畫整合

## 版本基礎
- 以完整 **V9.8.64** 為來源增量更新；原本地圖、NPC、商店、物件碰撞、角色精靈圖、近戰三招精靈圖皆保留。
- 使用者認可的職業視覺：**遠程法師是銀紫髮、紫帽、星術法杖**，不是均衡型法師的魔法弓。
- 流星雨的新美術從逐格生成的紫銀星陣及隕星影格轉為透明 PNG；原 GIF 棋盤背景經清理後另有局部薄化的亮色細節，故仍屬首次整合用美術版本。
- 魔力盾由既有紫色星術盾精靈圖和新生成星陣紋理合成，**不是全新原創的手繪護罩逐格美術**，請檢查視覺是否足夠精緻。
- 不把角色與特效焊成同一張圖。角色永遠從 `assets/characters/sprites/ranged_mage/` 載入。

## 按鍵與判定
- `Z` 流星雨：12 影格、全演出 0.975 秒，在索引 8（第九格）**0.650 秒**結算 AoE 傷害一次。即原技能資料的 0.65 秒施法時間；半徑 130、指定距離 600、22MP、12 秒冷卻等原數值不改。其餘顯示影格只負責隕星餘波，不重複結算。
- `X` 魔力盾：12 影格、全演出 0.780 秒，在索引 4（第五格）**0.260 秒**開始實際護盾。保持原本 MP、護盾比例、持續時間及冷卻數值；護盾仍存在期間顯示淡紫色常駐護罩，耗盡後消失。
- `聚精會神`（被動）：不需要手動施法，真的回復 MP 時顯示短暫紫銀符文。
- `魔力強化`（被動）：不需要手動施法，遠程法師施放魔法彈、流星雨時顯示短暫法杖星術光；最大 MP 轉魔攻公式不變。
- 四技能生效仍受新手／職業突破解鎖限制；不會為了展示自動解鎖。

## 同步與風險
- `systems/skill_animation_timeline.py` 目前是施法與 gameplay event 的唯一時間來源。
- `systems/combat_skills.py` 按同一段 dt 推進 pending 事件及特效影格，避免提前傷害、重複命中。
- `systems/ranged_skill_art.py` 在 Pygame 內顯示分離的精靈圖；Pillow GIF 預覽只用來檢查素材，不可當作「已通過 Pygame 實機驗收」。
- `systems/combat_skill_renderer.py` 保留其他技能原有回退特效，不以新素材覆寫近戰或均衡型。
- 新效果採左右上下相同的地面星陣及護盾素材（方向中性），職業角色仍有自己的上下左右動畫。尚未提供四方向獨立手工製作的特殊施法動作。
- 目前缺真正敵人 AI / 劇情解鎖的完整遊玩端到端測試；這輪僅驗證已有敵人目標時的獨立遊戲規則與檔案格式。

## 測試
- `python -m unittest tests.test_v9865_ranged_keyframe_rules tests.test_v9864_art_assets tests.test_v9860_real_skill_rules tests.test_v9863_profession_animations tests.test_v9862_profession_sprites tests.test_v9861_profession_skill_tree -q`
- 預覽檔：`Magic_Academy_V9865_Ranged_Skill_Review`，是同一版遊戲角色圖 + 技能透明影格的 Pillow 合成預覽。
