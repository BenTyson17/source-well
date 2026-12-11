# Sourcewell retrieval and QA evaluation

Run from the project root after installing dependencies:

```powershell
.\.venv\Scripts\python.exe evaluation/run_evaluation.py
```

The script evaluates:

1. **Northstar retrieval Recall@4** (`evaluation/questions.json`): 18 answerable paraphrased questions comparing BM25-only ranking with reciprocal-rank fusion of BM25 and local BGE-small cosine similarity, plus 4 unsupported questions for abstention review.
2. **Extractive QA & abstention (no-key mode)**: end-to-end sentence extraction and abstention across both `sample-northstar-handbook.pdf` (18 answerable + 4 unsupported) and `sample-lakeside-community-center-guide.pdf` (12 answerable + 4 unsupported).

Results are written to `evaluation/results.json`.

## Recorded result

- **Northstar retrieval Recall@4:** BM25 `18/18 (1.00)` and Hybrid `18/18 (1.00)`.
- **Northstar PDF extractive QA:** `18/18` answerable accuracy, `4/4` unsupported abstention.
- **Lakeside PDF extractive QA:** `12/12` answerable accuracy, `4/4` unsupported abstention.

Treat this as a reproducible baseline on the included sample documents rather than a general benchmark across arbitrary multi-document corpora.
