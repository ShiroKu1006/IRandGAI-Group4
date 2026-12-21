"""Serve a synthetic Gemini response through the local M2 web application."""

from unittest.mock import Mock, patch

from indexed_app import create_indexed_app
from indexer import DEFAULT_INDEX_PATH


def main():
    response = Mock(status_code=200)
    response.json.return_value = {
        "candidates": [
            {
                "finishReason": "STOP",
                "content": {
                    "parts": [
                        {"text": "VACUUM can reclaim space occupied by dead tuples. [D08, D999999]"}
                    ],
                },
            }
        ],
    }
    with (
        patch("indexed_app.load_api_key", return_value="offline-demo"),
        patch("gemini.requests.post", return_value=response),
    ):
        app = create_indexed_app(DEFAULT_INDEX_PATH)
        app.run(host="127.0.0.1", port=5000, use_reloader=False, load_dotenv=False)


if __name__ == "__main__":
    main()
