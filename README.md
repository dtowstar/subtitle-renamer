# 字幕批次改名工具 Subtitle Renamer

把資料夾中的字幕檔（.ass / .srt / .ssa / .vtt …）自動配對到最相近的影片（.mp4 / .mkv / .avi …），並批次改成與影片相同的檔名，讓播放器自動載入字幕。

## 功能
- 選擇資料夾後自動配對，可包含子資料夾
- 依集數（`S01E02`、`EP02`、`- 02`、`[02]`、`第02話`）與檔名相似度配對
- 表格顯示影片與字幕的對應關係、缺少字幕的影片、多餘的字幕
- 雙擊可手動指定字幕（可多選）
- 保留語言後綴，例如 `.chs.ass`、`.cht.ass`
- 一鍵復原上次改名

## 使用
- **直接執行**：到 [Releases](../../releases) 下載 `SubtitleRenamer.exe`
- **用 Python 執行**：`python subtitle_renamer.py`（需要 Python 3 與 tkinter）

## 自行打包
```
pip install pyinstaller
pyinstaller --onefile --windowed --name SubtitleRenamer subtitle_renamer.py
```
