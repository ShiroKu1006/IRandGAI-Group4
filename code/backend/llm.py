"""Select the official LLM provider for an experiment and normalize its response."""

import re
from argparse import ArgumentParser
from dataclasses import dataclass
from pathlib import PureWindowsPath

import requests

import gemini
from gemini import ANSWER_INSTRUCTION, GenerationError


OPENAI_ENDPOINT = "https://api.openai.com/v1/responses"
OPENAI_KEY_ENV = "OPENAI_API_KEY"


@dataclass(frozen=True)
class ModelConfig:
    provider: str
    model: str

    def matches(self, result: dict) -> bool:
        # Outputs from before model selection were all generated with Gemini.
        return result.get("model") == self.model and result.get("provider", "gemini") == self.provider


DEFAULT_LLM = ModelConfig("gemini", gemini.MODEL)


def add_model_arguments(parser: ArgumentParser) -> None:
    parser.add_argument("--provider", choices=("gemini", "openai"), help="Official API provider")
    parser.add_argument("--model", help=f"API model ID (default: {DEFAULT_LLM.model})")


def select_model(provider: str | None, model: str | None) -> ModelConfig:
    model = (model or "").strip()
    if not model:
        if provider == "openai":
            raise ValueError("選擇 OpenAI 時請用 --model 指定模型 ID")
        return DEFAULT_LLM

    if (not re.fullmatch(r"[a-z0-9][a-z0-9._-]{0,127}", model)
            or model.endswith(".") or PureWindowsPath(model).is_reserved()):
        raise ValueError("--model 須為可用於結果檔名的模型 ID，只接受小寫英數、點、底線及連字號")

    if model.startswith(("gemini-", "gemma-")):
        if provider == "openai":
            raise ValueError("此模型 ID 屬於 Gemini API，請使用 --provider gemini")
        return ModelConfig("gemini", model)
    if provider == "openai" or (provider is None and re.match(r"(?:gpt-|o[0-9])", model)):
        return ModelConfig("openai", model)
    raise ValueError("無法搭配此模型 ID，請使用 Gemini 模型 ID 或明確指定 --provider openai")


def load_api_key(llm: ModelConfig = DEFAULT_LLM) -> str:
    key_name = OPENAI_KEY_ENV if llm.provider == "openai" else gemini.API_KEY_ENV
    return gemini.load_api_key(key_name)


def generate_answer(
    question: str,
    api_key: str,
    *,
    system_instruction: str = ANSWER_INSTRUCTION,
    evidence_json: str | None = None,
    lesson_json: str | None = None,
    llm: ModelConfig = DEFAULT_LLM,
) -> tuple[str, dict[str, int | None]]:
    if llm.provider == "gemini":
        return gemini.generate_answer(
            question, api_key, system_instruction=system_instruction, evidence_json=evidence_json,
            lesson_json=lesson_json, model=llm.model,
        )

    parts = [{"type": "input_text", "text": part}
             for part in (question, evidence_json, lesson_json) if part is not None]
    try:
        response = requests.post(
            OPENAI_ENDPOINT,
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": llm.model,
                "instructions": system_instruction,
                "input": [{"role": "user", "content": parts}],
                "store": False,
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
        if payload["status"] != "completed":
            raise GenerationError("IncompleteResponse")
        content = [part for item in payload["output"]
                   if item.get("type") == "message" and item.get("role") == "assistant"
                   for part in item["content"]]
        if any(part["type"] == "refusal" for part in content):
            raise GenerationError("ModelRefusal")
        answer = "".join(part["text"] for part in content if part["type"] == "output_text")
        if not answer.strip():
            raise GenerationError("EmptyAnswer")
        usage = payload.get("usage")
        usage = {} if usage is None else usage
        return answer, {key: usage.get(key) for key in gemini.TOKEN_FIELDS}
    except (AttributeError, KeyError, TypeError, ValueError):
        raise GenerationError("InvalidResponse") from None
