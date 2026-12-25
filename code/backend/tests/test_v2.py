import json
import unittest
from unittest.mock import patch

from experiments.v2 import m2, m3
from experiments.v2.adaptive_memory import select_lesson, validate_update
from experiments.v2.excerpts import selector_for
from indexer import load_search_index
from qa import prepare_question, retrieve_evidence


class ExcerptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.index = load_search_index()

    def test_section_choice_and_unchanged_ranking(self):
        for question, phrase in (
            ("CREATE INDEX 的用途", "CREATE INDEX constructs"),
            ("CREATE INDEX 的 UNIQUE 選項", "check for duplicate values"),
            ("CREATE INDEX 範例", "CREATE UNIQUE INDEX"),
        ):
            with self.subTest(question=question):
                baseline = retrieve_evidence(self.index, question)
                static = prepare_question(self.index, question, "D01", "test",
                                          excerpt_selector=m2.selector_for(question))
                adaptive = prepare_question(self.index, question, "D01", "test",
                                            excerpt_selector=m3.selector_for(question))
                self.assertEqual(static, adaptive)
                self.assertEqual([doc["doc_id"] for doc in baseline], [doc["doc_id"] for doc in static.evidence])
                self.assertLessEqual(len(static.evidence), 5)
                self.assertTrue(all(len(doc["excerpt"].split()) <= 150 for doc in static.evidence))
                self.assertIn(phrase, next(doc["excerpt"] for doc in static.evidence if doc["title"] == "CREATE INDEX"))

    def test_fallback_and_contiguous_limit(self):
        words = "Synopsis Description One. Parameters Two.".split()
        self.assertEqual(selector_for("範例")(self.index, words, set()), " ".join(words))
        self.assertEqual(selector_for("選項")(self.index, words, set()), "Two.")
        self.assertEqual(selector_for("用途")(self.index, words, set()), "One.")
        self.assertEqual(selector_for("用途")(self.index, ["Description", "plain"], set()), "Description plain")
        long_page = ["Synopsis", "Description"] + ["word"] * 170
        self.assertEqual(len(selector_for("用途")(self.index, long_page, set()).split()), 150)

    def test_baseline_mismatch_stops_before_key_access(self):
        run = object.__new__(m3.Experiment)
        run.index = self.index
        run.baseline_dir = m3.REPO_ROOT
        run.llm = m3.select_model(None, None)
        with patch.object(m3, "read_json", return_value={"model": run.llm.model, "method": "m2"}), \
                patch.object(run, "key") as key:
            with self.assertRaises(ValueError):
                run.answer("Q901", "CREATE ROLE", m3.ADAPTATION)
            key.assert_not_called()


class MemoryTests(unittest.TestCase):
    def test_frozen_lessons_are_not_modified_by_matching(self):
        memory = [{"id": "a", "keywords": ["比較"]}, {"id": "b", "keywords": ["範例"]}]
        before = json.dumps(memory)
        self.assertIs(select_lesson("舉例建立一張表", memory), memory[1])
        self.assertIsNone(select_lesson("如何查詢？", memory))
        self.assertEqual(json.dumps(memory), before)

    def test_transfer_and_no_match(self):
        compare = {"id": "a", "keywords": ["比較", "差別"]}
        timing = {"id": "b", "keywords": ["何時執行"]}
        memory = [compare, timing]
        for question, expected in [
            ("兩個方案有何不同？", compare), ("請對照兩個選項", compare),
            ("查詢的執行時機為何？", timing), ("什麼時候執行？", timing),
            ("如何新增一筆資料？", None), ("可以建立幾個物件？", None),
            ("比較兩者的執行時機", compare),
        ]:
            self.assertIs(select_lesson(question, memory), expected)
        self.assertEqual(compare["keywords"], ["比較", "差別"])
        self.assertIsNone(select_lesson("reindex", [{"id": "c", "keywords": ["index"]}]))

    def test_diagnostics_and_safety(self):
        proposal = {"action": "ADD", "keywords": ["比較"], "lesson": "逐項確認雙方主張。"}
        usage = {"total_tokens": 7}
        for value, reason in [
            ("bad", "invalid_json"), ([], "not_object"), ({"action": "ADD"}, "missing_fields"),
            ({"action": "SKIP"}, "model_skip"), ({"action": "EDIT"}, "invalid_action"),
            ({**proposal, "extra": 1}, "extra_fields"), ({**proposal, "keywords": []}, "invalid_keywords"),
            ({**proposal, "lesson": ""}, "invalid_lesson"), ({**proposal, "lesson": "[D09]"}, "unsafe"),
            (proposal, None),
        ]:
            raw = value if isinstance(value, str) else json.dumps(value)
            result = validate_update(raw, usage, "Q901", [])
            self.assertEqual(result["reason"], reason)
            self.assertEqual(result["usage"], usage)
            self.assertEqual(result["decision"], "SKIP" if reason else "PENDING")
        self.assertEqual(validate_update(json.dumps(proposal), usage, "Q902", [result["entry"]])["reason"],
                         "duplicate")
        self.assertEqual(validate_update(json.dumps(proposal), usage, "Q903", [result["entry"]] * 3)["reason"],
                         "capacity")
