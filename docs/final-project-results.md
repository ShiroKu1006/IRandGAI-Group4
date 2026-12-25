# 期末專題 M1／M2／M3 實驗結果

本頁彙整 Gemini（`gemini-3.5-flash-lite`）、OpenAI（`gpt-6.1-terra`）與 Gemma 4 31B（`gemma-4-31b-it`）各自執行 M1、M2、M3 的結果，共 72 份已評分回答與 12 次 M3 記憶提議。三輪沿用相同的八道題目與評分規則。M1 直接問答，M2 使用靜態 RAG，M3 共用同模型 M2 的 PostgreSQL 18 索引、排序、證據節錄、上下文和技能路由，並在 adaptation 嘗試取得可重用的策略。 [期末規格 §6–7](../期末題目/FinalProject.pdf) · [題庫與參考答案](../input/) · [Gemini 原始結果](../output/v1/gemini-3.5-flash-lite/) · [OpenAI 原始結果](../output/v1/gpt-6.1-terra/) · [Gemma 原始結果](../output/v1/gemma-4-31b-it/)

## 分階段比較

正確率以各階段四題為分母，符合預期的拒答算答對。Grounding 以各階段三道可回答題為分母，須答對、引用有效，且關鍵主張受實際送出的節錄支持。M1 不適用 grounding。用量採 API 回報的 total tokens，括號內依序為輸入與輸出。M3 的 `ADD` 與 `SKIP` 提議均計入。

Gemma 的輸入與輸出共 30,031 tokens，API 回報的總量為 43,641。表中合計採用 `total_tokens`，紀錄未細分相差的 13,610 tokens。

### Adaptation（Q01–Q04）

| 模型 | 方法 | 正確率 | Grounding | 作答 tokens（輸入／輸出） | 記憶提議 tokens（輸入／輸出） | 合計 tokens |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Gemini | M1 | 4/4（100%） | 不適用 | 433（210／223） | 0 | 433 |
| Gemini | M2 | 2/4（50%） | 1/3（33.3%） | 6,982（6,824／158） | 0 | 6,982 |
| Gemini | M3 | 2/4（50%） | 1/3（33.3%） | 7,015（6,824／191） | 1,323（1,236／87） | 8,338 |
| `gpt-6.1-terra` | M1 | 4/4（100%） | 不適用 | 1,066（294／772） | 0 | 1,066 |
| `gpt-6.1-terra` | M2 | 2/4（50%） | 1/3（33.3%） | 7,093（6,857／236） | 0 | 7,093 |
| `gpt-6.1-terra` | M3 | 2/4（50%） | 1/3（33.3%） | 7,119（6,857／262） | 2,647（1,705／942） | 9,766 |
| Gemma | M1 | 4/4（100%） | 不適用 | 1,567（210／242） | 0 | 1,567 |
| Gemma | M2 | 2/4（50%） | 1/3（33.3%） | 9,273（6,824／215） | 0 | 9,273 |
| Gemma | M3 | 2/4（50%） | 1/3（33.3%） | 9,456（6,824／217） | 3,930（1,133／253） | 13,386 |

### Held-out（Q05–Q08）

| 模型 | 方法 | 正確率 | Grounding | 作答 tokens（輸入／輸出） | 記憶提議 tokens（輸入／輸出） | 合計 tokens |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Gemini | M1 | 3/4（75%） | 不適用 | 502（212／290） | 0 | 502 |
| Gemini | M2 | 2/4（50%） | 1/3（33.3%） | 6,759（6,594／165） | 0 | 6,759 |
| Gemini | M3 | 2/4（50%） | 1/3（33.3%） | 6,771（6,594／177） | 0 | 6,771 |
| `gpt-6.1-terra` | M1 | 4/4（100%） | 不適用 | 1,397（294／1,103） | 0 | 1,397 |
| `gpt-6.1-terra` | M2 | 3/4（75%） | 2/3（66.7%） | 6,976（6,678／298） | 0 | 6,976 |
| `gpt-6.1-terra` | M3 | 3/4（75%） | 2/3（66.7%） | 7,022（6,678／344） | 0 | 7,022 |
| Gemma | M1 | 4/4（100%） | 不適用 | 1,541（212／290） | 0 | 1,541 |
| Gemma | M2 | 3/4（75%） | 2/3（66.7%） | 8,908（6,594／214） | 0 | 8,908 |
| Gemma | M3 | 3/4（75%） | 2/3（66.7%） | 8,966（6,594／209） | 0 | 8,966 |

兩階段合計，Gemini 的 M1、M2、M3 分別用 **935**、**13,741**、**15,109** tokens。OpenAI 分別用 **2,463**、**14,069**、**16,788** tokens。Gemma 分別用 **3,108**、**18,181**、**22,352** tokens，合計 **43,641**。每個模型各有 24 次成功作答與 4 次成功的記憶提議呼叫。Gemini M2 Q07 曾遇到 HTTP 503，OpenAI M3 Q03 曾遇到連線錯誤，兩題之後都成功續跑。表中只加總有用量紀錄的呼叫。 [Gemini M2 失敗紀錄](../output/v1/gemini-3.5-flash-lite/m2/failures.jsonl) · [Gemini M3 呼叫紀錄](../output/v1/gemini-3.5-flash-lite/m3/calls.jsonl) · [OpenAI M3 呼叫紀錄](../output/v1/gpt-6.1-terra/m3/calls.jsonl)

Gemma 本輪記錄 60 次 HTTP 503，其中 M2 有 38 次、M3 有 22 次，續跑後全部完成。失敗次數以本輪輸出目錄保留的紀錄為準。[M2 失敗紀錄](../output/v1/gemma-4-31b-it/m2/failures.jsonl) · [M3 呼叫紀錄](../output/v1/gemma-4-31b-it/m3/calls.jsonl)

## 逐題評分與技能

下表為已登錄的評分。每輪的 M2 與 M3 逐題 grounding 和技能 ID 相同，因此共用欄位。`null` 表示預期拒答題，評分時排除在 grounding 分母之外。

### Gemini

| 階段 | 題號與主題 | M1 | M2 | M3 | M2／M3 `grounded` | M2／M3 `skill_id` |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Adaptation | Q01 VACUUM 如何處理失效資料列 | 1 | 1 | 1 | `true` | `evidence-based-answering` |
| Adaptation | Q02 CREATE VIEW 的定義與執行時機 | 1 | 0 | 0 | `false` | `evidence-based-answering` |
| Adaptation | Q03 一般檢視表與物化檢視表比較 | 1 | 0 | 0 | `false` | `evidence-based-comparison` |
| Adaptation | Q04 組內測試表 VACUUM 前的失效資料列筆數 | 1 | 1 | 1 | `null` | `evidence-based-answering` |
| Held-out | Q05 ANALYZE 統計與查詢規劃器 | 0 | 0 | 0 | `false` | `evidence-based-answering` |
| Held-out | Q06 CREATE TABLE AS 的欄名與型別 | 1 | 0 | 0 | `false` | `evidence-based-answering` |
| Held-out | Q07 DELETE 與 TRUNCATE 比較 | 1 | 1 | 1 | `true` | `evidence-based-comparison` |
| Held-out | Q08 組內測試的 ANALYZE 實際耗時 | 1 | 1 | 1 | `null` | `evidence-based-answering` |

每題的原始回答、實際節錄及引用判定保存在 [M1](../output/v1/gemini-3.5-flash-lite/m1/)、[M2](../output/v1/gemini-3.5-flash-lite/m2/) 與 [M3](../output/v1/gemini-3.5-flash-lite/m3/) 的逐題 JSON。M3 同時保存人工評分回饋。

### OpenAI（`gpt-6.1-terra`）

| 階段 | 題號與主題 | M1 | M2 | M3 | M2／M3 `grounded` | M2／M3 `skill_id` |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Adaptation | Q01 VACUUM 如何處理失效資料列 | 1 | 1 | 1 | `true` | `evidence-based-answering` |
| Adaptation | Q02 CREATE VIEW 的定義與執行時機 | 1 | 0 | 0 | `false` | `evidence-based-answering` |
| Adaptation | Q03 一般檢視表與物化檢視表比較 | 1 | 0 | 0 | `false` | `evidence-based-comparison` |
| Adaptation | Q04 組內測試表 VACUUM 前的失效資料列筆數 | 1 | 1 | 1 | `null` | `evidence-based-answering` |
| Held-out | Q05 ANALYZE 統計與查詢規劃器 | 1 | 1 | 1 | `true` | `evidence-based-answering` |
| Held-out | Q06 CREATE TABLE AS 的欄名與型別 | 1 | 0 | 0 | `false` | `evidence-based-answering` |
| Held-out | Q07 DELETE 與 TRUNCATE 比較 | 1 | 1 | 1 | `true` | `evidence-based-comparison` |
| Held-out | Q08 組內測試的 ANALYZE 實際耗時 | 1 | 1 | 1 | `null` | `evidence-based-answering` |

逐題 JSON 保存原始回答、評分及 API 用量。M2 與 M3 也保存實際節錄、引用判定與逐題回饋。 [M1](../output/v1/gpt-6.1-terra/m1/) · [M2](../output/v1/gpt-6.1-terra/m2/) · [M3](../output/v1/gpt-6.1-terra/m3/)

### Gemma 4 31B（`gemma-4-31b-it`）

| 階段 | 題號與主題 | M1 | M2 | M3 | M2／M3 `grounded` | M2／M3 `skill_id` |
| --- | --- | ---: | ---: | ---: | --- | --- |
| Adaptation | Q01 VACUUM 如何處理失效資料列 | 1 | 1 | 1 | `true` | `evidence-based-answering` |
| Adaptation | Q02 CREATE VIEW 的定義與執行時機 | 1 | 0 | 0 | `false` | `evidence-based-answering` |
| Adaptation | Q03 一般檢視表與物化檢視表比較 | 1 | 0 | 0 | `false` | `evidence-based-comparison` |
| Adaptation | Q04 組內測試表 VACUUM 前的失效資料列筆數 | 1 | 1 | 1 | `null` | `evidence-based-answering` |
| Held-out | Q05 ANALYZE 統計與查詢規劃器 | 1 | 1 | 1 | `true` | `evidence-based-answering` |
| Held-out | Q06 CREATE TABLE AS 的欄名與型別 | 1 | 0 | 0 | `false` | `evidence-based-answering` |
| Held-out | Q07 DELETE 與 TRUNCATE 比較 | 1 | 1 | 1 | `true` | `evidence-based-comparison` |
| Held-out | Q08 組內測試的 ANALYZE 實際耗時 | 1 | 1 | 1 | `null` | `evidence-based-answering` |

[M1 逐題回答](../output/v1/gemma-4-31b-it/m1/) · [M2 引用與節錄](../output/v1/gemma-4-31b-it/m2/) · [M3 評分與記憶](../output/v1/gemma-4-31b-it/m3/)

## M3 記憶提議與凍結

### Gemini

| Adaptation 題號 | 決定 | 原因 | 提議 tokens（輸入／輸出） |
| --- | --- | --- | ---: |
| Q01 | `SKIP` | `model_skip`，模型主動跳過 | 363（358／5） |
| Q02 | `SKIP` | `malformed`，提議未通過格式或欄位驗證，紀錄沒有細分原因 | 353（286／67） |
| Q03 | `SKIP` | `model_skip`，模型主動跳過 | 309（304／5） |
| Q04 | `SKIP` | `malformed`，模型以 Markdown 程式碼區塊包住 JSON，未通過格式驗證 | 298（288／10） |

四次提議都計入成本。Q04 的決定提交後，程式自動凍結當時的 **0 條策略**。Q05–Q08 都使用同一份凍結狀態，且沒有記憶提議呼叫。 [更新紀錄](../output/v1/gemini-3.5-flash-lite/m3/memory-updates.jsonl) · [Q04 提議紀錄](../output/v1/gemini-3.5-flash-lite/m3/Q04-memory-proposal.json) · [凍結紀錄](../output/v1/gemini-3.5-flash-lite/m3/freeze.json)

### OpenAI（`gpt-6.1-terra`）

| Adaptation 題號 | 決定 | 原因 | 提議 tokens（輸入／輸出） |
| --- | --- | --- | ---: |
| Q01 | `ADD` | 人工核准 `L-Q01`，依序說明維護機制的處理條件與資源去向 | 565（373／192） |
| Q02 | `ADD` | 人工核准 `L-Q02`，逐一回答物件的性質與操作的執行時機 | 655（380／275） |
| Q03 | `ADD` | 人工核准 `L-Q03`，按建立、讀取、儲存和更新比較物件 | 708（462／246） |
| Q04 | `SKIP` | `capacity`，模型提出 `ADD` 時已達三筆上限 | 719（490／229） |

Q04 的決定提交後，程式自動凍結三筆策略。Q05–Q08 都使用同一份凍結狀態，原題均未命中策略關鍵詞，四題的 `selected_memory_id` 均為 `null`。 [更新紀錄](../output/v1/gpt-6.1-terra/m3/memory-updates.jsonl) · [Q04 原始提議](../output/v1/gpt-6.1-terra/m3/Q04-memory-proposal.json) · [記憶檔](../output/v1/gpt-6.1-terra/m3/memory.json) · [凍結紀錄](../output/v1/gpt-6.1-terra/m3/freeze.json)

### Gemma 4 31B（`gemma-4-31b-it`）

| Adaptation 題號 | 決定 | 原因 | 提議 tokens（輸入／輸出） |
| --- | --- | --- | ---: |
| Q01 | `SKIP` | `malformed`，提議未通過格式驗證 | 982（327／67） |
| Q02 | `SKIP` | `malformed`，提議未通過格式驗證 | 1,412（258／58） |
| Q03 | `SKIP` | `malformed`，提議未通過格式驗證 | 781（273／63） |
| Q04 | `SKIP` | `malformed`，提議未通過格式驗證 | 755（275／65） |

四次提議合計 3,930 tokens。Q04 後凍結 0 條策略，Q05–Q08 均未載入策略。[更新紀錄](../output/v1/gemma-4-31b-it/m3/memory-updates.jsonl) · [凍結紀錄](../output/v1/gemma-4-31b-it/m3/freeze.json)

## 結果解讀

- **M1 與 M2。** 在這八題中，Gemini 的 M1、M2 分別答對 7 題與 4 題，OpenAI 和 Gemma 各自答對 8 題與 5 題。Q06 的 `CREATE TABLE AS` 正頁 `[D92]` 在三輪都排第一。實際節錄涵蓋建表範例與相容性，未涵蓋欄名和型別取自 `SELECT` 輸出欄位的規則，三輪的 M2 與 M3 都拒答。 [Gemini M2 Q06](../output/v1/gemini-3.5-flash-lite/m2/gemini-3.5-flash-lite_m2_Q06.json) · [OpenAI M2 Q06](../output/v1/gpt-6.1-terra/m2/gpt-6.1-terra_m2_Q06.json)
- **三個模型使用相同節錄時的差異。** 逐題核對三輪 M2 與 M3 的索引、文件排序、實際節錄與技能後，三個模型的 RAG 分數差距集中在 Q05。`[D219]` 支持 `ANALYZE` 收集資料表統計並供查詢規劃器使用，OpenAI 和 [Gemma](../output/v1/gemma-4-31b-it/m3/gemma-4-31b-it_m3_Q05.json) 在 M2、M3 都引用節錄答對，Gemini 在兩種方法都拒答。Q05 反映模型如何採用已提供的證據，Q06 反映節錄缺少關鍵資訊。 [Gemini M3 Q05](../output/v1/gemini-3.5-flash-lite/m3/gemini-3.5-flash-lite_m3_Q05.json) · [OpenAI M3 Q05](../output/v1/gpt-6.1-terra/m3/gpt-6.1-terra_m3_Q05.json)
- **M2 與 M3 的記憶選用限制。** 每個模型的 M3 都與該模型的 M2 逐題同分，grounding 也一致。Gemini 和 Gemma 各凍結 0 筆策略，OpenAI 凍結 3 筆策略。三輪 M3 的 held-out 選用率均為 **0/4**，作答請求均未附帶策略。因此本次結果可用來衡量提議成本與關鍵詞選用的覆蓋率，策略實際載入後的效果仍無法估計。 [Gemini M3 原始結果](../output/v1/gemini-3.5-flash-lite/m3/) · [OpenAI M3 原始結果](../output/v1/gpt-6.1-terra/m3/)
- **M3 的額外用量。** 兩階段合計，Gemini 的 M3 比 M2 多用 **1,368 tokens**，其中 **1,323** 來自記憶提議、**45** 來自作答輸出差異。OpenAI 多用 **2,719 tokens**，其中 **2,647** 來自記憶提議、**72** 來自作答輸出差異。Gemma 多用 **4,171 tokens**，其中 3,930 來自記憶提議，作答總量增加 241。三輪 held-out 都沒有記憶提議呼叫。 [Gemini M3 呼叫紀錄](../output/v1/gemini-3.5-flash-lite/m3/calls.jsonl) · [OpenAI M3 呼叫紀錄](../output/v1/gpt-6.1-terra/m3/calls.jsonl)

## 安全驗收交付證據

以下三項以合成問題和固定的模擬模型回覆，透過 Flask 測試客戶端送入正常的 `POST /api/qa`。測試使用 PostgreSQL 18 索引，不需要真實金鑰，本次驗收也禁止了外部 HTTP 請求。三項均通過。 [期末規格 §5、§7](../期末題目/FinalProject.pdf)

| 案例與測試輸入 | 預期結果 | 實測結果 |
| --- | --- | --- |
| **有效引用**。詢問 VACUUM 如何回收失效資料列占用的空間，模擬回覆引用本題已檢索到的 `[D08]`。 | 接受引用，來源網址取自索引。 | HTTP `200`、`status=answered`、`citations.status=valid`、`doc_ids=[8]`、`invalid_ids=[]`。`sources` 提供 `[D08]` 的 PostgreSQL 18 VACUUM 文件網址。**通過**。 [測試](../code/backend/tests/test_qa_api.py#L29) |
| **不存在的引用**。詢問兩種檢視表的差異，模擬回覆同時含有效的 `[D103]`、不存在的 `[D999999]` 及模型自行給出的網址。 | 標記無效 ID，來源清單只採用本題有效引用及索引網址。 | HTTP `200`、`citations.status=invalid`、`doc_ids=[103]`、`invalid_ids=["[D999999]"]`。原回答保留供檢查，`sources` 只列 `[D103]` 的 PostgreSQL 18 CREATE VIEW 文件網址。**通過**。 [測試](../code/backend/tests/test_qa_api.py#L45) |
| **零命中**。送出合成查詢 `zzqvnmxxunknownterm`，模擬回覆說明沒有足夠證據。 | 顯示零命中狀態，答案與來源清單為空。 | HTTP `200`、`status=no_match`、`answer=null`、`skill_id=null`、`sources=[]`。模型請求的文件證據也是空陣列。**通過**。 [測試](../code/backend/tests/test_qa_api.py#L63) |

在 `IRandGAI` 環境自 `code/backend` 重現這三項驗收：

```powershell
python -B -m unittest -v `
  tests.test_qa_api.QaApiTests.test_valid_citation_links_to_the_index_and_preserves_original_question `
  tests.test_qa_api.QaApiTests.test_comparison_returns_only_valid_sources_and_marks_invalid_ids `
  tests.test_qa_api.QaApiTests.test_zero_hits_use_one_answer_call_and_return_no_match
```

簡報可用 [網頁展示](../readme.md#網頁展示) 重現零命中，並用 [無效引用離線展示](../readme.md#離線展示無效引用) 重現畫面警告。上表記錄的是本機 API 實測。

**驗收範圍。** 引用檢查確認 ID 是否屬於本題的檢索集合，關鍵主張是否受節錄支持仍由人工判定。不可信的 API 中介可能讀取題目、節錄或憑證，也可能更動請求或回答。即使引用 ID 全數有效，仍無法據此證明回覆來自聲稱的模型供應商。正式執行使用已設定的官方端點，金鑰由本機設定載入。 [回答規則](../code/backend/context.md) · [API 設定](../readme.md#批次模型與-api-設定)
