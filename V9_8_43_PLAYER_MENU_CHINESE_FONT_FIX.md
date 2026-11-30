# V9.8.43 玩家選單中文字型修正（待 SDL 實測）

- 修正 V9.8.42 ZIP 缺少中文字型而仍以 pygame 預設字型繪製中文的根因。
- 主畫面、背包、角色資訊、屬性配點與快捷列統一使用 `ui/font_support.py`；無字型不再無提示地顯示方框。
- 專案原始 ZIP **不內含字型檔**。Colab 在正式建置前取得 Google Fonts 的 Noto Sans TC，並一起附上 SIL Open Font License。
- 新增 `tests/test_v9843_menu_font_layout.py`：字型缺字、按鈕和卡片文字寬度、1280×720 和 960×540 SDL 畫面檢查。
- GitHub 上傳前必須全部通過字型與 SDL 測試，測試失敗直接停止推送。
- 完整六張地圖、已刪除森林、遊戲功能及座標不變。
- 本地缺少 pygame，未完成本環境真實 SDL 截圖，不能宣稱已通過實際繪製驗收。
