"""Improve proposal diagnostics and normalize a few equivalent task phrases."""

import json
import re

from experiments.v1.adaptive_memory import (
    UPDATE_INSTRUCTION as BASE_INSTRUCTION,
    normalize,
    select_lesson as match_keywords,
    validate_update as check_proposal,
)


UPDATE_INSTRUCTION = BASE_INSTRUCTION + """
只使用 action、keywords、lesson 這三種欄位，不要輸出 Markdown、解釋或額外欄位。
若有可用策略，keywords 填 1 到 6 個原題中出現、能跨主題觸發的短語（每個最多 40 字）。
優先用任務詞如「比較」、「何時執行」，避免單獨用產品名、特定物件、SQL 指令或「如何」。
lesson 最多 300 字。以下只示範格式，勿直接沿用例子的內容。
{"action":"ADD","keywords":["優缺點"],"lesson":"分別列出每個方案有證據支持的優點與限制。"}
{"action":"SKIP"}"""

# Match literal task phrases only. Keep SQL identifiers and the original query intact.
ALIASES = (
    (r"相較於|對照|比較一下|比較|有何不同|差別|差異", "比較"),
    (r"什麼時候執行|何時執行|執行時機|何時運行", "何時執行"),
    (r"用法範例|舉例|示範|範例", "範例"),
)


def task_words(text: str) -> str:
    text = normalize(text)
    for pattern, keyword in ALIASES:
        text = re.sub(pattern, keyword, text)
    return text


def select_lesson(question: str, memory: list[dict]) -> dict | None:
    candidates = [
        {**item, "keywords": [task_words(keyword) for keyword in item["keywords"]]}
        for item in memory
    ]
    best = match_keywords(task_words(question), candidates)
    if best is None:
        return None
    return next(item for item in memory if item["id"] == best["id"])


def validate_update(text: str, usage: dict, question_id: str, memory: list[dict]) -> dict:
    update = check_proposal(text, usage, question_id, memory)
    if update["reason"] != "malformed":
        return update

    try:
        proposal = json.loads(text)
    except ValueError:
        return {**update, "reason": "invalid_json"}
    if not isinstance(proposal, dict):
        reason = "not_object"
    elif "action" not in proposal:
        reason = "missing_fields"
    elif proposal["action"] not in ("ADD", "SKIP"):
        reason = "invalid_action"
    elif proposal["action"] == "SKIP":
        reason = "extra_fields"
    elif not {"keywords", "lesson"} <= proposal.keys():
        reason = "missing_fields"
    elif proposal.keys() - {"action", "keywords", "lesson"}:
        reason = "extra_fields"
    elif not isinstance(proposal["lesson"], str) or not 1 <= len(proposal["lesson"].strip()) <= 300:
        reason = "invalid_lesson"
    else:
        reason = "invalid_keywords"
    return {**update, "reason": reason}
