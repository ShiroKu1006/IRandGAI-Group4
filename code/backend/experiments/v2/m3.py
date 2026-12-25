"""Run the sequential adaptive RAG experiment with human scoring and review."""

import argparse
import json
import sys
from pathlib import Path


if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.v1.adaptive_memory import update_payload
from experiments.v2.adaptive_memory import UPDATE_INSTRUCTION, select_lesson, validate_update
from experiments.v2.excerpts import selector_for
from experiments.v1.m1 import load_question_splits
from experiments.v1.m3_state import METHOD, RunFiles, digest, read_json, run_lock
from gemini import REPO_ROOT
from indexer import DEFAULT_INDEX_PATH, load_search_index
from llm import ModelConfig, add_model_arguments, generate_answer, load_api_key, select_model
from qa import BACKEND_DIR, generate_prepared_answer, load_base_instruction, prepare_question


CONFIG_FILES = (
    "gemini.py", "llm.py", "qa.py", "indexer.py", "search.py", "preprocess.py", "context.md", "skill_router.py",
    "skills/evidence-based-answering/SKILL.md", "skills/evidence-based-comparison/SKILL.md",
    "experiments/v1/excerpts.py", "experiments/v1/m1.py",
    "experiments/v2/excerpts.py", "experiments/v2/m2.py", "experiments/v2/m3.py", "experiments/v2/adaptive_memory.py",
    "experiments/v1/m3_state.py", "experiments/v1/adaptive_memory.py",
)
ADAPTATION = "adaptation"
HELD_OUT = "held_out"


def configuration(input_dir: Path, llm: ModelConfig) -> dict:
    return {
        "version": "v2",
        "provider": llm.provider,
        "model": llm.model,
        "index_snapshot": DEFAULT_INDEX_PATH.name,
        "index_sha256": digest(DEFAULT_INDEX_PATH),
        **{f"input/{name}": digest(input_dir / name)
           for name in ("adaptation.json", "held_out.json", "reference_answers.json")},
        **{name: digest(BACKEND_DIR / name) for name in CONFIG_FILES},
    }


class Experiment:
    def __init__(self, files: RunFiles, input_dir: Path, baseline_dir: Path):
        self.files = files
        self.llm = files.llm
        self.input_dir = input_dir
        self.baseline_dir = baseline_dir
        self.adaptation, self.held_out = load_question_splits(input_dir)
        if len(self.adaptation) != 4 or len(self.held_out) != 4:
            raise ValueError("M3 題庫須各有四題 adaptation 與 held-out，依檔內順序執行")
        self.files.initialize(configuration(input_dir, self.llm))
        self.adaptation_results = self.files.read_phase(self.adaptation, ADAPTATION)
        self.held_out_results = self.files.read_phase(self.held_out, HELD_OUT)
        self.sync_memory()
        self.index = None
        self.api_key = None

    def sync_memory(self) -> None:
        self.memory, self.frozen = self.files.sync_memory(
            self.adaptation_results, len(self.adaptation), held_out_started=bool(self.held_out_results)
        )
        if self.held_out_results:
            memory_digest = self.files.read("freeze.json")["memory_sha256"]
            for question_id, result in self.held_out_results.items():
                if result.get("memory_sha256") != memory_digest or result["memory_update"] is not None:
                    raise ValueError(f"{question_id} 的結果與 held-out 凍結版本不一致")

    def key(self) -> str:
        if self.api_key is None:
            self.api_key = load_api_key(self.llm)
        return self.api_key

    def batch(self) -> None:
        if self.frozen:
            for question_id, question in self.held_out.items():
                if question_id not in self.held_out_results:
                    self.answer(question_id, question, HELD_OUT)
            print("四題 held-out 均已作答，可人工評分。")
            return

        for question_id, question in self.adaptation.items():
            result = self.adaptation_results.get(question_id)
            if result is None:
                self.answer(question_id, question, ADAPTATION)
                print(f"{question_id} 等待人工評分（--grade）。")
                return
            if result["score"] == -1:
                print(f"{question_id} 等待人工評分（--grade）。")
                return
            update = result["memory_update"]
            if update is None:
                update = self.propose_update(result)
            if update["decision"] == "PENDING":
                print(f"{question_id} 等待審閱（--review-add）。")
                print(json.dumps(update["entry"], ensure_ascii=False, indent=2))
                return
            if self.frozen:
                print("adaptation 已完成並凍結。下次 --batch 執行 held-out。")
                return

    def answer(self, question_id: str, question: str, phase: str) -> None:
        if self.index is None:
            self.index = load_search_index(DEFAULT_INDEX_PATH)
        prepared = prepare_question(self.index, question, question_id, load_base_instruction(),
                                    excerpt_selector=selector_for(question))
        baseline = read_json(self.baseline_dir / f"{self.llm.model}_m2_{question_id}.json")
        expected = {
            "question_id": question_id, "question": question, "method": "m2", "version": "v2",
            "index_snapshot": DEFAULT_INDEX_PATH.name, "skill_id": prepared.skill_id,
            "retrieved_documents": prepared.evidence,
        }
        if (not isinstance(baseline, dict) or not self.llm.matches(baseline)
                or any(baseline.get(key) != value for key, value in expected.items())):
            raise ValueError(f"{question_id} 的供應商、模型、問題、索引、文件排名、節錄或技能與 M2 不一致")

        frozen = None
        if phase == HELD_OUT:
            self.files.verify_configuration(configuration(self.input_dir, self.llm))
            frozen = self.files.verify_freeze()
        key = self.key()
        selected = select_lesson(question, self.memory)

        def generate():
            answer = generate_prepared_answer(
                prepared, key, lesson=selected["lesson"] if selected else None, llm=self.llm
            )
            return answer, answer["usage"]

        answer, _ = self.files.call(question_id, phase, "answer", generate)
        result = {
            "question_id": question_id, "question": question, "method": METHOD, "version": "v2",
            "provider": self.llm.provider, "model": self.llm.model,
            "phase": phase, "index_snapshot": DEFAULT_INDEX_PATH.name, **answer,
            "selected_memory_id": selected["id"] if selected else None,
            "score": -1, "grounded": None, "feedback": None, "memory_update": None,
        }
        if frozen is not None:
            result["memory_sha256"] = frozen["memory_sha256"]
        self.files.save_result(result)
        if frozen is not None:
            self.held_out_results[question_id] = result
        print(f"已寫入 {self.files.result_name(question_id)}")

    def propose_update(self, result: dict) -> dict:
        question_id = result["question_id"]
        key = self.key()
        payload = update_payload(result, self.memory)
        text, usage = self.files.call(
            question_id, ADAPTATION, "memory_update",
            lambda: generate_answer(payload, key, system_instruction=UPDATE_INSTRUCTION, llm=self.llm),
        )
        update = validate_update(text, usage, question_id, self.memory)
        self.commit_update(result, update)
        return update

    def grade(self, question_id: str, score: int, grounded: bool | None, feedback: str) -> None:
        if question_id in self.adaptation_results:
            result = self.adaptation_results[question_id]
        elif question_id in self.held_out_results and len(self.held_out_results) == len(self.held_out):
            result = self.held_out_results[question_id]
        else:
            raise ValueError(f"{question_id} 尚未作答，或四題 held-out 尚未全部作答")
        if result["score"] != -1:
            raise ValueError(f"{question_id} 已登錄評分")
        references = read_json(self.input_dir / "reference_answers.json")
        labels = [item.get("answerable") for item in references if item.get("question_id") == question_id]
        if len(labels) != 1 or not isinstance(labels[0], bool):
            raise ValueError(f"{question_id} 缺少唯一的 answerable 標記")
        if labels[0] != (grounded is not None):
            raise ValueError("可回答題請填 yes 或 no，預期拒答題請填 na")
        if grounded and (score != 1 or result["citations"]["status"] != "valid" or result["abstained"]):
            raise ValueError("grounded=yes 須答對、有效引用且未拒答")
        self.files.save_result({**result, "score": score, "grounded": grounded, "feedback": feedback})
        print(f"已登錄 {question_id} 評分。")

    def review(self, question_id: str, decision: str) -> None:
        result = self.adaptation_results.get(question_id)
        update = result["memory_update"] if result else None
        if self.frozen or update is None or update["decision"] != "PENDING":
            raise ValueError(f"{question_id} 沒有待審閱的 ADD")
        if decision == "approve":
            entry = update["entry"]
            proposal = json.dumps({"action": "ADD", "keywords": entry["keywords"], "lesson": entry["lesson"]})
            checked = validate_update(proposal, update["usage"], question_id, self.memory)
            if checked["decision"] != "PENDING" or checked["entry"] != entry:
                raise ValueError(f"{question_id} 的待審閱策略未通過驗證")
            update = {**checked, "decision": "ADD", "reason": "approved"}
        else:
            update = {**update, "decision": "SKIP", "reason": "reviewer_skip", "entry": None}
        self.commit_update(result, update)
        if self.frozen:
            print("adaptation 已完成並凍結。下次 --batch 執行 held-out。")

    def commit_update(self, result: dict, update: dict) -> None:
        result = {**result, "memory_update": update}
        self.files.save_result(result)
        self.adaptation_results[result["question_id"]] = result
        self.sync_memory()
        if update["decision"] != "PENDING":
            print(f"{result['question_id']} 記憶決定：{update['decision']}（{update['reason']}）")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--batch", action="store_true", help="Resume the next experiment step")
    mode.add_argument("--grade", metavar="QUESTION_ID", help="Record a human score and feedback")
    mode.add_argument("--review-add", metavar="QUESTION_ID", help="Review a validated strategy proposal")
    parser.add_argument("--score", type=int, choices=(0, 1))
    parser.add_argument("--grounded", choices=("yes", "no", "na"))
    parser.add_argument("--feedback")
    parser.add_argument("--decision", choices=("approve", "skip"))
    parser.add_argument("--input-dir", type=Path, default=REPO_ROOT / "input")
    parser.add_argument("--output-dir", type=Path, default=REPO_ROOT / "output" / "v2")
    parser.add_argument("--m2-output-dir", type=Path, default=None,
                        help="M2 output root, before the model and method subdirectories")
    add_model_arguments(parser)
    args = parser.parse_args(argv)
    grading_fields = (args.score, args.grounded, args.feedback)
    if args.grade and (None in grading_fields or not args.feedback.strip()):
        parser.error("--grade 需要 --score、--grounded 和非空白的 --feedback")
    if not args.grade and any(value is not None for value in grading_fields):
        parser.error("--score、--grounded 和 --feedback 只適用於 --grade")
    if bool(args.review_add) != (args.decision is not None):
        parser.error("--review-add 和 --decision 必須一起使用")

    try:
        llm = select_model(args.provider, args.model)
        directory = args.output_dir / llm.model / METHOD
        if not args.batch and not (directory / "run.json").is_file():
            raise ValueError("找不到這輪 M3 實驗，請先執行 --batch")
        with run_lock(directory):
            experiment = Experiment(RunFiles(directory, llm), args.input_dir, (args.m2_output_dir or args.output_dir) / llm.model / "m2")
            if args.batch:
                experiment.batch()
            elif args.grade:
                grounded = {"yes": True, "no": False, "na": None}[args.grounded]
                experiment.grade(args.grade, args.score, grounded, args.feedback.strip())
            else:
                experiment.review(args.review_add, args.decision)
    except (OSError, ValueError, TypeError, AttributeError, KeyError) as exc:
        print(f"M3：{exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
