"""Offline comparison of fixed-window and section-based excerpts."""

import json
from functools import partial

from experiments.v1.excerpts import select_excerpt
from experiments.v2.excerpts import section_excerpt, selector_for
from gemini import REPO_ROOT
from indexer import load_search_index
from qa import retrieve_evidence


def compare(index, items):
    rows = []
    for item in items:
        question = item["question"]
        selectors = {
            "A": select_excerpt,
            "B": partial(section_excerpt, section="Description"),
            "C": selector_for(question),
        }
        row = {"id": item["id"]}
        for name, selector in selectors.items():
            evidence = retrieve_evidence(index, question, excerpt_selector=selector)
            if len(evidence) > 5 or any(len(doc["excerpt"].split()) > 150 for doc in evidence):
                raise ValueError("Evidence budget exceeded")
            ranks = [(doc["doc_id"], doc["score"]) for doc in evidence]
            if name == "A":
                baseline = ranks
            elif ranks != baseline:
                raise ValueError("Ranking changed")
            row[name] = [
                [doc["doc_id"] for doc in evidence if phrase in doc["excerpt"].casefold()]
                for phrase in item["required"]
            ]
        rows.append(row)
    return rows


if __name__ == "__main__":
    source = REPO_ROOT / "input" / "dev_v2" / "excerpts.json"
    rows = compare(load_search_index(), json.loads(source.read_text(encoding="utf-8")))
    print("ID   A B C   (1=complete, 0=missing, -=no positive reference)")
    for row in rows:
        flags = [str(int(all(row[key]))) if row[key] else "-" for key in "ABC"]
        print(row["id"], *flags, " ", row)
    for name in "ABC":
        print(name, sum(bool(row[name]) and all(row[name]) for row in rows),
              "covered of", sum(bool(row[name]) for row in rows))
