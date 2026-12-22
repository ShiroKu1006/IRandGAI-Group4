# 期末專題 M1／M2／M3 實驗結果

本頁彙整正式實驗的 24 份已評分回答與 M3 的 4 次記憶提議。三種方法均使用 `gemini-3.5-flash-lite` 和相同的八道題目。M1 直接問答，M2 使用靜態 RAG，M3 共用 M2 的 PostgreSQL 18 索引、排序、證據節錄、上下文和技能路由，並在 adaptation 嘗試取得可重用的策略。 [期末規格 §6–7](../期末題目/FinalProject.pdf) · [題庫與參考答案](../input/) · [原始結果](../output/gemini-3.5-flash-lite/)

## 分階段比較

正確率以各階段四題為分母，符合預期的拒答算答對。Grounding 以各階段三道可回答題為分母，須答對、引用有效，且關鍵主張受實際送出的節錄支持。M1 不適用 grounding。用量採 API 回報的 total tokens，括號內依序為輸入與輸出。

| 階段 | 方法 | 正確率 | Grounding | 作答 tokens（輸入／輸出） | 記憶提議 tokens（輸入／輸出） | 合計 tokens |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Adaptation | M1 | 4/4（100%） | 不適用 | 433（210／223） | 0 | 433 |
| Adaptation | M2 | 2/4（50%） | 1/3（33.3%） | 6,982（6,824／158） | 0 | 6,982 |
| Adaptation | M3 | 2/4（50%） | 1/3（33.3%） | 7,015（6,824／191） | 1,323（1,236／87） | 8,338 |
| Held-out | M1 | 3/4（75%） | 不適用 | 502（212／290） | 0 | 502 |
| Held-out | M2 | 2/4（50%） | 1/3（33.3%） | 6,759（6,594／165） | 0 | 6,759 |
| Held-out | M3 | 2/4（50%） | 1/3（33.3%） | 6,771（6,594／177） | 0 | 6,771 |

兩階段合計為 M1 **935**、M2 **13,741**、M3 **15,109** tokens。正式紀錄有 24 次成功作答與 4 次成功的記憶提議呼叫。M2 Q07 另有一次 HTTP 503，之後續跑成功。失敗紀錄未提供用量，表中只計已知的 API 用量。 [M2 失敗紀錄](../output/gemini-3.5-flash-lite/m2/failures.jsonl) · [M3 呼叫紀錄](../output/gemini-3.5-flash-lite/m3/calls.jsonl)

## 逐題評分與技能

下表為已登錄的評分。M2 與 M3 的逐題 grounding 和技能 ID 相同，因此共用欄位。`null` 表示預期拒答題，評分時排除在 grounding 分母之外。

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

每題的原始回答、實際節錄及引用判定保存在 [M1](../output/gemini-3.5-flash-lite/m1/)、[M2](../output/gemini-3.5-flash-lite/m2/) 與 [M3](../output/gemini-3.5-flash-lite/m3/) 的逐題 JSON。M3 同時保存人工評分回饋。

## M3 記憶提議與凍結

| Adaptation 題號 | 決定 | 原因 | 提議 tokens（輸入／輸出） |
| --- | --- | --- | ---: |
| Q01 | `SKIP` | `model_skip`，模型主動跳過 | 363（358／5） |
| Q02 | `SKIP` | `malformed`，提議未通過格式或欄位驗證，紀錄沒有細分原因 | 353（286／67） |
| Q03 | `SKIP` | `model_skip`，模型主動跳過 | 309（304／5） |
| Q04 | `SKIP` | `malformed`，模型以 Markdown 程式碼區塊包住 JSON，未通過格式驗證 | 298（288／10） |

四次提議都計入成本。Q04 的決定提交後，程式自動凍結當時的 **0 條策略**。Q05–Q08 都使用同一份凍結狀態，且沒有記憶提議呼叫。 [更新紀錄](../output/gemini-3.5-flash-lite/m3/memory-updates.jsonl) · [Q04 提議紀錄](../output/gemini-3.5-flash-lite/m3/Q04-memory-proposal.json) · [凍結紀錄](../output/gemini-3.5-flash-lite/m3/freeze.json)

## 結果解讀

- **M1 與 M2。** 在這八題中，M1 答對 7 題，M2 答對 4 題。Q06 的 `CREATE TABLE AS` 正頁 `[D92]` 排在第一，但節錄只涵蓋建表範例與相容性，漏掉欄名和型別取自 `SELECT` 輸出欄位的規則，M2 因而拒答。Q05 則有 `[D219]` 明載 `ANALYZE` 與查詢規劃器的關係，M2 和 M3 仍拒答。兩題分別顯示節錄缺少關鍵資訊，以及模型未採用已提供的證據。 [M2 Q05](../output/gemini-3.5-flash-lite/m2/gemini-3.5-flash-lite_m2_Q05.json) · [M2 Q06](../output/gemini-3.5-flash-lite/m2/gemini-3.5-flash-lite_m2_Q06.json)
- **M2 與 M3。** 已逐題核對相同的索引、文件排序、實際節錄與技能，兩者逐題分數、grounding 與引用判定也一致。M3 沒有任何一題載入策略，因此這輪可衡量提議成本，無法衡量策略被使用時的效果。M3 多用的 1,368 tokens 中，1,323 來自記憶提議，45 來自作答輸出差異。八題結果僅反映本輪。 [M3 原始結果](../output/gemini-3.5-flash-lite/m3/)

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
