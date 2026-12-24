import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

import gemini
from experiments.v1 import m1
from llm import DEFAULT_LLM, OPENAI_ENDPOINT, ModelConfig, generate_answer, load_api_key, select_model


OPENAI_MODEL = "gpt-6.1-terra"
OPENAI_LLM = ModelConfig("openai", OPENAI_MODEL)
OPENAI_USAGE = {"input_tokens": 11, "output_tokens": 7, "total_tokens": 18}


def openai_response(text):
    response = Mock(status_code=200)
    response.json.return_value = {
        "status": "completed",
        "output": [
            {"type": "reasoning", "summary": []},
            {"type": "message", "role": "assistant", "content": [{"type": "output_text", "text": text}]},
        ],
        "usage": {**OPENAI_USAGE, "output_tokens_details": {"reasoning_tokens": 3}},
    }
    return response


class ModelSelectionTests(unittest.TestCase):
    def test_defaults_and_selection(self):
        self.assertEqual(select_model(None, None), DEFAULT_LLM)
        self.assertEqual(select_model(None, OPENAI_MODEL), OPENAI_LLM)
        self.assertEqual(select_model("openai", OPENAI_MODEL), OPENAI_LLM)
        self.assertEqual(select_model(None, "gemini-2.5-flash"), ModelConfig("gemini", "gemini-2.5-flash"))
        for options in (("openai", None), ("gemini", OPENAI_MODEL), ("openai", gemini.MODEL),
                        (None, "unknown"), ("openai", "../elsewhere")):
            with self.subTest(options=options), self.assertRaises(ValueError):
                select_model(*options)

    def test_openai_reads_only_its_own_key(self):
        with (
            patch.dict("os.environ", {"GEMINI_API_KEY": "unused-gemini", "OPENAI_API_KEY": ""}, clear=True),
            patch.object(Path, "read_text", return_value="GEMINI_API_KEY=unused-file-key\nOPENAI_API_KEY=openai-file-key\n"),
        ):
            self.assertEqual(load_api_key(OPENAI_LLM), "openai-file-key")
            self.assertEqual(load_api_key(), "unused-gemini")

    def test_selected_gemini_model_uses_its_own_endpoint(self):
        response = Mock(status_code=200)
        response.json.return_value = {
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": "Answer"}]}}],
        }
        with patch("requests.post", return_value=response) as request:
            generate_answer("Question", "mock-key", llm=select_model(None, "gemini-2.5-flash"))
        self.assertEqual(request.call_args.args[0], f"{gemini.MODELS_ENDPOINT}/gemini-2.5-flash:generateContent")

    def test_openai_does_not_save_incomplete_text_as_an_answer(self):
        response = openai_response("Partial text")
        response.json.return_value["status"] = "incomplete"
        with patch("requests.post", return_value=response), self.assertRaisesRegex(gemini.GenerationError, "IncompleteResponse"):
            generate_answer("Question", "mock-key", llm=OPENAI_LLM)

    def test_m1_openai_sends_only_the_question_and_saves_model_and_usage(self):
        path_open = mock_open()
        with (
            patch.object(m1, "load_questions", return_value={"Q101": "Original question"}),
            patch.object(m1, "load_api_key", return_value="mock-openai-key") as load_key,
            patch("requests.post", return_value=openai_response("An answer")) as request,
            patch.object(Path, "exists", return_value=False),
            patch.object(Path, "mkdir"),
            patch.object(Path, "open", lambda path, mode, **kwargs: path_open(path, mode, **kwargs)),
            redirect_stdout(StringIO()),
        ):
            self.assertEqual(m1.main(["--batch", "--model", OPENAI_MODEL]), 0)
        load_key.assert_called_once_with(OPENAI_LLM)
        self.assertEqual(request.call_args.args[0], OPENAI_ENDPOINT)
        self.assertEqual(request.call_args.kwargs["headers"], {"Authorization": "Bearer mock-openai-key"})
        self.assertFalse(request.call_args.kwargs["allow_redirects"])
        self.assertEqual(request.call_args.kwargs["json"], {
            "model": OPENAI_MODEL, "instructions": gemini.ANSWER_INSTRUCTION, "store": False,
            "input": [{"role": "user", "content": [{"type": "input_text", "text": "Original question"}]}],
        })
        self.assertEqual(path_open.call_args.args[0].parts[-3:], (OPENAI_MODEL, "m1", f"{OPENAI_MODEL}_m1_Q101.json"))
        result = json.loads(path_open().write.call_args.args[0])
        self.assertEqual((result["provider"], result["model"], result["usage"]), ("openai", OPENAI_MODEL, OPENAI_USAGE))
