from flask import Flask, request

from gemini import GeminiConfigurationError, GenerationError
from qa import ABSTENTION_PREFIX, citation_label


def create_app(search=None, *, ask=None):
    app = Flask(__name__)

    @app.get("/api/health")
    def health():
        return {"status": "ok"}

    @app.get("/api/search")
    def search_route():
        query = request.args.get("q", "").strip()
        if not query:
            return {"error": "invalid_query"}, 400
        if search is None:
            return {"error": "search_unavailable"}, 503

        indexed_count, hits = search(query, 10)
        results = [
            {field: hit[field] for field in ("title", "url", "snippet", "score")}
            for hit in hits
        ]
        return {"indexed_count": indexed_count, "results": results}

    @app.post("/api/qa")
    def qa_route():
        payload = request.get_json(silent=True)
        question = payload.get("question") if isinstance(payload, dict) else None
        if not isinstance(question, str) or not question.strip():
            return {"error": "invalid_question"}, 400
        if ask is None:
            return {"error": "qa_unavailable"}, 503

        try:
            result = ask(question)
        except (GeminiConfigurationError, OSError):
            return {"error": "qa_unavailable"}, 503
        except GenerationError:
            return {"error": "qa_generation_failed"}, 502

        evidence = {document["doc_id"]: document for document in result["retrieved_documents"]}
        citations = result["citations"]
        sources = [
            {
                "citation_id": citation_label(doc_id),
                "title": evidence[doc_id]["title"],
                "url": evidence[doc_id]["url"],
            }
            for doc_id in citations["doc_ids"]
        ]

        answer = result["respond"]
        status = "answered"
        if not evidence:
            status = "no_match"
            answer = None
        elif result["abstained"]:
            status = "insufficient_evidence"
            answer = answer.lstrip().removeprefix(ABSTENTION_PREFIX).strip()

        return {
            "status": status,
            "answer": answer,
            "skill_id": result["skill_id"],
            "citations": citations,
            "sources": sources,
        }

    return app


app = create_app()
