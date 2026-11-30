# V9.8.44｜地圖切換／網站部署完整性修正

## 問題定位
- V9.8.43 的 Colab 只確認六張地圖 JSON 存在與出口目標有效，沒有透過實際 `GameScene.handle_event(E)` 轉換地圖並重繪。
- 先前公開 GitHub 儲存庫根目錄可見 `magic_academy_rpg.tar.gz`，但 index.html 曾指向 `magic_academy_publish_app.tar.gz`，部署封裝名稱不一致，無法保證網站載入的是預期遊戲。
- 瀏覽器快取可能保留同名舊 `.tar.gz`，所以新版使用含版本號的遊戲壓縮檔，並修改 `index.html` 參照。

## 本次修正
1. 將 Colab 的發佈 APP 固定命名 `magic_academy_rpg`，並使網頁載入器指向 `magic_academy_rpg_v9844.tar.gz`（本次唯一檔名）。
2. Pygbag 建置後直接解開網頁用的 `.tar.gz`，逐項比對六張地圖 JSON 與六張背景 PNG SHA256；任一缺失或內容不同即停止推送。
3. 在 Colab 使用 Pygame SDL 觸發實際 E 鍵：入口→大廳→圖書館／教室／商店／鐵匠舖→返回大廳→入口；擷取六張真實遊戲截圖。
4. 轉場時清除上一張地圖殘留的載入錯誤狀態，保證新地圖會重新排程載入。
5. 只有測試全部通過才允許 `git push`；確認遠端 commit 包含同版本 index 與地圖封裝。
6. 保留 V9.8.43 玩家選單中文修正、六張地圖美術、碰撞、NPC 和商店功能；森林地圖仍移除。

## 驗證狀態
- 本地可驗證：六張地圖及背景檔 SHA256、Python 程式語法、ZIP 完整性、靜態出口關係。
- 需 Colab 環境：pygame-ce 實際 E 轉場、六張真實 SDL 截圖、繁中字型安裝、Pygbag 建置和網頁用 archive/hash 比對。
- 需使用者明確執行：Colab 最後一格使用 GITHUB_TOKEN 推送；本環境沒有擅自推送。
- 需上線後確認：Github Pages 瀏覽器實際操作與快取清除後的版本顯示。
