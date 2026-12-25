# Repository Guidelines

本文件是組員、Codex 與 Claude Code 共用的 repository 規範；文中路徑皆相對於 repository 根目錄。規範變更統一更新本文件，根目錄的 `AGENTS.md` 與 `CLAUDE.md` 僅保留讀取入口。

## 期末專題接手與操作規範

| 任務 | 入口與做法 |
| --- | --- |
| 查閱正式結果或整理實驗數字 | 先讀 [M1／M2／M3 實驗結果](final-project-results.md)，再依連結對照逐題 JSON、實際節錄、技能 ID、記憶決定與 API 用量紀錄。這類工作直接使用已保存的輸出。 |
| 啟動、展示或離線驗證 | 使用 [README 的期末專題執行入口](../readme.md#期末專題執行入口) 和 [修改範圍對照](../readme.md#期末專題接手)。網頁驗收用合成題，離線測試使用模擬回覆。 |
| 重現或接續正式實驗 | 先確認組員授權的題號、階段、供應商、模型、輸出目錄與是否允許呼叫 API 或載入 `.env`。新一輪用獨立輸出目錄，接續時使用原本的固定索引與設定。M3 的 `--batch` 可能提交 `SKIP` 後接著作答，凍結後會執行剩餘的 held-out 題目。 |

人工審查以 `input/reference_answers.json` 和結果中的實際節錄為準。任務只要求提出評分或記憶提議供確認時，先回報，等組員確認後才登錄或提交。Held-out 使用同一份凍結記憶。啟用模型 API 前，確認程式使用官方端點，並讓程式載入金鑰，避免把金鑰內容列入回覆、指令紀錄或文件。

### 多模型實驗執行準則

1. **每個模型各跑完整一輪 M1 → M2 → M3。** 同一輪固定供應商、模型 ID 與生成設定。省略 `--provider` 和 `--model` 時使用 `gemini-3.5-flash-lite`。切換至 OpenAI 時使用 `--provider openai --model <模型 ID>`，由官方 Responses API 執行。Gemini 與 OpenAI 分別使用 `GEMINI_API_KEY` 和 `OPENAI_API_KEY`。 [模型設定與命令](../readme.md#批次模型與-api-設定)
2. **跨模型固定實驗條件。** 沿用同一份 Q01–Q08 題庫、作答順序、adaptation／held-out 分組、參考答案及評分規則。M2 和 M3 使用同一份索引、檢索排序、節錄上限、上下文及技能路由。比較同一方法時沿用該方法的提示詞及兩邊共同支援的生成設定，並記錄兩個 API 各自使用的設定。
3. **每輪 M3 從空記憶開始。** M3 使用同供應商、同模型的 M2 結果作基準。作答、`--grade`、`--review-add` 與續跑都沿用該輪的模型與目錄參數。Q01–Q04 逐題作答、評分並處理記憶提議。最後一題的決定提交後確認已凍結，再執行 Q05–Q08。策略內容由各輪實驗各自產生，held-out 只讀該輪的凍結記憶。 [M3 執行流程](../readme.md#期末專題-m3--自適應記憶)
4. **每輪使用獨立輸出目錄。** `--output-dir` 與 `--m2-output-dir` 指到 `<模型 ID>` 的上層。新增模型不覆寫既有 Gemini 結果，續跑時沿用本輪原本的程式、題庫、索引與目錄。彙整時按供應商、模型、方法與階段列出正確率、grounding 和 API 回報用量。M3 的 `ADD` 和 `SKIP` 提議都計入用量，失敗與重試另外記錄。 [正式比較範例](final-project-results.md)

## 專案結構與模組分工

本專案為資訊檢索與生成式人工智慧課程的**小組網頁搜尋引擎專題**。作業要求以 `題目/termProjectI_Web_Search_Engine.zh-TW.txt` 為依據，環境設定見 `readme.md`。

- `code/frontend/`：React、TypeScript 與 Vite；`src/` 放元件與樣式，`src/assets/` 放匯入的圖片，`public/` 放直接提供的靜態資源。
- `code/backend/`：Flask API；`app.py` 定義路由，`environment.yml` 管理 Conda 環境。
- `題目/`：作業規格與文字版本。

前端透過 Vite 的 `/api` 代理呼叫 Flask。後端提供 `/api/health`、`/api/search` 和 `/api/qa`。Demo 入口於啟動時載入一份離線索引，供關鍵字搜尋和文件問答使用。

## 架構與協作邊界

- **離線流程**：以 PostgreSQL 官方文件為搜尋語料，爬取後存入 SQLite，再做前處理並產出索引檔。文件欄位建議包含 `doc_id`、`url`、`title`、`text`、`fetch_time`。
- **查詢流程**：React → Flask API → 搜尋核心 → 既有索引與資料集。啟動時載入索引，不在查詢期間爬取、重建索引或重新擬合 IDF。
- **模組分工**：`app.py` 負責 API，`search.py` 負責查詢排序。爬蟲、離線建索引、共用前處理及評估各自拆分。文件與查詢共用前處理，API 與評估共用搜尋核心。
- **索引交付**：離線建索引從 SQLite 文件產出倒排索引與文件集合統計。交付時須對齊穩定的 `doc_id`、共用前處理、TF／IDF 定義、postings（詞對應文件 ID 與詞頻）、文件頻率和文件向量 L2 範數。正式 SQLite 欄位及索引檔格式待資料集、索引與搜尋負責人確認。
- **搜尋介面**：`SearchIndex` 接收同一份索引快照的文件、postings、IDF、文件範數及前處理函式。`search(query, top_k=10)` 回傳 `(indexed_count, hits)`，核心結果保留 `doc_id` 供評估使用。現階段核心以原始詞頻乘上交付的 IDF 計算權重。測試專用斷詞為小寫英數及底線，測試 IDF 為 `ln((N+1)/(df+1))+1`。正式前處理與權重定義仍待組員對齊。

小組依爬蟲、索引、搜尋／API、前端／評估分工，相關性判定共同參與。先完成必做檢索流程與本機展示，再考慮 BM25 等加分項目。

## 搜尋 API 契約

前端呼叫 `GET /api/search?q=SQL`。`q` 為必填的查詢字串，應做 URL 編碼。後端去除查詢的首尾空白後再驗證與搜尋。開發期間可先使用下列 JSON 範例。

**有命中（`200`）**。 `indexed_count` 是索引涵蓋的文件總數。`results` 最多包含 10 筆正分結果，依分數由高到低排列，同分依 `doc_id` 升冪。每筆結果包含 `title`、`url`、純文字 `snippet` 和數值 `score`。摘要合併連續空白後取前 75 個以空白分隔的詞。

```json
{
  "indexed_count": 3,
  "results": [
    {
      "title": "PostgreSQL Indexes",
      "url": "https://www.postgresql.org/docs/18/indexes.html",
      "snippet": "Indexes can help retrieve rows faster.",
      "score": 0.82
    }
  ]
}
```

**未命中（`200`）**

```json
{"indexed_count": 3, "results": []}
```

**缺少 `q` 或去除首尾空白後為空字串（`400`）**

```json
{"error": "invalid_query"}
```

**有效查詢但搜尋核心尚未配置（`503`）**

```json
{"error": "search_unavailable"}
```

## 檢索與資料規範

倒排索引、TF-IDF 與餘弦排序須自行實作；不得以搜尋服務或 `TfidfVectorizer` 取代。記錄 TF／IDF 定義，查詢沿用文件集合的詞彙表與 IDF。

爬蟲須遵守主機白名單（含重新導向）、robots.txt、可識別的 User-Agent 與每主機至少兩秒間隔；設定逾時、嘗試上限並保留失敗紀錄。目標為 200–1,000 個有效、不重複且文字非空的公開 HTML 網頁。

搜尋最多回傳 10 筆正分結果，處理空白、詞彙表外及無結果查詢。介面顯示索引網頁數、標題、HTTP/HTTPS 連結、純文字摘要與分數，不直接渲染爬取的 HTML。

## 期末專題 M1（Direct LLM）

期末專題以 [FinalProject.pdf](../期末題目/FinalProject.pdf) 為依據。M1 是 M2 和 M3 的直接問答對照組。模型選擇、跨模型控制條件與續跑方式依 [多模型實驗執行準則](#多模型實驗執行準則)。

### 題庫與模型輸入

| 題庫檔案 | 題號 | 實驗階段 |
| --- | --- | --- |
| `input/adaptation.json` | `Q01`–`Q04` | 適應 |
| `input/held_out.json` | `Q05`–`Q08` | 保留測試 |

兩份檔案皆為 JSON 陣列，每題只含 `question_id` 和 `question`。題號跨檔唯一，階段由檔名辨識。參考答案與預期拒答另存於評分資料。

**每次呼叫的使用者輸入只放 `question` 的原始自然語言文字。** 固定的共用回答格式指示放在系統指示。M1 不檢索文件，也不傳入題號、實驗階段、參考答案、評分、技能、記憶或前一題的對話。

> 請以問題使用的語言簡潔回答。若資訊不足以可靠作答，請明確說明。只輸出答案文字。

### 模型回答與結果檔

**模型只生成 `respond` 的答案文字。** 程式將答案原樣存入 `respond`，並組裝整份結果 JSON。`question_id` 和 `question` 取自題庫，`provider`、`model` 和 `method` 取自執行設定，`usage` 取自 API 回報的 token 用量。`score` 由程式初始化為 `-1`，評分後填 `0` 或 `1`。未評分的結果排除於正確率計算。

每題一份 JSON，路徑格式為 `output/v1/{model}/m{num}/{model}_m{num}_Q{num}.json`。例如 `output/v1/gemini-3.5-flash-lite/m1/gemini-3.5-flash-lite_m1_Q01.json`。下方答案與 token 數字為格式示例，實際用量以 API 回報為準。

```json
{
  "question_id": "Q01",
  "question": "What does VACUUM do in PostgreSQL?",
  "method": "m1",
  "provider": "gemini",
  "model": "gemini-3.5-flash-lite",
  "respond": "VACUUM reclaims space occupied by dead tuples for reuse.",
  "usage": {
    "input_tokens": 32,
    "output_tokens": 18,
    "total_tokens": 50
  },
  "score": -1
}
```

### 執行與續跑

- **指定單題**時，以題號從兩份題庫找到問題。若同名結果已存在，保留原檔並提示停止，不呼叫 API。
- **整批執行**時，先讀 `adaptation.json`，再讀 `held_out.json`，各自依檔內順序執行。呼叫 API 前檢查結果檔，跳過已有結果的題目。
- **API 呼叫失敗**時，記錄題號、時間及錯誤類型後停止執行。保留已完成的結果，失敗題不產生答案檔。重新執行批次即可從第一道尚未完成的題目接續。

## 期末專題 M2（Static RAG）

下列連續視窗規則適用於 v1，網頁問答預設沿用 v1。[v2 回歸實驗](../code/backend/experiments/v2/README.md) 沿用相同題庫、排名和證據上限，改以問法決定 SQL 指令文件的節錄章節。該版本的 M1–M3 預設寫入 `output/v2/{model}/`，M3 僅搭配同一輪的 v2 M2。

- 固定使用 `code/backend/data/index-pg18.json`。將原題交給 `SearchIndex.search`，最多取五筆，維持原排序。每篇從全文選出涵蓋最多不同有效查詢詞的連續 150 詞，同分取較早出現的節錄。
- M2 共用 M1 的題庫、模型、生成設定及答案格式指示。可信規則與選定技能放在系統指示，原題和文件證據分別放在使用者訊息的兩個部分。沒有命中時不載入技能，證據為空陣列，仍沿用同一次回答呼叫。
- 結果保留 M1 的欄位，另存 `index_snapshot`、`skill_id`、`retrieved_documents`、`abstained`、`citations` 和 `grounded`。`retrieved_documents` 依搜尋名次記錄 `doc_id`、`title`、`url`、`score` 和實際傳入模型的 `excerpt`。
- `doc_id=8` 的模型引用格式為 `[D08]`。同一括號內以逗號分隔的 ID 會逐一驗證，例如 `[D08, D219]`。`citations.doc_ids` 依首次出現順序保存本題證據中的有效 ID 整數。`citations.invalid_ids` 以 `[ID]` 格式保存未通過驗證的 ID，原始引用文句留在 `respond`。若有無效引用，整題狀態為 `invalid`。其餘情況依有效引用、無引用作答或無引用拒答分為 `valid`、`missing`、`not_applicable`。拒答以 `[INSUFFICIENT_EVIDENCE]` 開頭。
- `score` 初始為 `-1`，`grounded` 初始為 `null`。人工依參考答案評正確性，並對可回答題檢查引用的節錄是否支持答案。正式輸出在對應模型的 `m2/` 目錄，單題、批次和失敗續跑規則沿用 M1。
- 網頁問答以 `POST /api/qa` 接收含 `question` 的 JSON 物件，套用同一個問答流程。HTTP 200 回傳 `status`、`answer`、`skill_id`、`citations`、`sources`。`status` 分為 `answered`、`no_match`、`insufficient_evidence`。零命中時 `answer` 為 `null`；有命中但拒答時回傳去除拒答標記的說明。每筆來源包含 `citation_id`、`title` 與索引中的 `url`，只列本題驗證通過的引用。輸入無效回 `400`，問答未配置回 `503`，生成失敗回 `502`。網頁請求不寫入批次結果。

## 期末專題 M3（Adaptive RAG）

- 共用 M2 的索引、檢索、節錄、路由、技能、模型與生成設定。每次作答前，以同供應商、同模型的 M2 結果核對原題、索引、文件排名、節錄與技能。過往沒有 `provider` 欄位的基準結果視為 Gemini。M3 以原題匹配策略關鍵詞，最多選一條。同分取較早加入的一條。選到的策略以獨立資料附在證據之後，固定規則優先。
- 每次實驗從空記憶開始。Adaptation 依題庫順序逐題產生答案，先人工評分，再用本輪所選的模型呼叫一次 API 提議 `ADD` 或 `SKIP`。提議輸入只有當前題目的問題、回答、評分、簡短回饋及已核准的策略。只審閱通過格式、安全及容量檢查的 `ADD`。最多保存三筆，保留既有策略與順序。人工審閱負責排除語意重複、題目專屬答案和不當策略。
- `score` 由人工對照相同參考答案判定。可回答題的 `grounded=true` 須同時答對、有有效引用且關鍵主張受引用節錄支持。預期拒答題的 `grounded` 為 `null`。結果沿用 M2 欄位，另記 `phase`、`selected_memory_id`、`feedback` 及 `memory_update`。回答與更新用量分開儲存，`SKIP` 的更新用量仍計入。
- 逐題結果保存評分、待審閱提議及最後決定。以已提交的決定補齊 `memory.json` 和 `memory-updates.jsonl`，同一題的決定只套用一次。`calls.jsonl` 留存呼叫開始與結果，失敗或只有開始紀錄的呼叫如實記錄。第四題決定提交後自動產生 `freeze.json`，held-out 作答前比對凍結版本，只讀記憶。四題 held-out 都作答後才登錄評分。

## 安裝、開發與建置命令

以下使用 Windows PowerShell。前端命令在 `code/frontend` 執行：

```powershell
npm.cmd ci           # 依 lockfile 安裝
npm.cmd run dev      # 啟動開發伺服器
npm.cmd run build    # TypeScript 檢查與建置，輸出 dist/
npm.cmd run lint     # 執行 ESLint
npm.cmd run preview  # 預覽已建置的前端
```

依 `readme.md` 使用 Node.js 22.19.0 以上的 22.x；TypeScript 固定為 6.0.3，勿任意升級或略過相依檢查。

後端命令在 `code/backend` 執行：

```powershell
conda env create -f environment.yml
conda activate IRandGAI
python -m flask --app indexed_app:create_indexed_app run --debug
```

既有環境以 `conda env update --name IRandGAI -f environment.yml` 同步，使用 Python 3.12。前後端各開一個終端機。

在 `code/backend` 用下列命令預覽爬蟲資料，再查詢 `/api/search?q=SQL`：

```powershell
python -m flask --app sqlite_preview:create_preview_app run --debug
```

預覽以唯讀方式載入 `code/backend/data/documents-pg18.db`，在啟動時建立記憶體索引。Demo 入口 `indexed_app:create_indexed_app` 預設載入 `data/index-pg18.json`，可透過 `SEARCH_INDEX_PATH` 指定其他索引。單獨使用 `--app app` 時，搜尋端點會回傳 `503`。

## 程式風格與命名

沿用現有風格：TypeScript 使用兩格縮排、單引號且省略分號；React 元件使用 PascalCase，變數與函式使用 camelCase。Python 使用四格縮排與 snake_case。新增程式依功能拆分，避免持續堆疊於 `App.tsx` 或 `app.py`。

前端以 `eslint.config.js` 的規則為準，目前未設定 Prettier 或 Python formatter。修改前端依賴時，同時更新 `package.json` 與 `package-lock.json`；後端依賴記錄於 `environment.yml`。

## 測試與驗證

前端變更執行 build、lint 並檢查畫面。後端測試使用標準函式庫 `unittest` 與 Flask test client。在 `IRandGAI` 環境中，從 `code/backend` 執行：

```powershell
python -m unittest discover -s tests -v
```

搜尋／API 的第一個里程碑先以固定結果驗證 HTTP 狀態碼與回應格式，再用 3～5 篇測試文件和一份可手算的小索引，讓 API 跑過候選篩選、TF-IDF 與餘弦排序。核對分數、排名、無結果和空白查詢。這兩步可在前端和正式 SQLite 資料就緒前完成。

啟動後端後，另開 PowerShell 驗證：

```powershell
Invoke-RestMethod http://127.0.0.1:5000/api/health
```

預期 `status` 為 `ok`。新增測試框架時，須同步記錄執行命令；建議前端使用 `*.test.tsx`，後端使用 `tests/test_*.py`。

品質評估須固定資料／索引快照及 10 個查詢，依文件全文人工判定相關性，保存排名、文件 ID／網址、標記與理由。Precision@5 分母固定為 5，缺少結果算不相關；回報各查詢與平均值，分析至少兩個失敗案例。資料、索引與評估產物的存放位置及重現命令須記入 README。

## Commit 與 Pull Request

現有提交如 `backend init`、`add readme`，採簡短英文描述，尚無強制前綴。新提交應聚焦單一變更，使用具體動詞，例如 `add search endpoint`。

PR 請描述目的、改後行為、驗證命令與結果，並連結相關 issue。介面變更附截圖；API／資料格式變更附範例與相容性影響，整合前同步相關組員。未完成的驗證須明列原因。

## 設定與敏感資訊

不得提交 `.env`、金鑰或含敏感資料的紀錄；設定範例使用不含真實憑證的 `.env.example`。不要新增追蹤 `node_modules/`、`dist/`、Conda 環境或 `__pycache__/` 等產物。Flask `--debug` 僅供本機開發。
