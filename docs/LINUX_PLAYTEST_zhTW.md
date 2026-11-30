# Magic Academy Linux 試玩包

在 Linux x86-64 電腦解壓整個封包，保留 `MagicAcademy` 執行檔及同層 `_internal` 資料夾。到解壓目錄執行 `./MagicAcademy`。本版在 glibc 2.41 的 Linux 環境驗證，封裝的程式庫包含 glibc 2.38 相依性。需要可以顯示視窗的桌面環境。

「開始遊戲」選擇空白槽並建立角色，「繼續遊戲」可選擇已存進度。Linux 執行檔的資料保存在 `$XDG_DATA_HOME/magic-academy`，未設定 XDG 路徑時使用 `~/.local/share/magic-academy`。開發工作樹與試玩包使用各自的資料目錄。打包時只取 Git 已追蹤的基礎資料，工作區的新存檔槽不會被包進去。

- 移動使用 WASD 或方向鍵，互動及傳送按 E。
- Q 施放共通魔法彈。Z、X、V、B 依職業對應不同技能，解鎖後可查看遊戲左下方及技能樹。
- I 開背包、K 開技能樹。1 至 6 使用快捷欄道具。
- 從大廳找艾德溫院長開始調查。原始專案最新版可從大廳右側樓梯自由進入封存觀測塔，再由北側傳送門前往古代星象室。

本包可試玩目前的學院、符石草甸、古代遺跡、雙階段守門人、試煉塔與星象試煉場。守門人變形使用獨立鎧甲零件的位移與旋轉。普通與精英敵人共用受擊及退場特效。試玩包在 Linux 上以 SDL 虛擬顯示與音訊驗證。

開發工作區可透過 `PYTHON_BIN=/path/to/python bash tools/build_linux_playtest.sh /path/to/build` 重建。此次使用 Python 3.12、Pygame 2.6.1、PyInstaller 6.19.0，以及 Debian 套件提供的 Noto Sans CJK。繁體中文字型及其授權隨包附上。
