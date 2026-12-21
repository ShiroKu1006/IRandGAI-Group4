"""Run the Gemini 3.5 Flash-Lite direct-LLM baseline for the final project."""

import argparse
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import requests


REPO_ROOT = Path(__file__).resolve().parents[3]
MODEL = "gemini-3.5-flash-lite"
METHOD = "m1"
API_KEY_ENV = "GEMINI_API_KEY"
ENDPOINT = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
ANSWER_INSTRUCTION = "請以問題使用的語言簡潔回答。若資訊不足以可靠作答，請明確說明。只輸出答案文字。"
TOKEN_FIELDS = {
    "input_tokens": "promptTokenCount",
    "output_tokens": "candidatesTokenCount",
    "total_tokens": "totalTokenCount",
}


class GenerationError(Exception):
    """A safe error category for a failed API call or response."""


def load_api_key() -> str:
    api_key = os.environ.get(API_KEY_ENV, "").strip()
    if api_key:
        return api_key

    dotenv_path = REPO_ROOT / ".env"
    try:
        dotenv = dotenv_path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        dotenv = ""
    except (OSError, UnicodeError):
        raise ValueError("無法讀取專案根目錄的 .env，請確認檔案權限與 UTF-8 編碼") from None

    assignment = re.compile(
        rf"""[ \t]*(?:export[ \t]+)?{API_KEY_ENV}[ \t]*=[ \t]*(?:"([^"]*)"|'([^']*)'|([^#'"\s]*))[ \t]*(?:#.*)?"""
    )
    for line in dotenv.splitlines():
        match = assignment.fullmatch(line)
        if match is not None:
            api_key = next(value for value in match.groups() if value is not None).strip()
    if not api_key:
        raise ValueError(f"請在專案根目錄的 .env 設定 {API_KEY_ENV}，或設定同名環境變數")
    return api_key


def load_questions(input_dir: Path) -> dict[str, str]:
    questions = {}
    for filename in ("adaptation.json", "held_out.json"):
        path = input_dir / filename
        try:
            entries = json.loads(path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise ValueError(f"無法讀取題庫 {path}（{type(exc).__name__}）") from None
        if not isinstance(entries, list):
            raise ValueError(f"{path} 必須是 JSON 陣列")
        for position, entry in enumerate(entries, start=1):
            if not isinstance(entry, dict) or entry.keys() != {"question_id", "question"}:
                raise ValueError(f"{path} 第 {position} 筆必須包含 question_id 和 question")
            question_id, question = entry["question_id"], entry["question"]
            if not isinstance(question_id, str) or not re.fullmatch(r"Q[0-9]+", question_id):
                raise ValueError(f"{path} 第 {position} 筆的題號格式不符")
            if question_id in questions:
                raise ValueError(f"題號重複：{question_id}")
            if not isinstance(question, str) or not question.strip():
                raise ValueError(f"{question_id} 的問題必須是非空白字串")
            questions[question_id] = question
    return questions


def generate_answer(question: str, api_key: str) -> tuple[str, dict[str, int | None]]:
    try:
        response = requests.post(
            ENDPOINT,
            headers={"x-goog-api-key": api_key},
            json={
                "contents": [{"role": "user", "parts": [{"text": question}]}],
                "systemInstruction": {"parts": [{"text": ANSWER_INSTRUCTION}]},
            },
            timeout=(10, 120),
            allow_redirects=False,
        )
    except requests.RequestException as exc:
        raise GenerationError(type(exc).__name__) from None

    if response.status_code != 200:
        raise GenerationError(f"HTTP_{response.status_code}")

    try:
        payload = response.json()
        candidate = payload["candidates"][0]
        if candidate["finishReason"] != "STOP":
            raise GenerationError("IncompleteResponse")
        answer = "".join(
            part["text"]
            for part in candidate["content"]["parts"]
            if "text" in part and not part.get("thought")
        )
        if not answer.strip():
            raise GenerationError("EmptyAnswer")
        metadata = payload.get("usageMetadata", {})
        usage = {key: metadata.get(field) for key, field in TOKEN_FIELDS.items()}
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        raise GenerationError("InvalidResponse") from None
    return answer, usage


def record_failure(output_dir: Path, question_id: str, error_type: str) -> None:
    entry = {
        "question_id": question_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "error_type": error_type,
    }
    with (output_dir / "failures.jsonl").open("a", encoding="utf-8") as log:
        log.write(json.dumps(entry) + "\n")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--question-id", help="Run a single question by its ID")
    mode.add_argument("--batch", action="store_true", help="Run adaptation then held-out questions")
    parser.add_argument("--input-dir", type=Path, default=REPO_ROOT / "input")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "output")
    args = parser.parse_args(argv)

    try:
        questions = load_questions(args.input_dir)
        if not questions:
            raise ValueError("題庫沒有題目")
        if args.question_id is not None:
            if args.question_id not in questions:
                raise ValueError(f"題庫找不到 {args.question_id}")
            questions = {args.question_id: questions[args.question_id]}

        output_dir = args.output_dir / MODEL / METHOD
        api_key = None
        for question_id, question in questions.items():
            path = output_dir / f"{MODEL}_{METHOD}_{question_id}.json"
            if path.exists():
                print(f"結果已存在，略過 {path}")
                if not args.batch:
                    return 1
                continue
            if api_key is None:
                api_key = load_api_key()

            output_dir.mkdir(parents=True, exist_ok=True)
            try:
                answer, usage = generate_answer(question, api_key)
            except GenerationError as exc:
                record_failure(output_dir, question_id, str(exc))
                raise ValueError(f"{question_id} 呼叫失敗（{exc}），已記錄至 failures.jsonl") from None

            result = {
                "question_id": question_id,
                "question": question,
                "method": METHOD,
                "model": MODEL,
                "respond": answer,
                "usage": usage,
                "score": -1,
            }
            serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
            with path.open("x", encoding="utf-8") as file:
                file.write(serialized)
            print(f"已寫入 {path}")
    except (ValueError, OSError) as exc:
        print(f"M1：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
