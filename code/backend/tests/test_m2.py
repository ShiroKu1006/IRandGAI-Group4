import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import Mock, mock_open, patch

from experiments.v1 import m1, m2
from gemini import ANSWER_INSTRUCTION, MODEL
from indexer import load_search_index
from qa import retrieve_evidence, validate_citations
from test_llm import OPENAI_MODEL, OPENAI_USAGE, openai_response


VACUUM_QUESTION = "What space does VACUUM reclaim from dead tuples?"
COMPARISON_QUESTION = "Compare CREATE VIEW and CREATE MATERIALIZED VIEW."
NO_MATCH_QUESTION = "zzqvnmxxunknownterm"
VACUUM_ANSWER = "VACUUM reclaims space occupied by dead tuples. [D08]"


def response_with_answer(answer):
    response = Mock(status_code=200)
    response.json.return_value = {
        "candidates": [{"finishReason": "STOP", "content": {"parts": [{"text": answer}]}}],
        "usageMetadata": {"promptTokenCount": 100, "candidatesTokenCount": 20, "totalTokenCount": 120},
    }
    return response


class CitationTests(unittest.TestCase):
    def test_accepts_retrieved_ids_in_first_citation_order(self):
        self.assertEqual(
            validate_citations("[D103] [D08] [D103]", [{"doc_id": 8}, {"doc_id": 103}]),
            {"status": "valid", "doc_ids": [103, 8], "invalid_ids": []},
        )

    def test_accepts_grouped_citations_and_validates_each_member(self):
        evidence = [{"doc_id": 8}, {"doc_id": 219}]
        self.assertEqual(
            validate_citations("VACUUM reclaims storage. [D08, D219]", evidence),
            {"status": "valid", "doc_ids": [8, 219], "invalid_ids": []},
        )
        self.assertEqual(
            validate_citations("[D219，D999, D08] [D219, D999]", evidence),
            {"status": "invalid", "doc_ids": [219, 8], "invalid_ids": ["[D999]"]},
        )

    def test_marks_unavailable_ids_even_when_a_valid_citation_is_present(self):
        self.assertEqual(
            validate_citations("[D999999] [D53] [D08] [D8] [D53]", [{"doc_id": 8}]),
            {"status": "invalid", "doc_ids": [8], "invalid_ids": ["[D999999]", "[D53]", "[D8]"]},
        )

    def test_missing_citations_and_abstention_are_distinct(self):
        self.assertEqual(validate_citations("An answer.", [])['status'], "missing")
        self.assertEqual(
            validate_citations("[INSUFFICIENT_EVIDENCE] No documents.", [])['status'],
            "not_applicable",
        )
        self.assertEqual(
            validate_citations("[INSUFFICIENT_EVIDENCE] No documents. [D08]", [])['status'],
            "invalid",
        )


class RetrievalTests(unittest.TestCase):
    def test_experiment_selector_does_not_change_web_default(self):
        index = load_search_index()
        custom = retrieve_evidence(index, VACUUM_QUESTION, excerpt_selector=lambda *_: "custom")
        default = retrieve_evidence(index, VACUUM_QUESTION)
        self.assertTrue(custom)
        self.assertEqual([row["doc_id"] for row in custom], [row["doc_id"] for row in default])
        self.assertTrue(all(row["excerpt"] == "custom" for row in custom))
        self.assertTrue(all(row["excerpt"] != "custom" for row in default))

    def test_preserves_rank_and_extracts_evidence_from_full_text(self):
        index = load_search_index()
        _, hits = index.search(VACUUM_QUESTION, top_k=5)
        evidence = retrieve_evidence(index, VACUUM_QUESTION)
        self.assertEqual(len(evidence), 5)
        self.assertEqual(
            [(item["doc_id"], item["score"]) for item in evidence],
            [(hit["doc_id"], hit["score"]) for hit in hits],
        )
        for item in evidence:
            self.assertLessEqual(len(item["excerpt"].split()), 150)
            self.assertIn(item["excerpt"], " ".join(index.documents[item["doc_id"]]["text"].split()))
        vacuum = next(item for item in evidence if item["doc_id"] == 8)
        self.assertIn("VACUUM reclaims storage occupied by dead tuples", vacuum["excerpt"])


class BatchTests(unittest.TestCase):
    def run_batch(self, questions, responses, *, existing_ids=(), args=("--batch",)):
        output = mock_open()
        output_paths = []
        real_open = Path.open
        real_exists = Path.exists
        existing_names = {f"{MODEL}_m2_{question_id}.json" for question_id in existing_ids}

        def open_path(path, mode="r", **kwargs):
            if mode in ("x", "a"):
                output_paths.append((path.name, mode))
                return output(path, mode, **kwargs)
            return real_open(path, mode, **kwargs)

        with (
            patch.object(m2, "load_questions", return_value=questions),
            patch.object(m2, "load_api_key", return_value="offline-test-key") as load_key,
            patch("gemini.requests.post", side_effect=responses) as request,
            patch.object(Path, "exists", lambda path: path.name in existing_names or real_exists(path)),
            patch.object(Path, "mkdir"),
            patch.object(Path, "open", open_path),
            redirect_stdout(StringIO()),
            redirect_stderr(StringIO()),
        ):
            status = m2.main(list(args))

        results = [json.loads(call.args[0]) for call in output().write.call_args_list]
        payloads = [call.kwargs["json"] for call in request.call_args_list]
        return status, output_paths, results, payloads, load_key.call_count

    def test_batch_records_answer_citations_skills_and_no_match(self):
        questions = {"Q101": VACUUM_QUESTION, "Q102": COMPARISON_QUESTION, "Q103": NO_MATCH_QUESTION}
        answers = [VACUUM_ANSWER, "Unsupported comparison. [D999999]", "[INSUFFICIENT_EVIDENCE] No evidence."]
        status, paths, results, payloads, key_reads = self.run_batch(
            questions, [response_with_answer(answer) for answer in answers]
        )
        self.assertEqual(status, 0)
        self.assertEqual(key_reads, 1)
        self.assertEqual(paths, [(f"{MODEL}_m2_{question_id}.json", "x") for question_id in questions])
        self.assertEqual([result["question_id"] for result in results], list(questions))
        self.assertEqual([result["respond"] for result in results], answers)
        expected_skills = ["evidence-based-answering", "evidence-based-comparison", None]
        self.assertEqual([result["skill_id"] for result in results], expected_skills)
        self.assertEqual(results[0]["citations"], {"status": "valid", "doc_ids": [8], "invalid_ids": []})
        self.assertEqual(results[1]["citations"]["status"], "invalid")
        self.assertEqual(results[1]["citations"]["invalid_ids"], ["[D999999]"])
        self.assertEqual(results[2]["citations"]["status"], "not_applicable")
        self.assertTrue(results[2]["abstained"])
        self.assertEqual(results[2]["retrieved_documents"], [])

        self.assertEqual(len(payloads), len(questions))
        for result, body, question in zip(results, payloads, questions.values(), strict=True):
            self.assertEqual(result["model"], MODEL)
            self.assertEqual(result["provider"], "gemini")
            self.assertEqual(result["method"], "m2")
            self.assertEqual(result["index_snapshot"], "index-pg18.json")
            self.assertEqual(result["score"], -1)
            self.assertIsNone(result["grounded"])
            self.assertEqual(result["usage"], {"input_tokens": 100, "output_tokens": 20, "total_tokens": 120})
            user_parts = body["contents"][0]["parts"]
            self.assertEqual(user_parts[0]["text"], question)
            sent_evidence = json.loads(user_parts[1]["text"])
            saved_evidence = result["retrieved_documents"]
            self.assertEqual(len(sent_evidence), len(saved_evidence))
            for sent, saved in zip(sent_evidence, saved_evidence, strict=True):
                self.assertEqual(sent["citation_id"], f"D{saved['doc_id']:02d}")
                for field in ("title", "url", "excerpt"):
                    self.assertEqual(sent[field], saved[field])
            instruction = body["systemInstruction"]["parts"][0]["text"]
            self.assertTrue(instruction.startswith(ANSWER_INSTRUCTION))
            for skill in expected_skills[:2]:
                self.assertEqual(f"# {skill}\n" in instruction, skill == result["skill_id"])

    def test_batch_stops_logs_failure_and_resumes_from_missing_result(self):
        questions = {"Q101": VACUUM_QUESTION, "Q102": COMPARISON_QUESTION, "Q103": NO_MATCH_QUESTION}
        status, paths, results, payloads, _ = self.run_batch(
            questions, [response_with_answer(VACUUM_ANSWER), Mock(status_code=503)]
        )
        self.assertEqual(status, 1)
        self.assertEqual(len(payloads), 2)
        self.assertEqual(paths, [(f"{MODEL}_m2_Q101.json", "x"), ("failures.jsonl", "a")])
        self.assertEqual(results[0]["question_id"], "Q101")
        self.assertEqual(results[1]["question_id"], "Q102")
        self.assertEqual(results[1]["error_type"], "HTTP_503")

        status, _, results, payloads, _ = self.run_batch(
            questions, [response_with_answer(VACUUM_ANSWER), response_with_answer("No result.")],
            existing_ids=("Q101",),
        )
        self.assertEqual(status, 0)
        self.assertEqual(len(payloads), 2)
        self.assertEqual([result["question_id"] for result in results], ["Q102", "Q103"])

    def test_single_question_skips_existing_result_before_loading_key(self):
        status, paths, _, payloads, key_reads = self.run_batch(
            {"Q101": VACUUM_QUESTION}, [], existing_ids=("Q101",), args=("--question-id", "Q101")
        )
        self.assertEqual((status, paths, payloads, key_reads), (1, [], [], 0))

    def test_m1_still_sends_only_original_question_and_common_instruction(self):
        with patch("gemini.requests.post", return_value=response_with_answer("An answer.")) as request:
            m1.generate_answer(VACUUM_QUESTION, "offline-test-key")
        self.assertEqual(request.call_args.kwargs["json"], {
            "contents": [{"role": "user", "parts": [{"text": VACUUM_QUESTION}]}],
            "systemInstruction": {"parts": [{"text": ANSWER_INSTRUCTION}]},
        })

    def test_openai_batch_preserves_evidence_and_citation_checks(self):
        status, paths, results, payloads, key_reads = self.run_batch(
            {"Q101": VACUUM_QUESTION}, [openai_response(VACUUM_ANSWER)],
            args=("--batch", "--provider", "openai", "--model", OPENAI_MODEL),
        )
        self.assertEqual((status, key_reads), (0, 1))
        self.assertEqual(paths, [(f"{OPENAI_MODEL}_m2_Q101.json", "x")])
        result, = results
        body, = payloads
        self.assertEqual((result["provider"], result["model"], result["usage"]), ("openai", OPENAI_MODEL, OPENAI_USAGE))
        self.assertEqual(result["citations"], {"status": "valid", "doc_ids": [8], "invalid_ids": []})
        question, evidence = body["input"][0]["content"]
        self.assertEqual(question["text"], VACUUM_QUESTION)
        self.assertEqual([doc["excerpt"] for doc in json.loads(evidence["text"])],
                         [doc["excerpt"] for doc in result["retrieved_documents"]])
