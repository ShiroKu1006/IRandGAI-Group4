"""Gemini client shared by the experiments and web question answering."""

import os
import re
from pathlib import Path

import requests


REPO_ROOT = Path(__file__).resolve().parents[2]
MODEL = "gemini-3.5-flash-lite"
API_KEY_ENV = "GEMINI_API_KEY"
MODELS_ENDPOINT = "https://generativelanguage.googleapis.com/v1beta/models"
ENDPOINT = f"{MODELS_ENDPOINT}/{MODEL}:generateContent"
ANSWER_INSTRUCTION = "請以問題使用的語言簡潔回答。若資訊不足以可靠作答，請明確說明。只輸出答案文字。"
TOKEN_FIELDS = {
    "input_tokens": "promptTokenCount",
    "output_tokens": "candidatesTokenCount",
    "total_tokens": "totalTokenCount",
}


class GenerationError(Exception):
    """A safe error category for a failed API call or response."""


class GeminiConfigurationError(ValueError):
    """The backend cannot load a usable Gemini API key."""


def load_api_key(key_name: str = API_KEY_ENV) -> str:
    api_key = os.environ.get(key_name, "").strip()
    if api_key:
        return api_key

    dotenv_path = REPO_ROOT / ".env"
    try:
        dotenv = dotenv_path.read_text(encoding="utf-8-sig")
    except FileNotFoundError:
        dotenv = ""
    except (OSError, UnicodeError):
        raise GeminiConfigurationError("無法讀取專案根目錄的 .env，請確認檔案權限與 UTF-8 編碼") from None

    assignment = re.compile(
        rf"""[ \t]*(?:export[ \t]+)?{re.escape(key_name)}[ \t]*=[ \t]*(?:"([^"]*)"|'([^']*)'|([^#'"\s]*))[ \t]*(?:#.*)?"""
    )
    for line in dotenv.splitlines():
        match = assignment.fullmatch(line)
        if match is not None:
            api_key = next(value for value in match.groups() if value is not None).strip()
    if not api_key:
        raise GeminiConfigurationError(f"請在專案根目錄的 .env 設定 {key_name}，或設定同名環境變數")
    return api_key


def generate_answer(
    question: str,
    api_key: str,
    *,
    system_instruction: str = ANSWER_INSTRUCTION,
    evidence_json: str | None = None,
    lesson_json: str | None = None,
    model: str = MODEL,
) -> tuple[str, dict[str, int | None]]:
    parts = [{"text": question}]
    if evidence_json is not None:
        parts.append({"text": evidence_json})
    if lesson_json is not None:
        parts.append({"text": lesson_json})
    try:
        response = requests.post(
            ENDPOINT if model == MODEL else f"{MODELS_ENDPOINT}/{model}:generateContent",
            headers={"x-goog-api-key": api_key},
            json={
                "contents": [{"role": "user", "parts": parts}],
                "systemInstruction": {"parts": [{"text": system_instruction}]},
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
