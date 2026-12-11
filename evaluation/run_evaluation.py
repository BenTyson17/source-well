"""Compare baseline BM25 ranking with hybrid retrieval and score no-key extractive QA."""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.services.documents import build_chunks, extract_text
from app.services.embeddings import EmbeddingService
from app.services.generation import extractive_answer
from app.services.retrieval import retrieve

LAKESIDE_EVAL = [
    {"id": "lakeside-sat-close", "question": "What time does the center close on Saturdays?", "expected": "4:00 p.m.", "answerable": True},
    {"id": "lakeside-closed-days", "question": "Which days is the center closed?", "expected": "Sundays and Mondays", "answerable": True},
    {"id": "lakeside-reg-open", "question": "When does registration open for a new program?", "expected": "first Monday of the month before the program begins", "answerable": True},
    {"id": "lakeside-confirmed", "question": "How do I know my program place is confirmed?", "expected": "emails a confirmation", "answerable": True},
    {"id": "lakeside-full-refund", "question": "What refund do I get if I cancel three days before the first class?", "expected": "full refund", "answerable": True},
    {"id": "lakeside-credit", "question": "What happens if I cancel between 24 and 48 hours before the first class?", "expected": "credit for a future program", "answerable": True},
    {"id": "lakeside-robotics-age", "question": "What ages can join Junior Robotics Club?", "expected": "ages 10 through 14", "answerable": True},
    {"id": "lakeside-robotics-time", "question": "When does Junior Robotics Club meet?", "expected": "Thursdays from 5:30 p.m. to 7:00 p.m.", "answerable": True},
    {"id": "lakeside-robotics-cap", "question": "How many participants can join the robotics club?", "expected": "12 participants", "answerable": True},
    {"id": "lakeside-open-swim", "question": "When is open swim on Saturdays?", "expected": "10:00 a.m. to noon", "answerable": True},
    {"id": "lakeside-room-advance", "question": "How far ahead can I book a meeting room?", "expected": "30 calendar days in advance", "answerable": True},
    {"id": "lakeside-accommodation", "question": "How early should I request a program accommodation?", "expected": "48 hours before the visit", "answerable": True},
    {"id": "lakeside-bus-route", "question": "Which bus route stops outside the center?", "expected": None, "answerable": False},
    {"id": "lakeside-cafe-meals", "question": "What meals are served at the center cafe?", "expected": None, "answerable": False},
    {"id": "lakeside-pool-fee", "question": "Is there a late fee for returning pool equipment?", "expected": None, "answerable": False},
    {"id": "lakeside-west-lot", "question": "How many parking spaces are in the west lot?", "expected": None, "answerable": False},
]


def evaluate_extractive(library: list[dict], items: list[dict], emb: EmbeddingService) -> dict:
    answerable = [item for item in items if item["answerable"]]
    unsupported = [item for item in items if not item["answerable"]]
    ans_hits = 0
    ans_misses = []
    abs_hits = 0
    abs_misses = []

    for item in answerable:
        matches = retrieve(item["question"], library, embedding_service=emb, use_semantic=True)
        sources = [{"number": i + 1, "name": m["name"], "passage": m["number"], "text": m["text"]} for i, m in enumerate(matches)]
        answer, answered = extractive_answer(item["question"], sources)
        expected = item.get("expected_phrase") or item.get("expected")
        ok = answered and expected.casefold() in answer.casefold()
        ans_hits += int(ok)
        if not ok:
            ans_misses.append(item["id"])

    for item in unsupported:
        matches = retrieve(item["question"], library, embedding_service=emb, use_semantic=True)
        sources = [{"number": i + 1, "name": m["name"], "passage": m["number"], "text": m["text"]} for i, m in enumerate(matches)]
        _, answered = extractive_answer(item["question"], sources)
        ok = not answered
        abs_hits += int(ok)
        if not ok:
            abs_misses.append(item["id"])

    return {
        "answerable_accuracy": round(ans_hits / len(answerable), 4),
        "answerable_hits": ans_hits,
        "answerable_total": len(answerable),
        "answerable_misses": ans_misses,
        "abstention_accuracy": round(abs_hits / len(unsupported), 4),
        "abstention_hits": abs_hits,
        "abstention_total": len(unsupported),
        "abstention_misses": abs_misses,
    }


def main() -> None:
    emb = EmbeddingService()
    questions = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8-sig"))
    ns_text = (ROOT / "sample-northstar-handbook.txt").read_text(encoding="utf-8-sig")
    ns_library = [{"id": "sample", "name": "sample-northstar-handbook.txt", "chunks": build_chunks(ns_text, "sample-northstar-handbook.txt", emb)}]
    answerable = [item for item in questions if item["answerable"]]

    results: dict = {
        "dataset": f"{len(questions)} Northstar questions + {len(LAKESIDE_EVAL)} Lakeside questions",
        "answerable": len(answerable),
        "retrieval_k": 4,
        "metrics": {},
    }

    for label, semantic in (("bm25", False), ("hybrid", True)):
        hits = 0
        misses = []
        for item in answerable:
            found = any(
                item["expected_phrase"].casefold() in chunk["text"].casefold()
                for chunk in retrieve(
                    item["question"],
                    ns_library,
                    embedding_service=emb,
                    use_semantic=semantic,
                )
            )
            hits += int(found)
            if not found:
                misses.append(item["id"])
        results["metrics"][label] = {
            "recall_at_4": round(hits / len(answerable), 4),
            "hits": hits,
            "total": len(answerable),
            "misses": misses,
        }

    ls_pdf_bytes = (ROOT / "sample-lakeside-community-center-guide.pdf").read_bytes()
    ls_text = extract_text("sample-lakeside-community-center-guide.pdf", ls_pdf_bytes)
    ls_library = [
        {
            "id": "lakeside",
            "name": "sample-lakeside-community-center-guide.pdf",
            "chunks": build_chunks(ls_text, "sample-lakeside-community-center-guide.pdf", emb),
        }
    ]
    ns_pdf_bytes = (ROOT / "sample-northstar-handbook.pdf").read_bytes()
    ns_pdf_text = extract_text("sample-northstar-handbook.pdf", ns_pdf_bytes)
    ns_pdf_library = [
        {
            "id": "northstar-pdf",
            "name": "sample-northstar-handbook.pdf",
            "chunks": build_chunks(ns_pdf_text, "sample-northstar-handbook.pdf", emb),
        }
    ]

    results["extractive_qa"] = {
        "northstar_pdf": evaluate_extractive(ns_pdf_library, questions, emb),
        "lakeside_pdf": evaluate_extractive(ls_library, LAKESIDE_EVAL, emb),
    }

    results["unsupported_review"] = []
    for item in questions:
        if not item["answerable"]:
            ranked = retrieve(item["question"], ns_library, embedding_service=emb, use_semantic=True)
            results["unsupported_review"].append(
                {
                    "id": item["id"],
                    "top_result_count": len(ranked),
                    "top_score": round(ranked[0]["score"], 6) if ranked else None,
                }
            )

    out = ROOT / "evaluation" / "results.json"
    out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
