# 資訊檢索與生成式人工智慧小組專題

本專題使用 React + TypeScript + Vite 開發前端，Flask 提供後端 API，Python 環境使用 Conda 管理，名稱統一為 `IRandGAI`。

小組共用開發規範見 [docs/guidelines.md](docs/guidelines.md)，涵蓋架構、模組分工、程式風格與驗證要求；Codex 與 Claude Code 的入口分別為根目錄的 `AGENTS.md` 與 `CLAUDE.md`。

前後端專案已經建立好。取得 repository 後，依照以下步驟安裝相依套件即可，不需要重新執行 `create-vite` 或建立 React 專案。

## 開始前先準備

- Git：用來取得及同步專案。
- Node.js：建議使用 **22.19.0 或更新的 22.x 版本**，npm 會隨 Node.js 安裝。
- Conda：Anaconda 或 Miniconda 皆可，並確認 PowerShell 能使用 `conda`。

先在 PowerShell 確認工具可以正常執行：

```powershell
git --version
node --version
npm.cmd --version
conda --version
```

以下命令以 Windows PowerShell 為例。請先進入你電腦上的 **repository 根目錄**，也就是包含這份 `readme.md` 與 `code` 資料夾的位置，不需要使用其他組員電腦的絕對路徑。

```text
project1/
├── readme.md
├── 期末題目/
├── input/                 # 各版本共用題庫與參考答案
├── code/
│   ├── frontend/           # 共用網頁
│   └── backend/            # 共用 API、搜尋引擎與索引
│       └── experiments/
│           ├── v1/         # M1、M2、M3 與節錄規則
│           └── v2/         # 依問法選取文件章節，調整 M3 記憶策略比對
└── output/
    ├── v1/                 # 既有實驗結果
    └── v2/                 # Gemini 與 GPT 的八題回歸實驗結果
```

v2 的離線驗證、批次執行與續跑方式見 [v2 執行說明](code/backend/experiments/v2/README.md)。逐題評分、證據檢查與 token 用量見 [Gemini 實驗結果](output/v2/README.md) 和 [GPT 實驗結果](output/v2/gpt-results.md)。

## 前端：第一次安裝與啟動

在 repository 根目錄開啟第一個 PowerShell 終端機：

```powershell
cd code/frontend
npm.cmd ci
npm.cmd run dev
```

- `npm.cmd ci` 依照 `package-lock.json` 安裝套件，讓大家使用一致的版本。
- 使用 `npm.cmd` 可以避免 PowerShell 執行原則阻擋 `npm.ps1`。
- 啟動後開啟終端機顯示的網址，預設通常是 `http://localhost:5173`；若連接埠已被占用，以實際顯示的網址為準。
- 保持這個終端機運作，按 `Ctrl+C` 可停止前端。

目前 TypeScript 固定為 `6.0.3`，與專案使用的 `typescript-eslint` 相容。請直接使用 lockfile 安裝，不要自行升級成 TypeScript 7，或加上 `--force`、`--legacy-peer-deps` 略過相依套件檢查。

## 後端：第一次建立 Conda 環境與啟動

另外開啟第二個 PowerShell 終端機，從 repository 根目錄開始。

### 1. 建立並啟用環境

```powershell
cd code/backend
conda env create -f environment.yml
conda activate IRandGAI
```

`environment.yml` 已指定環境名稱 `IRandGAI`、Python 3.12 與 Flask。Conda 若詢問是否繼續安裝，輸入 `y`。啟用後，終端機前方應顯示 `(IRandGAI)`。

如果電腦已經有 `IRandGAI` 環境，跳過建立步驟，在 `code/backend` 改用以下命令同步需求：

```powershell
conda env update --name IRandGAI -f environment.yml
conda activate IRandGAI
```

確認目前使用的 Python 與 Flask：

```powershell
python --version
python -c "import sys; print(sys.executable)"
python -m flask --version
```

Python 應為 3.12.x，執行檔路徑應指向 `IRandGAI` 環境。

### 2. 啟動 Flask

接續上一步，目前已位於 `code/backend`：

```powershell
python -m flask --app indexed_app:create_indexed_app run --debug
```

開啟 `http://127.0.0.1:5000/api/health`，預期會收到：

```json
{"status": "ok"}
```

這個端點用來確認後端服務已啟動。搜尋 API 可用 `/api/search?q=VACUUM` 測試。

保持後端終端機運作，按 `Ctrl+C` 可停止服務。`--debug` 用於本機開發，修改程式後會自動重新載入。

### 3. 試用片語搜尋（加分項目）

在搜尋框輸入 `"create table"`，整個查詢用一對英文雙引號包住，即可要求內文中的詞依序相鄰。例如 `CREATE TABLE users` 會命中，`CREATE TEMPORARY TABLE users` 和 `TABLE CREATE` 不會。直接輸入 `create table` 則使用一般關鍵字搜尋。

也可以直接比較 API 回應：

```powershell
Invoke-RestMethod 'http://127.0.0.1:5000/api/search?q=create%20table'
Invoke-RestMethod 'http://127.0.0.1:5000/api/search?q=%22create%20table%22'
Invoke-RestMethod 'http://127.0.0.1:5000/api/search?q=%22order%20by%22'
```

後端先取片語中非停用詞的倒排索引交集，再對候選文件的內文斷詞，驗證是否有一段連續詞彙和片語完全相同。比對忽略大小寫，保留 `by` 等停用詞，並依斷詞規則處理標點和空白。通過驗證的文件用 TF-IDF 餘弦相似度排序，最多回傳 10 筆。空片語或全由停用詞組成的片語回傳零筆。現有的索引快照可直接使用。

## 之後每天開發怎麼啟動

安裝完成後，通常不需要每天重裝套件。前後端各使用一個終端機，以下仍從 repository 根目錄開始。

前端終端機：

```powershell
cd code/frontend
npm.cmd run dev
```

後端終端機：

```powershell
conda activate IRandGAI
cd code/backend
python -m flask --app indexed_app:create_indexed_app run --debug
```

Vite 會將 `/api` 代理至 `http://127.0.0.1:5000`。在前端網址輸入查詢即可展示。

## PostgreSQL 18 語料與新版 demo

爬蟲只追蹤 `www.postgresql.org` 的 `/docs/18/`，重新導向也必須在範圍內。種子網址為 `https://www.postgresql.org/docs/18/` 加上下列頁面檔名。

- `sql-commands.html`、`datatype.html`
- `sql-createtable.html`、`ddl-constraints.html`、`datatype-json.html`
- `transaction-iso.html`、`tutorial-window.html`、`sql-vacuum.html`

從 `code/backend` 重爬時，使用尚未存在的檔名，例如：

```powershell
conda activate IRandGAI
python crawler.py --db data/documents-pg18-next.db --max-documents 250
if ($LASTEXITCODE -eq 0) {
    python indexer.py --db data/documents-pg18-next.db --out data/index-pg18-next.json
}
```

爬蟲保留正規化 URL 唯一約束，並略過空白正規化後完全相同的正文。爬取摘要在同名的 `.crawl.log` 檔案末尾。有效頁不足 200 筆或缺少任一種子時，爬蟲以錯誤狀態結束，應先檢查紀錄再換新檔名重爬。

新版交付快照為 `data/documents-pg18.db`、`data/index-pg18.json` 和 `data/documents-pg18.crawl.log`。搜尋 API 與評估預設使用新版索引，SQLite 預覽、資料庫檢查與建索引預設讀取新版資料庫。從 `code/backend` 啟動：

```powershell
python -m flask --app indexed_app:create_indexed_app run --port 5000
```

Flask 預設載入 `data/index-pg18.json`。若目前的 PowerShell 曾將 `SEARCH_INDEX_PATH` 指向已移除的舊版索引 `data/index.json`，請先清除該環境變數再啟動 Flask。舊版 SQLite 仍保留在 `data/documents.db`。簡報可參考下方「快照比較」的歷史排名。

### 快照比較

新版收錄 250 篇 PostgreSQL 18 文件，8 個種子全數收錄。下表記錄當時以相同的 TF-IDF 餘弦排序比較兩版索引所得的名次。

| 查詢 | 對應專頁 | 舊版 | 新版 |
| --- | --- | ---: | ---: |
| `CREATE TABLE` | CREATE TABLE | 未收錄 | 6 |
| `foreign key constraint` | Constraints | 未收錄 | 2 |
| `transaction isolation` | Transaction Isolation | 3 | 2 |
| `jsonb` | JSON Types | 未收錄 | 1 |
| `window functions` | Window Functions | 1 | 1 |
| `VACUUM` | VACUUM | 1 | 1 |

舊版的 `window functions` 前十筆都是同一篇的不同版本，新版前十筆各自對應不同頁面。`CREATE TABLE` 新版第一筆是 `CREATE TABLE AS`，反映餘弦排序仍會把共用詞彙較多的文件排在前面。這張表記錄指定專頁名次，供 demo 比較。

## 搜尋品質評估

固定查詢、人工相關性判定、TF-IDF 基準結果與 BM25 比較的重現步驟，見 [評估 README](code/backend/evaluation/README.md)。

## 期末專題執行入口

| 目的 | 入口 |
| --- | --- |
| 查看正式實驗 | [M1／M2／M3 實驗結果](docs/final-project-results.md) 有分階段比較、逐題評分、記憶提議與原始 JSON。查看或整理這些結果只需讀取檔案。 |
| 驗證程式與展示 | 依下方 M2、M3 的離線測試命令驗證。網頁可依 [展示步驟](#網頁展示) 操作，無效引用使用 [離線展示](#離線展示無效引用)。 |
| 重現正式實驗 | 依下方 M1、M2、M3 的順序執行。開始前先確認題庫、API 設定和輸出位置，整輪沿用相同模型及固定索引。 |

下列重現命令使用 Windows PowerShell，在 repository 根目錄啟用 `IRandGAI`。新一輪請為 `$experimentOutputDir` 選一個尚未使用的目錄。續跑同一輪時沿用原目錄。

```powershell
conda activate IRandGAI
$experimentOutputDir = 'output/v1/reproduction-01'
$llmArgs = @()
```

M1、M2、M3 預設共用根目錄的 `input/`。v1 的程式放在 `code/backend/experiments/v1/`，網頁問答預設沿用 v1 節錄規則。保留 `output/v1/{model}/` 的既有結果，新實驗請使用獨立輸出目錄。舊版 M3 的 `run.json` 記錄搬移前的程式路徑與雜湊，僅供查驗，無法用改版後的程式直接續跑。

### 批次模型與 API 設定

M1、M2、M3 省略 `--model` 與 `--provider` 時，使用 Google Gemini API 的 `gemini-3.5-flash-lite`。確定本輪可呼叫 API 後，在 `.env` 設定相應的金鑰。程式優先讀取目前程序的同名環境變數。變數名稱見 [.env.example](.env.example)。

| 模型選項 | 官方 API | 金鑰 |
| --- | --- | --- |
| 省略，或指定 `--model gemini-3.5-flash-lite` | Google Gemini `generateContent` | `GEMINI_API_KEY` |
| `--provider openai --model gpt-6.1-terra` | [OpenAI Responses API](https://developers.openai.com/api/docs/guides/text) | `OPENAI_API_KEY` |

`gemini-`、`gemma-` 開頭的模型 ID 走 Gemini，`gpt-` 或 `o` 加數字開頭的模型 ID 可省略 `--provider openai`。選 OpenAI 時須指定帳戶可用的文字模型 ID。下方為 [GPT-6.1 Terra](https://developers.openai.com/api/docs/models/gpt-6.1-terra) 的執行例，將 `$llmArgs` 沿用於 M1、M2、M3 和該輪的所有評分、審閱與續跑指令。

```powershell
$llmArgs = @('--provider', 'openai', '--model', 'gpt-6.1-terra')
```

每個模型輸出在 `<output-dir>/<model>/m1`、`m2` 或 `m3`。新結果記錄 `provider` 與 `model`。比較不同模型時，每個模型各自跑完整的 M1～M3，使用相同題庫、索引、證據和評分標準。M3 從空記憶開始，並讀取**同供應商、同模型**的 M2 結果來核對證據。正式 Gemini 結果仍可在 [實驗結果](docs/final-project-results.md) 查閱。既有 M3 凍結批次保留當時的執行版本指紋，如需續跑，請使用符合該輪指紋的版本。

重現實驗使用既有 `input/` 和 `code/backend/data/index-pg18.json`。若使用合成題，將三種方法的 `--input-dir` 全部指向同一份獨立題庫，在另一個輸出根目錄執行。M3 題庫需要各四題 adaptation 與 held-out，以及對應的 `reference_answers.json`。只需驗證程式時，可使用下方的離線測試與模擬回覆。

## 期末專題 M1 · 直接問答

從 repository 根目錄擇一執行：

```powershell
python -B code/backend/experiments/v1/m1.py --question-id Q01 --output-dir $experimentOutputDir @llmArgs
python -B code/backend/experiments/v1/m1.py --batch --output-dir $experimentOutputDir @llmArgs
```

下列指令讀取 `input/adaptation.json` 和 `input/held_out.json`，省略 `--output-dir` 時結果寫入 `output/v1/gemini-3.5-flash-lite/m1/`。開發驗證時可用 `--input-dir` 和 `--output-dir` 指向獨立的題庫與結果目錄。API 呼叫失敗會停止批次，並在結果目錄的 `failures.jsonl` 記錄失敗。重新執行批次會跳過已有結果的題目。

題庫、模型輸入及結果欄位見 [期末專題 M1 規範](docs/guidelines.md#期末專題-m1direct-llm)。

## 期末專題 M2 · 靜態 RAG

M2 批次程式直接載入 `code/backend/data/index-pg18.json`，每題最多檢索 5 篇，每篇擷取最多 150 詞。離線驗證在 `IRandGAI` 環境下從 `code/backend` 執行。測試使用實際索引及模擬回覆，無需啟動網站或設定金鑰。

```powershell
python -B -m unittest discover -s tests -p test_m2.py -v
```

| 離線情境 | 預期 | 實際 |
| --- | --- | --- |
| 本題提供 `doc_id=8`，回覆引用 `[D08]` | `valid`，`doc_ids` 為 `[8]` | 符合 |
| 回覆引用不存在的 `[D999999]` | `invalid`，保留原本標記 | 符合 |
| 回覆引用索引中有、本題未提供的 `[D53]` | `invalid`，有效清單不含 `53` | 符合 |
| 原查詢零命中 | 文件空陣列、技能為 `null`，同一次模擬回答明確拒答 | 符合 |

正式執行時，從 repository 根目錄擇一執行以下命令，沿用與 M1 相同的模型與金鑰設定。`--input-dir` 和 `--output-dir` 可指定獨立題庫和結果目錄。

```powershell
python -B code/backend/experiments/v1/m2.py --question-id Q01 --output-dir $experimentOutputDir @llmArgs
python -B code/backend/experiments/v1/m2.py --batch --output-dir $experimentOutputDir @llmArgs
```

每題寫入 `<output-dir>/<model>/m2/<model>_m2_Qxx.json`。批次依序處理 adaptation、held-out 並跳過既有結果。生成失敗會記錄到 `failures.jsonl` 並停止，重新執行即可續跑。引用無效則留存該次回答供評分，詳細欄位見 [M2 結果規範](docs/guidelines.md#期末專題-m2static-rag)。

- **Reviewer** 檢查期末規格和期中索引，確認原有搜尋核心已保留持久文件 ID 及全文。
- **Design** 沿用 M1 的逐題輸出及 Gemini 設定，固定 M2 的檢索上限、證據節錄及引用契約，供 M3 共用。
- **Builder** 接上批次入口、結構化上下文、兩種技能及引用驗證，並將模型實際收到的證據寫入結果。
- **Auditor** 以合成問題和模擬 HTTP 回覆走批次入口，核對兩種技能、零命中、引用驗證、失敗續跑及 M1 請求格式。

### 網頁展示

以原本的 Vite 和 `indexed_app:create_indexed_app` 啟動方式開啟網站。頁面預設為「關鍵字搜尋」，可選「文件問答」提交 PostgreSQL 的自然語言問題，再切回關鍵字搜尋。文件問答使用後端的 `GEMINI_API_KEY`，索引與檢索規則沿用 M2，網頁請求不會寫入批次結果。

先依[平日開發啟動步驟](#之後每天開發怎麼啟動)開啟兩個服務。在 Vite 網址加上 `/api/health`，確認回應為 `{"status":"ok"}`，再回到首頁操作。若開發頁空白，確認前後端終端機各只有一份服務，再重新啟動 Vite 並依當次終端機顯示的網址開啟頁面。

| 展示情境 | 操作與畫面 |
| --- | --- |
| 關鍵字搜尋 | 搜尋 `SQL`，顯示最多 10 筆文件結果。 |
| 一般問答 | 輸入 `What space does VACUUM reclaim from dead tuples?`，確認答案和 VACUUM 來源。 |
| 比較問答 | 輸入 `Compare DELETE and TRUNCATE in PostgreSQL. Which supports WHERE, and which avoids scanning the table?`，檢查比較回答，並點開答案下方引用的 PostgreSQL 18 文件。模型可能依實際取得的段落指出證據不足。 |
| 零命中 | 在文件問答輸入 `zzqvnmxxunknownterm`，顯示「找不到與這個問題相關的文件」。 |
| 無效引用 | 依下方離線展示送出合成題，確認畫面警示 `[D999999]` 並只提供有效的 `[D08]` 來源。 |

前端以 `POST /api/qa` 傳送 `{"question":"What is VACUUM?"}`。成功回應的 `status` 為 `answered`、`no_match` 或 `insufficient_evidence`，另帶 `answer`、`skill_id`、`citations` 與 `sources`。引用檢查只驗證 ID 是否屬於本題證據，評分時仍需人工檢查主張是否受節錄支持。

從 `code/backend` 可執行 Flask 問答的離線測試。測試會載入正式索引並模擬 Gemini 回覆，無需設定金鑰。

```powershell
python -B -m unittest discover -s tests -p test_qa_api.py -v
```

### 離線展示無效引用

在後端終端機按 `Ctrl+C` 停止原 Flask，讓 Vite 繼續執行。從 `code/backend` 的 `IRandGAI` 環境啟動下列展示。它使用相同的索引、引用驗證和 API，Gemini 回覆由本機程式提供，無須金鑰。

```powershell
python -B demo_invalid_citation.py
```

在「文件問答」輸入 `What space does VACUUM reclaim from dead tuples?`。應看到「回答含無效引用 [D999999]」，來源清單只顯示可點擊的 `[D08] VACUUM`。展示完成後按 `Ctrl+C`，依平日開發步驟啟動正常 Flask。

## 期末專題 M3 · 自適應記憶

在 repository 根目錄用 `IRandGAI` 執行。先準備同一輪的 M2 基準結果。下列指令沿用 [期末專題執行入口](#期末專題執行入口) 所設的輸出根目錄。兩個目錄參數都填到模型目錄的上一層。評分須依本輪的實際回答與證據填寫。

```powershell
$m3RunArgs = @('--output-dir', $experimentOutputDir, '--m2-output-dir', $experimentOutputDir) + $llmArgs
python -B code/backend/experiments/v1/m3.py --batch @m3RunArgs
python -B code/backend/experiments/v1/m3.py --grade Q01 --score 1 --grounded yes --feedback '每項主要主張都有對應的節錄支持。' @m3RunArgs
python -B code/backend/experiments/v1/m3.py --batch @m3RunArgs
# 只有程式顯示有效的 ADD 提議時才執行。接受用 approve，退回用 skip。
python -B code/backend/experiments/v1/m3.py --review-add Q01 --decision approve @m3RunArgs
```

| 目前進度 | 下一步與執行範圍 |
| --- | --- |
| 下一道 adaptation 尚未作答 | `--batch` 產生該題回答並停等評分。 |
| Adaptation 已作答、待評分 | 對照參考答案與實際節錄，使用 `--grade`。`--grounded` 可填 `yes`、`no` 或 `na`，預期拒答題填 `na`。 |
| Adaptation 已評分、未產生策略提議 | `--batch` 呼叫本輪所選模型產生提議。有效的 `ADD` 會停等審閱。若結果為 `SKIP`，程式會直接提交，並可能接著作答下一題。 |
| 已有待審閱的 `ADD` | 使用 `--review-add` 登錄 `approve` 或 `skip`。 |
| Q04 的記憶決定已提交 | 程式自動寫入 `freeze.json`。下次 `--batch` 依序作答所有尚未完成的 held-out 題目。四題都作答後，再用 `--grade` 逐題評分。 |

`--grade` 與 `--review-add` 只執行本機操作。若本次只授權某一題或要求先確認提議，先核對 `--batch` 的續跑行為是否會超出範圍。

上述指令讀取共用的 `input/` 和 `$experimentOutputDir/{model}/m2/`，寫入 `$experimentOutputDir/{model}/m3/`。若既有 M2 基準在另一個輸出根目錄，使用 `--m2-output-dir` 指向該根目錄。作答前會逐題核對 M2 的原題、索引、技能及實際送出的證據。重啟同一輪時需沿用原本的題庫、索引、程式版本和輸出目錄，程式會從待評分、待審閱或尚未完成的呼叫接續。

每題 JSON 保留回答、引用、評分與使用的記憶 ID。`memory.json` 保存策略，`memory-updates.jsonl` 保存最終 ADD／SKIP。`run.json` 記錄本輪版本，`freeze.json` 記錄 held-out 使用的凍結版本。`calls.jsonl` 可用 `attempt_id` 對照開始與結果，並分開統計回答和記憶更新用量。只有開始紀錄的呼叫結果未知，失敗且無用量的呼叫照實記錄。

離線驗證從 `code/backend` 執行下列指令，測試使用合成題、小型索引與模擬 Gemini 回覆。

```powershell
python -B -m unittest discover -s tests -p test_m3.py -v
```

## 期末專題接手

期末需求見 [FinalProject.pdf](期末題目/FinalProject.pdf)。專案已有關鍵字搜尋、M1 直接問答批次、M2 靜態 RAG 的批次與網頁模式，以及 M3 自適應記憶批次。M3 沿用 M2 的檢索、上下文和技能路由，相關要求見 PDF §4.2 與 §6。

| 修改範圍 | 先看 |
| --- | --- |
| 啟動、API 與索引 | [indexed_app.py](code/backend/indexed_app.py)、[app.py](code/backend/app.py)、[search.py](code/backend/search.py) |
| 問答、引用與模型呼叫 | [qa.py](code/backend/qa.py)、[gemini.py](code/backend/gemini.py)、[context.md](code/backend/context.md)、[skill_router.py](code/backend/skill_router.py) 和 [skills](code/backend/skills/) |
| 模式切換和來源顯示 | [App.tsx](code/frontend/src/App.tsx)、[QaResult.tsx](code/frontend/src/QaResult.tsx) |
| 批次實驗 | [M1](code/backend/experiments/v1/m1.py)、[M2](code/backend/experiments/v1/m2.py)、[M3](code/backend/experiments/v1/m3.py)、[題庫與參考答案](input/) 和 [既有實驗輸出](output/v1/) |

組員與 AI 工具共用 [接手與操作規範](docs/guidelines.md#期末專題接手與操作規範)。已有的正式實驗可先查 [M1／M2／M3 實驗結果](docs/final-project-results.md)。網頁驗收使用合成題，批次重現使用獨立的 `--output-dir`。

## 前端檢查

在 `code/frontend` 目錄執行：

```powershell
npm.cmd run build
npm.cmd run lint
```

- `build`：執行 TypeScript 編譯檢查並建置前端，產出放在 `dist`。
- `lint`：執行 ESLint，檢查完成後若沒有違規訊息並回到命令提示字元，即表示通過。

## 小組同步與環境檔維護

- 前端修改套件時，將 `package.json` 與 `package-lock.json` 一起提交 Git。其他組員拉取更新後，在 `code/frontend` 重新執行 `npm.cmd ci`。
- 後端套件安裝前，先確認已啟用 `IRandGAI`。新增需求時，同步更新並提交 `environment.yml`。
- `node_modules`、`dist`、Python 環境目錄及 `__pycache__` 不應提交 Git。

其他組員拉取後端環境檔更新後，在 `code/backend` 執行：

```powershell
conda env update --name IRandGAI -f environment.yml
conda activate IRandGAI
```

若要從本機環境重新匯出需求，在 `code/backend` 執行以下命令。這會更新現有的 `environment.yml`，提交前請確認差異：

```powershell
conda env export --name IRandGAI --from-history |
    Where-Object { $_ -notmatch '^prefix:' } |
    Set-Content -Encoding utf8 environment.yml
```

請確認匯出內容的 `name` 是 `IRandGAI`，且 `dependencies` 包含 Python 3.12 與 Flask。`--from-history` 只匯出透過 Conda 明確安裝的套件需求，不會鎖定全部間接相依版本；未來若改用 pip 安裝套件，需要另外記錄這些需求。

## 常見問題

| 狀況 | 處理方式 |
| --- | --- |
| 找不到 `conda` | 改用 Anaconda／Miniconda 提供的 PowerShell Prompt，再確認 `conda --version`。 |
| 顯示 `No module named flask` | 確認已執行 `conda activate IRandGAI`，再用 `conda install flask` 安裝。 |
| 前端出現 `ERESOLVE` | 先確認使用 repository 內的 `package.json` 與 lockfile，並以 `npm.cmd ci` 安裝；不要略過版本相容性檢查。 |
| Flask 顯示找不到 `app` | 確認目前位於 `code/backend`，且該目錄內有 `app.py`。 |
| 前端啟動網址不是 5173 | 使用 Vite 終端機實際顯示的網址。 |
