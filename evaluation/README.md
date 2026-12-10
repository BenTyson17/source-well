# Sourcewell retrieval evaluation

Run from the project root after installing `requirements-lock.txt`:

```powershell
.\.venv\Scripts\python.exe evaluation/run_evaluation.py
```

The labeled set contains 22 paraphrased questions over the fictional Northstar handbook: 18 answerable questions with a supporting passage phrase, plus 4 unsupported questions reserved for human abstention review. Recall@4 measures whether a passage containing the labeled evidence appears among the four retrieved chunks. The offline script compares BM25-only ranking with reciprocal-rank fusion of BM25 and local BGE-small cosine ranking; it does not require a running ChromaDB instance. The application itself uses ChromaDB for persistent semantic search. The script writes `results.json`.

Unsupported question results are not automatically judged as correct abstentions. Review them in the app: this baseline retrieval ranker always returns related passages when it finds a match, so a confidence threshold and labeled abstention evaluation are sensible next steps.

## Recorded result

On the included sample handbook, BM25 and hybrid retrieval each achieved **18/18 Recall@4 (1.00)**. This small, single-document set contains many direct policy paraphrases and does not demonstrate a hybrid improvement. All four unsupported prompts returned four passages, so the current retriever does not reliably abstain. Treat these as a reproducible demo baseline, not a general quality claim.

