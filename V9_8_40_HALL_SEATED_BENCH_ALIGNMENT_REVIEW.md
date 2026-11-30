# V9.8.40 大廳長椅 NPC 坐姿校準（待 Pygame 實機驗收）

使用 V9.8.39 的 `assets/maps/backgrounds/academy_hall.png` 真正背景與既有座位錨點比較，沒有從場景裁切家具或 NPC。`visitor_faye` 使用重新生成的獨立女性坐姿透明 PNG；`visitor_arden` 重新檢查既有獨立男性坐姿 PNG，校準後可用，因此不另行從素材表裁切。

- 左長椅：菲雅 `seat_anchor=(495,585)`
- 右長椅：亞登 `seat_anchor=(1162,585)`
- 可視高度：兩位皆 94 世界像素（沿用遊戲 `NPCSpriteLibrary.TARGET_VISIBLE_HEIGHT`）
- 座位錨點（互動與碰撞用）**維持不變**
- 僅修改椅子 `seated_foot_offset_y`：`10 -> 35`，視覺腳部底端由世界 `Y=595 -> Y=620`
- NPC 仍是獨立透明 PNG，長椅仍只使用既有背景；沒有新增重複長椅圖層
- 其他六張地圖、NPC 數量、對話、碰撞、出口不變
- 產生左右長椅細節前後比較、完整世界畫面以及攝影機 1280x720 畫面：皆使用專案 PNG 和座標繪製（不是 Pygame 截圖）

已執行座位綁定、透明像素、數量、碰撞資料與六張其他地圖內容一致性檢查。**尚未透過 Pygame 執行截圖或實機走動驗收。**
