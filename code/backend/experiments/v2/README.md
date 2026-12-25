# v2 實驗

這版將 PostgreSQL 指令手冊的節錄起點移到和問題相關的章節，並調整 M3 的策略提議、格式診斷和關鍵詞比對。使用根目錄的 [共用題庫](../../../../input/)；各模型的答案和記憶分開保存在 [output/v2](../../../../output/v2/)。[Gemini 回歸結果](../../../../output/v2/README.md)

## 離線重現

在專案根目錄啟用 `IRandGAI`，以下命令只使用固定索引與模擬回覆。

```powershell
cd code/backend
python -B -m experiments.v2.evaluate
python -B -m unittest discover -s tests
```

開發例題放在 `input/dev_v2/excerpts.json`。A 使用 v1 的連續視窗，B 選 Description，C 依問法選章節。每一列列出每個必要片語出現的文件 ID。例題沒有正向標記時顯示 `-`，須另外檢查是否缺少實測資料。

## 執行與續跑

使用 [專案 API 操作規範](../../../../docs/guidelines.md) 確認實驗授權。三個入口都接受原本的供應商、模型和輸入參數。以下為從 repository 根目錄執行的範例，每次新實驗請選空的輸出目錄。已有結果的目錄只供同輪接續。

```powershell
$runArgs = @('--provider', 'gemini', '--model', 'gemini-3.5-flash-lite', '--output-dir', 'output/v2/reproduction-01')
python -B code/backend/experiments/v2/m1.py --batch @runArgs
python -B code/backend/experiments/v2/m2.py --batch @runArgs
python -B code/backend/experiments/v2/m3.py --batch @runArgs
```

M1 沿用 v1 的直接問答；M2 和 M3 都對原題呼叫 `selector_for`。M3 預設從本輪輸出根目錄讀 M2，會核對版本、模型、問題、排名、節錄和技能。題目順序、打分、審查與凍結沿用 [M3 流程](../../../../readme.md#期末專題-m3--自適應記憶)，將入口換成 `experiments/v2/m3.py`。每道適應題先 `--grade`，再 `--batch`，有待審核提議才用 `--review-add`。第四題凍結後再執行 `--batch`，等四題都已作答才評分。M1、M2 的分數與 M2 的證據判定由評閱者登錄。

## 證據與記憶

使用同一份 PostgreSQL 18 索引、原始問題和 TF-IDF 排序，最多五份文件、每份一段連續 150 詞以內。指令頁有 Synopsis 和 Description 時，依問法選 Description、Parameters 或 Examples，遇到下一章節就截斷，接近上限時盡量取到句尾。章節缺失或一般文章回退至 v1。中文問法僅用於選段，搜尋與生成沿用原題。

策略提議沿用 v1 的欄位、容量、安全、重複與人工審查規則。新增診斷細分 JSON、欄位、動作、策略及關鍵字問題。策略選取只在比對時正規化任務詞，維持最多一條、同分先加入者優先，未命中就不載入。凍結後不更動記憶。

## 審查與驗證

- Reviewer：檢查 v1 的取段方式、策略格式失敗及匹配紀錄，區分找不到文件與文件內漏取證據。
- Design：先用獨立題庫比較三種選段，固定文件排名、篇幅和技能路由。
- Builder：M2 與 M3 共用選段，M3 額外處理記憶。保留 v1 的檔案與程式雜湊。
- Auditor：離線測試檢查篇幅、排名、命中與誤觸；另從儲存的回答逐題核對證據、引用、記憶雜湊及 API 用量。
