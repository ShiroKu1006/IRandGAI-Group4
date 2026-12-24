"""Durable checkpoints and frozen inputs for an M3 run."""

import hashlib
import json
import os
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from experiments.v1.adaptive_memory import MAX_LESSONS
from gemini import GenerationError
from llm import DEFAULT_LLM, ModelConfig


METHOD = "m3"


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except ValueError:
        raise ValueError(f"無法讀取 JSON：{path}") from None


def digest(path: Path) -> str:
    with path.open("rb") as source:
        return hashlib.file_digest(source, "sha256").hexdigest()


def atomic_write(path: Path, text: str) -> None:
    # The run lock protects this staging file. A restart can replace an incomplete write.
    staging = path.with_name(".checkpoint")
    with staging.open("w", encoding="utf-8", newline="\n") as stream:
        stream.write(text)
        stream.flush()
        os.fsync(stream.fileno())
    staging.replace(path)


@contextmanager
def run_lock(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / ".run.lock").open("a+b") as stream:
        if os.name == "nt":
            import msvcrt

            stream.seek(0)
            try:
                msvcrt.locking(stream.fileno(), msvcrt.LK_NBLCK, 1)
            except OSError:
                raise ValueError("此 M3 輸出目錄已有執行中的程序") from None
        else:
            import fcntl

            try:
                fcntl.flock(stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("此 M3 輸出目錄已有執行中的程序") from None
        yield  # Closing the handle releases the lock on either platform.


class RunFiles:
    def __init__(self, directory: Path, llm: ModelConfig = DEFAULT_LLM):
        self.directory = directory
        self.llm = llm

    def path(self, filename: str) -> Path:
        return self.directory / filename

    def read(self, filename: str):
        return read_json(self.path(filename))

    def write(self, filename: str, value) -> None:
        atomic_write(self.path(filename), json.dumps(value, ensure_ascii=False, indent=2) + "\n")

    def result_name(self, question_id: str) -> str:
        return f"{self.llm.model}_{METHOD}_{question_id}.json"

    def save_result(self, result: dict) -> None:
        self.write(self.result_name(result["question_id"]), result)

    def initialize(self, configuration: dict) -> None:
        if self.path("run.json").exists():
            self.verify_configuration(configuration)
            return
        if any(path.name not in {".run.lock", ".checkpoint"} for path in self.directory.iterdir()):
            raise ValueError("輸出目錄已有檔案，但缺少 run.json，請確認原始實驗目錄")
        self.write("run.json", configuration)

    def verify_configuration(self, configuration: dict) -> None:
        saved = self.read("run.json")
        if not isinstance(saved, dict):
            raise ValueError("run.json 須包含原始實驗設定")
        if saved != configuration:
            changed = sorted(
                key for key in saved.keys() | configuration.keys()
                if saved.get(key) != configuration.get(key)
            )
            raise ValueError(f"本輪實驗設定已變更：{', '.join(changed)}")

    def read_phase(self, questions: dict[str, str], phase: str) -> dict[str, dict]:
        results = {}
        gap = False
        for question_id, question in questions.items():
            filename = self.result_name(question_id)
            if not self.path(filename).exists():
                gap = True
                continue
            result = self.read(filename)
            expected = {"question": question, "question_id": question_id, "phase": phase, "method": METHOD}
            if (gap or not isinstance(result, dict) or not self.llm.matches(result)
                    or any(result.get(key) != value for key, value in expected.items())):
                raise ValueError(f"{question_id} 的批次檢查點不一致")
            results[question_id] = result
        return results

    def sync_memory(self, adaptation: dict[str, dict], expected_count: int, *, held_out_started: bool):
        memory, log = [], []
        for question_id, result in adaptation.items():
            update = result["memory_update"]
            if update is None or update["decision"] == "PENDING":
                break
            if result["score"] not in (0, 1) or update["decision"] not in {"ADD", "SKIP"}:
                raise ValueError(f"{question_id} 的記憶提交缺少有效評分或決定")
            if update["decision"] == "ADD":
                entry = update["entry"]
                if entry["source_question_id"] != question_id or entry["id"] != f"L-{question_id}":
                    raise ValueError(f"{question_id} 的記憶 ID 與來源題不一致")
                memory.append(entry)
            log.append({"question_id": question_id, **update})
        if len(memory) > MAX_LESSONS or len(adaptation) - len(log) > 1:
            raise ValueError("adaptation 的記憶容量或檢查點順序不一致")

        memory_path = self.path("memory.json")
        log_path = self.path("memory-updates.jsonl")
        memory_exists, log_exists = memory_path.exists(), log_path.exists()
        saved_memory = self.read("memory.json") if memory_exists else []
        saved_log = log_path.read_text(encoding="utf-8") if log_exists else ""
        expected_log = "".join(json.dumps(item, ensure_ascii=False) + "\n" for item in log)

        if self.path("freeze.json").exists():
            if len(log) != expected_count or saved_memory != memory or saved_log != expected_log:
                raise ValueError("凍結後的記憶或更新紀錄與 adaptation 決定不一致")
            self.verify_freeze()
            return memory, True
        if held_out_started or self.has_held_out_calls():
            raise ValueError("held-out 已執行，但缺少 freeze.json")
        if saved_memory != memory[:len(saved_memory)] or not expected_log.startswith(saved_log):
            raise ValueError("記憶檔或更新紀錄與已提交的 adaptation 決定不一致")
        if not memory_exists or saved_memory != memory:
            self.write("memory.json", memory)
        if not log_exists or saved_log != expected_log:
            atomic_write(log_path, expected_log)
        frozen = len(log) == expected_count
        if frozen:
            self.write("freeze.json", self.freeze_record())
        return memory, frozen

    def has_held_out_calls(self) -> bool:
        path = self.path("calls.jsonl")
        return path.exists() and any(
            json.loads(line)["phase"] == "held_out" for line in path.read_text(encoding="utf-8").splitlines()
        )

    def verify_freeze(self) -> dict:
        record = self.read("freeze.json")
        if record != self.freeze_record():
            raise ValueError("凍結版本已變更，請使用原本的記憶與實驗設定")
        return record

    def freeze_record(self) -> dict:
        return {
            "run_sha256": digest(self.path("run.json")),
            "memory_sha256": digest(self.path("memory.json")),
            "updates_sha256": digest(self.path("memory-updates.jsonl")),
        }

    def call(self, question_id: str, phase: str, stage: str, operation):
        call = {"attempt_id": uuid4().hex, "question_id": question_id, "phase": phase, "stage": stage}
        self.call_event(call, status="started")
        try:
            value, usage = operation()
        except GenerationError as exc:
            self.call_event(call, status="failed", error_type=str(exc), usage=None)
            raise ValueError(f"{question_id} {stage} 呼叫失敗（{exc}），已記錄至 calls.jsonl") from None
        self.call_event(call, status="succeeded", usage=usage)
        return value, usage

    def call_event(self, call: dict, **event) -> None:
        path = self.path("calls.jsonl")
        previous = path.read_text(encoding="utf-8") if path.exists() else ""
        entry = {**call, "timestamp": datetime.now(timezone.utc).isoformat(), **event}
        atomic_write(path, previous + json.dumps(entry) + "\n")
