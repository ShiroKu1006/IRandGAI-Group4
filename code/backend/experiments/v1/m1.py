"""Run the direct-LLM baseline for the final project."""

import argparse
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from gemini import REPO_ROOT, GenerationError
from llm import add_model_arguments, generate_answer, load_api_key, select_model


METHOD = "m1"


def load_questions(input_dir: Path) -> dict[str, str]:
    adaptation, held_out = load_question_splits(input_dir)
    return adaptation | held_out


def load_question_splits(input_dir: Path) -> tuple[dict[str, str], dict[str, str]]:
    splits = []
    seen = set()
    for filename in ("adaptation.json", "held_out.json"):
        questions = {}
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
            if question_id in seen:
                raise ValueError(f"題號重複：{question_id}")
            if not isinstance(question, str) or not question.strip():
                raise ValueError(f"{question_id} 的問題必須是非空白字串")
            questions[question_id] = question
            seen.add(question_id)
        splits.append(questions)
    return splits[0], splits[1]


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
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "output" / "v1")
    add_model_arguments(parser)
    args = parser.parse_args(argv)

    try:
        llm = select_model(args.provider, args.model)
        questions = load_questions(args.input_dir)
        if not questions:
            raise ValueError("題庫沒有題目")
        if args.question_id is not None:
            if args.question_id not in questions:
                raise ValueError(f"題庫找不到 {args.question_id}")
            questions = {args.question_id: questions[args.question_id]}

        output_dir = args.output_dir / llm.model / METHOD
        api_key = None
        for question_id, question in questions.items():
            path = output_dir / f"{llm.model}_{METHOD}_{question_id}.json"
            if path.exists():
                print(f"結果已存在，略過 {path}")
                if not args.batch:
                    return 1
                continue
            if api_key is None:
                api_key = load_api_key(llm)

            output_dir.mkdir(parents=True, exist_ok=True)
            try:
                answer, usage = generate_answer(question, api_key, llm=llm)
            except GenerationError as exc:
                record_failure(output_dir, question_id, str(exc))
                raise ValueError(f"{question_id} 呼叫失敗（{exc}），已記錄至 failures.jsonl") from None

            result = {
                "question_id": question_id,
                "question": question,
                "method": METHOD,
                "provider": llm.provider,
                "model": llm.model,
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
