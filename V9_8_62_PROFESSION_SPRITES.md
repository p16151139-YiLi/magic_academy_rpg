# V9.8.62｜近戰、遠程法師角色精靈圖

本版直接以 **V9.8.61** 完整專案為基礎，只補足原本缺少的兩職業玩家精靈圖，保留原本均衡型法師動畫與全部既有遊戲場景。

## 新增檔案

- `assets/characters/sprites/melee_mage/idle.png`：256×256，4 方向 × 4 格。
- `assets/characters/sprites/melee_mage/walk.png`：384×256，4 方向 × 6 格。
- `assets/characters/sprites/ranged_mage/idle.png`：256×256，4 方向 × 4 格。
- `assets/characters/sprites/ranged_mage/walk.png`：384×256，4 方向 × 6 格。

每格 **64×64 RGBA 真透明 PNG**，方向順序依原專案 `data/characters/animation_config.json` 為 `down`、`left`、`right`、`up`。角色外觀參考既有 `melee_mage_portrait.png` 和 `ranged_mage_portrait.png`：近戰為棕髮、深藍金邊戰鬥法師，遠程為薰衣草髮、紫金法帽與法杖的魔法師。獨立製作，不是把均衡型角色換色，也沒有從任何合成地圖裁切角色。

## 使用方式

專案的 `systems/player_sprite_loader.py` 原本已按職業 ID 尋找 `assets/characters/sprites/<class_id>/idle.png`、`walk.png`，因此遊戲執行時會直接載入新角色圖，不需要修改動畫載入器或角色選擇畫面。角色進入遊戲場景後仍由 `PlayerEntity.draw()` 放大至 **96×96** 顯示；腳部碰撞仍使用原本的控制器矩形，不改動碰撞區域。

## 素材製作與限制

先依既有職業立繪，以原創繪圖方式生成兩職業的四方向角色外觀；再經程式去除不透明白背景、縮放成精靈單格，以及製作待機呼吸和走路腿部位移動畫。本階段的 4／6 格是可用於角色移動的**初版動作**，並非逐格重新手繪的高階走路動畫。素材生成的原始轉身參考圖與檢視圖可單獨下載，不放進執行遊戲專案以控制檔案大小。

`attack`／`cast`／`hurt` 三種動畫在原 V9.8.61 版本中**所有職業都沒有正式素材**，這次沒有假裝補齊；未來製作技能特效／角色動作時再分階段加入。均衡型原本的 `idle`／`walk` 保持原樣。

## 驗證

- 靜態 PNG 檢查：尺寸、透明背景、四方向、動作格不重複、各職業角色不同。
- `tools` 重建腳本為 `tools/build_v9862_class_sprites.py`；需另提供原始轉身參考圖，僅工具執行時需要 Pillow/OpenCV；**遊戲運行不需安裝這些繪圖工具**。
- 以上不是 Pygame 實機畫面驗證，尚未在此環境完成 SDL 執行測試；後續應用專案本身的遊玩畫面檢查角色與 NPC 比例、行走感與遮擋。
- **沒有修改**地圖、商店、NPC、碰撞、技能系統、現有職業立繪與均衡型精靈圖。
