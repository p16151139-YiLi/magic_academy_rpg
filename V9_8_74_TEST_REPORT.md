# V9.8.74 測試報告（本機）

- 針對本輪技能動畫及既有技能時間軸：`python -m unittest ... -q` **39 PASS / 0 FAIL**。
- Python 動畫程式檔 compileall：PASS。
- 全專案舊驗證腳本 `python tests/run_all_tests.py`：**9 PASS / 18 FAIL**（本機環境）。
- 上述 18 項中，有 **3 項因沒有安裝 pygame 模組而失敗**；其餘 **15 項與 V9.8.73 前次靜態回歸測試的失敗名單相同**，包含舊家具碰撞、測試替身、NPC 對話狀態及字型等。
- 所以本版**不能宣稱全專案 0 FAIL**。使用 Colab Notebook 安裝 pygame-ce 後應再執行 SDL 畫面與全專案測試。
- 目前尚未在正式遊戲 GameScene 中逐格播放驗收，也未部署 GitHub Pages。

參閱 `V9_8_74_STABLE_SKILL_BODY_FIX.md`；此次修正範圍為角色外觀的切換與扭轉，不含全部舊測試問題。
