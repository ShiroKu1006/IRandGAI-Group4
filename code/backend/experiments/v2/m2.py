"""Run the static RAG experiment on the frozen PostgreSQL 18 index."""

import argparse
import json
import sys
from pathlib import Path


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.v2.excerpts import selector_for
from experiments.v1.m1 import load_questions, record_failure
from gemini import REPO_ROOT, GenerationError
from indexer import DEFAULT_INDEX_PATH, load_search_index
from llm import add_model_arguments, load_api_key, select_model
from qa import answer_question, load_base_instruction


METHOD = "m2"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--question-id", help="Run a single question by its ID")
    mode.add_argument("--batch", action="store_true", help="Run adaptation then held-out questions")
    parser.add_argument("--input-dir", type=Path, default=REPO_ROOT / "input")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "output" / "v2")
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
        index = None
        for question_id, question in questions.items():
            path = output_dir / f"{llm.model}_{METHOD}_{question_id}.json"
            if path.exists():
                print(f"結果已存在，略過 {path}")
                if not args.batch:
                    return 1
                continue
            if index is None:
                index = load_search_index(DEFAULT_INDEX_PATH)
                base_instruction = load_base_instruction()
                api_key = load_api_key(llm)
                output_dir.mkdir(parents=True, exist_ok=True)

            try:
                qa_result = answer_question(index, question, question_id, base_instruction, api_key,
                                            llm=llm, excerpt_selector=selector_for(question))
            except GenerationError as exc:
                record_failure(output_dir, question_id, str(exc))
                raise ValueError(f"{question_id} 呼叫失敗（{exc}），已記錄至 failures.jsonl") from None

            result = {
                "question_id": question_id,
                "question": question,
                "method": METHOD, "version": "v2",
                "provider": llm.provider,
                "model": llm.model,
                "respond": qa_result["respond"],
                "usage": qa_result["usage"],
                "score": -1,
                "index_snapshot": DEFAULT_INDEX_PATH.name,
                "skill_id": qa_result["skill_id"],
                "retrieved_documents": qa_result["retrieved_documents"],
                "abstained": qa_result["abstained"],
                "citations": qa_result["citations"],
                "grounded": None,
            }
            serialized = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
            with path.open("x", encoding="utf-8") as file:
                file.write(serialized)
            print(f"已寫入 {path}")
    except (ValueError, OSError) as exc:
        print(f"M2：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
