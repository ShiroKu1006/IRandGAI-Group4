"""Manually check whether the Gemini API accepts the project's API key."""

import sys
from pathlib import Path

import requests


def main() -> int:
    from experiments.v1.m1 import load_api_key

    try:
        api_key = load_api_key()
        response = requests.get(
            "https://generativelanguage.googleapis.com/v1beta/models",
            params={"pageSize": 1},
            headers={"x-goog-api-key": api_key},
            timeout=15,
            allow_redirects=False,
        )
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 1
    except requests.RequestException as exc:
        print(f"無法連線到 Gemini API（{type(exc).__name__}）", file=sys.stderr)
        return 1

    if response.status_code != 200:
        print(f"Gemini API 未完成金鑰檢查（HTTP {response.status_code}）", file=sys.stderr)
        return 1

    print("HTTP 200，Gemini API 已接受金鑰並回傳模型清單。")
    return 0


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    raise SystemExit(main())
