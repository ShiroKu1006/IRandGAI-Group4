from os import environ
from uuid import uuid4

from app import create_app
from gemini import load_api_key
from indexer import DEFAULT_INDEX_PATH, load_search_index
from qa import answer_question, load_base_instruction


def create_indexed_app(index_path=None):
    if index_path is None:
        index_path = environ.get("SEARCH_INDEX_PATH") or DEFAULT_INDEX_PATH
    index = load_search_index(index_path)

    def ask(question):
        return answer_question(
            index, question, f"WEB-{uuid4().hex}", load_base_instruction(), load_api_key()
        )

    return create_app(search=index.search, ask=ask)
