# 輕小說工作區

[English](README.md) · [简体中文](README.zh-cn.md) · 繁體中文

在本機匯入輕小說、依閱讀進度搜尋原文，並產生附有出處引用的分析。

## 目錄

- [開始使用](#開始使用)
  - [使用 AI 助理快速開始](#使用-ai-助理快速開始)
  - [工作流程技能](#工作流程技能)
- [閱讀與分析](#閱讀與分析)
- [命令列參考](#命令列參考)
  - [選用的命令列環境](#選用的命令列環境)
  - [輸出語言](#輸出語言)
  - [獨立指令](#獨立指令)
- [選用服務](#選用服務)
- [專案參考](#專案參考)

## 開始使用

### 使用 AI 助理快速開始

1. 為小說選擇小寫 ID，例如 `example-novel`。每部小說使用一個獨立資料夾。
2. 在 Codex 中開啟此工作區，請它新增 `example-novel`，並將來源檔案匯入第 `1` 卷。提供檔案路徑、書名及分卷順序。
3. 如果想自行整理檔案，先請 Codex 建立小說資料夾，再依格式及卷號放入 `original/`。整理後請 Codex 匯入。

   ```text
   novels/
   └── example-novel/
       └── original/
           ├── epub/1/volume-1.epub
           ├── html/1.5/bonus.html
           └── txt/2/volume-2.txt
   ```

4. 告訴 Codex 讀到哪裡，再請它在目前的閱讀範圍內搜尋台詞或解讀段落。

資料夾結構可參考[空白範例資料夾](novels/.example)。新增小說時，工具會建立中繼資料、閱讀進度檔案和輸出資料夾。

### 工作流程技能

工作流程說明位於 [.agents/skills](.agents/skills)。可從技能選擇器選取、輸入加上 `$` 的技能名稱，或直接描述工作。

| 技能 | 請求範例 | 用途 |
| --- | --- | --- |
| `$novel-import` | 匯入 example-novel 第 1 卷 | 複製或掃描本機原始檔案 |
| `$novel-download` | 預覽獲准存取的輕小說文庫目錄 | 預覽、下載指定分卷或繼續下載 |
| `$novel-process` | 重新處理 example-novel | 產生標準章節 TXT 並更新索引 |
| `$novel-search` | 找出提及某個角色的段落 | 檢索段落及引用編號 |
| `$novel-analyse` | 分析這段對話是誰說的 | 分析段落、角色、關係和時間軸，或產生摘要 |
| `$novel-progress` | 把第 1 卷標為已讀 | 查看或更新防劇透範圍 |
| `$novel-export` | 將第 1 卷匯出為 EPUB | 產生分卷 TXT 或 EPUB |
| `$novel-validate` | 檢查 example-novel | 檢查來源、索引、匯出檔和知識紀錄 |

## 閱讀與分析

新小說的閱讀範圍為空。可標記已讀分卷，或指定目前章節與最後讀完的段落。段落設為 `0` 時不包含目前章節。設定章節時省略段落，表示整章已讀。若只設定目前分卷而未指定章節，則只開放已讀分卷。來源檔案變更後，可重新確認進度以讀取更新的章節。若要在單次請求中讀取未讀內容，加上 `--allow-spoilers`。

搜尋支援片語及 `沙季`、`約束` 等短詞，可依分卷、章節及閱讀範圍篩選。引用格式為 `[小說ID|卷ID|章節ID|P001]`。執行 `analysis-guide --workflow passage` 取得共用分析指引與標題。要儲存時，使用 `save-knowledge` 儲存附有引用的 Markdown。紀錄包含證據雜湊值，便於驗證時辨識過期引用。

## 命令列參考

### 選用的命令列環境

需要 Python 3.11 或更新版本。在工作區根目錄的 PowerShell 中執行。

```powershell
python -m venv .venv
$Python = ".\.venv\Scripts\python.exe"
& $Python -m pip install -r requirements.txt
& $Python -m scripts.cli init
& $Python -m scripts.cli list
```

`init` 會顯示 SQLite FTS5 是否支援三元組斷詞。缺少這項功能時，新索引採用子字串搜尋。更換 SQLite 版本後可重建索引。

### 輸出語言

編輯 `config.json` 中的 `language` 物件。

```json
{
  "preferred": "zh-TW",
  "fallback": "en",
  "preserveOriginalText": true
}
```

- `preferred` 選擇 Codex 和 Gemini 的回答及分析標題語言。可設定為繁體中文 `zh-TW`、簡體中文 `zh-CN`、英文 `eng` 或 `en`，以及日文 `ja`。語言代碼不區分大小寫。
- `fallback` 是無法使用偏好語言時採用的備用語言。
- `preserveOriginalText` 必須為 `true`。小說段落、引用和匯出都保留原文。

指令名稱及診斷訊息使用英文。

### 獨立指令

```powershell
& $Python -m scripts.cli add --novel example-novel --title "範例小說"
& $Python -m scripts.cli import --novel example-novel --source "C:\Books\volume-1.epub" --volume 1
& $Python -m scripts.cli status --novel example-novel
& $Python -m scripts.cli progress --novel example-novel --completed 1
& $Python -m scripts.cli search --novel example-novel --query "約束" --volume 1
& $Python -m scripts.cli process --novel example-novel
& $Python -m scripts.cli index --novel example-novel --rebuild
& $Python -m scripts.cli export --novel example-novel --format epub --volume 1
& $Python -m scripts.cli validate --novel example-novel
```

省略 `--source` 時，`import` 會掃描整理好的 `original/`。每個 EPUB 對應一卷，每個儲存的 HTML 對應一章。使用 `--volume-order` 和 `--chapter-order` 指定順序。TXT 的章節界線不清楚時，若檔案只有一章可使用 `--single-chapter`，也可分割副本或調整 `processing.chapterHeadingPattern`。使用 `--format txt` 可匯出合併後的分卷文字。使用 `index --rebuild` 可從標準章節檔重建搜尋索引。

## 選用服務

**Gemini。** 複製 `.env.example` 為 `.env`，並設定 `GEMINI_API_KEY`。啟用 `llm.enabled`，以 `llm models --allow-network` 查詢可用模型，再設定 `llm.model`。可執行 `llm test --allow-network` 測試。若要將選定段落傳送給 Gemini，啟用 `llm.allowCloudContent`，並在 `chat --novel example-novel` 或 `ask --novel example-novel --question "誰在說話？"` 加上 `--allow-cloud`。聊天支援 `/help`、`/search`、`/progress` 和 `/status`。工具遵守閱讀範圍，只在範圍相同時使用歷史紀錄。本機請求限制無法保證零費用。 [Google AI Studio](https://aistudio.google.com/apikey)

**輕小說文庫（Wenku8）。** 確認網站允許此類存取後，啟用 `download.enabled`。執行 `download --novel example-novel preview --source NOVEL_ID --allow-network --confirm-source-policy` 預覽目錄。使用 `fetch --source NOVEL_ID --volumes 1`，並加上相同授權參數以下載指定卷。以 `status` 查看快取，或執行帶有授權參數的 `resume` 繼續下載。完成後執行 `process`。下載器會查核網站規則、限制請求頻率、遵循 `Retry-After`，並從已驗證的快取繼續。

## 專案參考

| 路徑 | 內容 |
| --- | --- |
| `novels/.example/` | 納入版本控制的空白目錄範例 |
| `novels/<id>/original/` | 私有來源檔案副本 |
| `novels/<id>/processed/` | 標準章節 TXT 與清單 |
| `novels/<id>/index/` 和 `cache/` | 可重建的搜尋索引與下載快取 |
| `novels/<id>/exports/` | 選用的分卷 TXT 與 EPUB |
| `novels/<id>/knowledge/`、`analysis/`、`conversations/` | 私有知識紀錄、分析與選用的 Gemini 歷史 |
| `scripts/`、`prompts/`、`templates/` | 命令列工具、AI 提示與文件範本 |
| `tests/` | 合成測試資料與離線測試 |

Git 會忽略小說資料、憑證與產生的檔案。`.example` 只保留資料夾預留檔。發布前請檢查已暫存的檔案，並另外備份私有小說資料夾。

安裝 `requirements-dev.txt` 後，執行 `& $Python -m pytest` 驗證。測試使用合成段落及模擬網路回應。實際的 Gemini 及輕小說文庫存取需要個別授權驗證。可匯入無 DRM 的 EPUB2 和 EPUB3。若要匯出含插圖的 EPUB，請啟用 `processing.includeIllustrations`，並在本機保留支援的點陣圖插畫。
