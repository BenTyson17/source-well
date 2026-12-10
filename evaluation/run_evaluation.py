"""Compare baseline BM25 ranking with the hybrid ranker on the sample handbook."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.main import build_chunks, retrieve

questions = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8-sig"))
text = (ROOT / "sample-northstar-handbook.txt").read_text(encoding="utf-8-sig")
library = [{"id": "sample", "name": "sample-northstar-handbook.txt", "chunks": build_chunks(text, "sample-northstar-handbook.txt")}]
answerable = [item for item in questions if item["answerable"]]
results = {"dataset": str(len(questions)) + " questions", "answerable": len(answerable), "retrieval_k": 4, "metrics": {}}

for label, semantic in (("bm25", False), ("hybrid", True)):
    hits = 0
    misses = []
    for item in answerable:
        found = any(item["expected_phrase"].casefold() in chunk["text"].casefold() for chunk in retrieve(item["question"], library, use_semantic=semantic))
        hits += int(found)
        if not found:
            misses.append(item["id"])
    results["metrics"][label] = {"recall_at_4": round(hits / len(answerable), 4), "hits": hits, "total": len(answerable), "misses": misses}

# Unsupported examples are reported for human abstention review; they are not scored automatically.
results["unsupported_review"] = []
for item in questions:
    if not item["answerable"]:
        ranked = retrieve(item["question"], library, use_semantic=True)
        results["unsupported_review"].append({"id": item["id"], "top_result_count": len(ranked), "top_score": round(ranked[0]["score"], 6) if ranked else None})

out = ROOT / "evaluation" / "results.json"
out.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
print(json.dumps(results, indent=2))
