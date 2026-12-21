"""Retrieve bounded evidence and validate document citations for QA experiments."""

import json
import re
from pathlib import Path

from gemini import ANSWER_INSTRUCTION, generate_answer
from search import SearchIndex
from skill_router import route_skill


BACKEND_DIR = Path(__file__).resolve().parent
MAX_DOCUMENTS = 5
EXCERPT_WORD_LIMIT = 150
ABSTENTION_PREFIX = "[INSUFFICIENT_EVIDENCE]"
CITATION_ID = r"[Dd]-?[0-9]+"
CITATION_PATTERN = re.compile(rf"\[\s*({CITATION_ID}(?:\s*[,，]\s*{CITATION_ID})*)\s*\]")


def load_base_instruction() -> str:
    context = (BACKEND_DIR / "context.md").read_text(encoding="utf-8")
    return f"{ANSWER_INSTRUCTION}\n\n{context.rstrip()}"


def answer_question(
    index: SearchIndex, question: str, question_id: str, base_instruction: str, api_key: str
) -> dict:
    evidence = retrieve_evidence(index, question)
    skill_id, instruction, evidence_json = build_context(
        question, question_id, evidence, base_instruction
    )
    answer, usage = generate_answer(
        question, api_key, system_instruction=instruction, evidence_json=evidence_json
    )
    return {
        "respond": answer,
        "usage": usage,
        "skill_id": skill_id,
        "retrieved_documents": evidence,
        "abstained": answer.lstrip().startswith(ABSTENTION_PREFIX),
        "citations": validate_citations(answer, evidence),
    }


def retrieve_evidence(index: SearchIndex, question: str) -> list[dict]:
    _, hits = index.search(question, top_k=MAX_DOCUMENTS)
    query_terms = set(index.tokenize(question)).intersection(index.idf)
    evidence = []
    for hit in hits:
        words = index.documents[hit["doc_id"]]["text"].split()
        start = 0
        if len(words) > EXCERPT_WORD_LIMIT:
            matched_terms = [query_terms.intersection(index.tokenize(word)) for word in words]
            start = max(
                range(len(words) - EXCERPT_WORD_LIMIT + 1),
                key=lambda offset: len(
                    set().union(*matched_terms[offset:offset + EXCERPT_WORD_LIMIT])
                ),
            )
        evidence.append({
            "doc_id": hit["doc_id"],
            "title": hit["title"],
            "url": hit["url"],
            "score": hit["score"],
            "excerpt": " ".join(words[start:start + EXCERPT_WORD_LIMIT]),
        })
    return evidence


def citation_label(doc_id: int) -> str:
    return f"D{doc_id:02d}"


def build_context(
    question: str, question_id: str, evidence: list[dict], base_instruction: str
) -> tuple[str | None, str, str]:
    skill_id = route_skill(question) if evidence else None
    instruction = f"{base_instruction}\n題號：{question_id}"
    if skill_id is not None:
        skill_path = BACKEND_DIR / "skills" / skill_id / "SKILL.md"
        instruction += f"\n\n{skill_path.read_text(encoding='utf-8').rstrip()}"
    model_evidence = [
        {
            "citation_id": citation_label(document["doc_id"]),
            "title": document["title"],
            "url": document["url"],
            "excerpt": document["excerpt"],
        }
        for document in evidence
    ]
    return skill_id, instruction, json.dumps(model_evidence, ensure_ascii=False)


def validate_citations(respond: str, evidence: list[dict]) -> dict:
    allowed_ids = {citation_label(document["doc_id"]): document["doc_id"] for document in evidence}
    labels = dict.fromkeys(
        label.strip()
        for group in CITATION_PATTERN.findall(respond)
        for label in re.split(r"[,，]", group)
    )
    doc_ids = []
    invalid_ids = []
    for label in labels:
        if label in allowed_ids:
            doc_ids.append(allowed_ids[label])
        else:
            invalid_ids.append(f"[{label}]")

    if invalid_ids:
        status = "invalid"
    elif doc_ids:
        status = "valid"
    elif respond.lstrip().startswith(ABSTENTION_PREFIX):
        status = "not_applicable"
    else:
        status = "missing"
    return {"status": status, "doc_ids": doc_ids, "invalid_ids": invalid_ids}
