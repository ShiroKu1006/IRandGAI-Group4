import json
import unittest
from unittest.mock import Mock, patch

from app import create_app
from gemini import GeminiConfigurationError
from indexed_app import create_indexed_app
from indexer import DEFAULT_INDEX_PATH


class QaApiTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = create_indexed_app(DEFAULT_INDEX_PATH).test_client()

    def ask(self, question, answer):
        response = Mock(status_code=200)
        response.json.return_value = {
            "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": answer}]}}],
        }
        with (
            patch("indexed_app.load_api_key", return_value="offline-test-key"),
            patch("gemini.requests.post", return_value=response) as post,
        ):
            result = self.client.post("/api/qa", json={"question": question})
        post.assert_called_once()
        return result, post.call_args.kwargs["json"]

    def test_valid_citation_links_to_the_index_and_preserves_original_question(self):
        question = "  What space does VACUUM reclaim from dead tuples?  "
        response, request = self.ask(question, "VACUUM reclaims space. [D08]")
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["skill_id"], "evidence-based-answering")
        self.assertEqual(result["citations"], {"status": "valid", "doc_ids": [8], "invalid_ids": []})
        self.assertEqual(result["sources"][0]["citation_id"], "D08")
        self.assertEqual(result["sources"][0]["url"], "https://www.postgresql.org/docs/18/sql-vacuum.html")
        parts = request["contents"][0]["parts"]
        self.assertEqual(parts[0]["text"], question)
        evidence = json.loads(parts[1]["text"])
        self.assertEqual(len(evidence), 5)
        self.assertTrue(all(len(item["excerpt"].split()) <= 150 for item in evidence))

    def test_comparison_returns_only_valid_sources_and_marks_invalid_ids(self):
        answer = "The view commands differ. [D103, D999999] https://example.test"
        response, _ = self.ask(
            "What is the difference between CREATE VIEW and CREATE MATERIALIZED VIEW? "
            "When does the underlying query run?",
            answer,
        )
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["answer"], answer)
        self.assertEqual(result["skill_id"], "evidence-based-comparison")
        self.assertEqual(result["citations"], {
            "status": "invalid", "doc_ids": [103], "invalid_ids": ["[D999999]"],
        })
        self.assertEqual([source["url"] for source in result["sources"]], [
            "https://www.postgresql.org/docs/18/sql-createview.html",
        ])

    def test_zero_hits_use_one_answer_call_and_return_no_match(self):
        response, request = self.ask("zzqvnmxxunknownterm", "[INSUFFICIENT_EVIDENCE] No evidence.")
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["status"], "no_match")
        self.assertIsNone(result["answer"])
        self.assertIsNone(result["skill_id"])
        self.assertEqual(result["sources"], [])
        self.assertEqual(json.loads(request["contents"][0]["parts"][1]["text"]), [])
        self.assertNotIn("# evidence-based-", request["systemInstruction"]["parts"][0]["text"])

    def test_refusal_with_hits_is_distinct_from_zero_hits(self):
        response, _ = self.ask("What was our VACUUM runtime?", "[INSUFFICIENT_EVIDENCE] No timing data.")
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["status"], "insufficient_evidence")
        self.assertEqual(result["answer"], "No timing data.")
        self.assertEqual(result["skill_id"], "evidence-based-answering")
        self.assertEqual(result["sources"], [])

    def test_answer_without_citations_is_marked_missing(self):
        response, _ = self.ask("What is VACUUM?", "VACUUM reclaims space.")
        self.assertEqual(response.status_code, 200)
        result = response.get_json()
        self.assertEqual(result["status"], "answered")
        self.assertEqual(result["citations"]["status"], "missing")
        self.assertEqual(result["sources"], [])

    def test_rejects_invalid_payloads_before_loading_the_key(self):
        with patch("indexed_app.load_api_key") as load_key:
            for payload in ([], {}, {"question": "  "}, {"question": 1}):
                with self.subTest(payload=payload):
                    response = self.client.post("/api/qa", json=payload)
                    self.assertEqual(response.status_code, 400)
                    self.assertEqual(response.get_json(), {"error": "invalid_question"})
            response = self.client.post("/api/qa", data="{", content_type="application/json")
            self.assertEqual(response.status_code, 400)
        load_key.assert_not_called()

    def test_keyword_search_runs_with_no_gemini_key(self):
        with patch("indexed_app.load_api_key", side_effect=GeminiConfigurationError("missing")) as load_key:
            response = self.client.get("/api/search", query_string={"q": "SQL"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(len(response.get_json()["results"]), 10)
            load_key.assert_not_called()
            response = self.client.post("/api/qa", json={"question": "What is VACUUM?"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {"error": "qa_unavailable"})

    def test_qa_returns_unavailable_without_an_index(self):
        response = create_app().test_client().post("/api/qa", json={"question": "What is VACUUM?"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.get_json(), {"error": "qa_unavailable"})

    def test_provider_failure_returns_a_generic_error(self):
        with (
            patch("indexed_app.load_api_key", return_value="offline-test-key"),
            patch("gemini.requests.post", return_value=Mock(status_code=503)),
        ):
            response = self.client.post("/api/qa", json={"question": "What is VACUUM?"})
        self.assertEqual(response.status_code, 502)
        self.assertEqual(response.get_json(), {"error": "qa_generation_failed"})
