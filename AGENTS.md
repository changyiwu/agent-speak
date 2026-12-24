# agent-speak（專案藍圖）

> 跨 Agent 通用的專案藍圖。Claude Code 經 `CLAUDE.md` 的 `@AGENTS.md` 讀到本檔。

全域技能 `speak` 的來源 repo：Edge-TTS 台灣中文語音回覆，備援順序是串流 → 整檔播放 → 作業系統內建語音（Windows SAPI／macOS `say`）。技能在 `skills/speak/`，測試在 `tests/`。

## 工作約定

- 同步：GitHub `changyiwu/agent-speak`（公開）；Obsidian 筆記 `agent-speak/專案工作流程.md`。
- 開工先讀 `handoff.md`，收工整份重寫。它不進 git，只放下一個 session 要用的事。
- 本檔只放長期有效的規則。歷史、決策理由、踩坑經過寫 Obsidian 筆記，或看 `git log`。
- 回應與文件用繁體中文。產出放 `output/`，不進 git。
- `shared-tools.lock.json` 列的檔案是 media-toolkit 的副本，不就地改：回 media-toolkit 改正本再同步。
- 程式新增第三方套件的匯入時，登記進 `requirements.txt`。

## 專案專屬規則

- **`speak.ps1` 必須用 `pwsh` 執行**。它是 UTF-8 無 BOM，Windows PowerShell 5.1 會在 parse 階段就失敗（`Unexpected token ')'`、`The string is missing the terminator`）。看到這種語法錯誤是用錯直譯器，不是腳本壞掉。
- **`pwsh` 可能是 winget 的 MSIX 版**，實體在 `C:\Program Files\WindowsApps\Microsoft.PowerShell_*`。沙箱看不到 `WindowsApps` 會誤報未安裝，不要重裝。
- **講稿不直接插進 shell 命令字串**，一律寫成 UTF-8 暫存文字檔再用 `-File` 傳入。
- **呼叫 Edge-TTS 用 `python -m edge_tts`，不跑 `edge-tts.exe`**：它沒有簽章，Windows 智慧型應用程式控制會封鎖（錯誤碼 4551），pwsh 會誤報成 `StandardOutputEncoding is only supported when standard output is redirected`。
- **讀音表讀不到或壞掉時，安靜地照原文念**，不報錯。`tts_lexicon.py` 只讀技能自帶的 `tts-lexicon.md`（設了 `TTS_LEXICON` 就改讀它指的表），不 import 別的 repo 的程式。
- **repo 是公開的**：commit 前掃敏感資料與不該公開的素材。電腦名、各台的依賴與安裝狀態只寫在 `handoff.md`。
- commit、push、動到全域技能目錄都要使用者授權。
- 四個 Agent 的安裝來源固定為 `skills/speak/`，安裝名稱由 frontmatter 的 `name: speak` 決定。技能內容或副本改過後，用 `skill-sync` 更新安裝副本；安裝副本與語音依賴不跨電腦同步，每台各做一次。
- 測試兩套都要跑：`python -m unittest discover -s tests` 與 `pwsh -NoProfile -File tests/test_speak.ps1`（後者不在 media-toolkit 的 `doctor.py` 裡，要手動跑）。
