# Sourcewell - Chat With Your Docs

A compact full-stack document Q&A demo. Upload text, Markdown, or text-based PDFs; the app extracts text, chunks it, combines BM25-style lexical retrieval with local semantic embeddings, and shows the evidence beside the answer. With an OpenAI API key and available API credits, the Responses API synthesizes an answer and is prompted to cite its sources. Without a key, the app selects a relevant sentence from retrieved evidence and cites it locally, with no API usage.

## Run locally

Requirements: Python 3.12+ and PowerShell on Windows.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API docs are at http://127.0.0.1:8000/docs. Stop the server with `Ctrl+C`. Using the environment's Python executable avoids PowerShell activation policy issues.

For generated answers, set the key in the same PowerShell terminal before starting the server:

```powershell
$env:OPENAI_API_KEY = "your-key"
$env:OPENAI_MODEL = "gpt-6.2-astra"
```

Never commit the key. On a hosted service, add it in the host's secret/environment-variable settings.

## Architecture

```mermaid
flowchart LR
  U[Browser UI] -->|multipart upload / JSON question| F[FastAPI]
  F --> P[PDF or UTF-8 text extraction]
  P --> C[Overlapping text chunks]
  C --> R[BM25 + local BGE embeddings]
  R --> X[Reciprocal-rank fusion]
  X -->|top 4 passages| L[OpenAI Responses API, optional]
  L --> A[Answer with passage citations]
  X -->|no API key| E[Extractive sentence with citation]
  A --> U
  E --> U
```

## Implementation choices

- **Framework:** FastAPI, for a small typed API, request validation, and built-in OpenAPI docs.
- **Files:** `pypdf` extracts text from ordinary PDFs; UTF-8 `.txt` and Markdown are also accepted. Scanned/image PDFs need OCR and are rejected with an explanation.
- **Chunking:** About 1,100 characters with 160 characters of overlap, adjusting to nearby sentence or paragraph boundaries.
- **Retrieval:** BM25-style lexical ranking is fused with cosine similarity from FastEmbed's `BAAI/bge-small-en-v1.5` model using reciprocal-rank fusion. Embeddings run locally on CPU through ONNX; the model downloads on the first document upload. The small session library keeps vectors in memory, so no vector database or hosted embedding API is needed. If model download or inference fails, the app logs the issue and falls back to lexical ranking.
- **Generation:** Optional OpenAI Responses API call with the top four unique passages. The prompt requests one concise sentence on a single line, treats passage text as untrusted, asks the model to use only the supplied context, requests `[n]` citations, and tells it to abstain if evidence is insufficient. Output whitespace is collapsed so the answer remains one line. With no API key, a lightweight extractive fallback selects a sentence with query-term overlap and cites its source. The excerpts remain visible so a reviewer can check the support.
- **Orchestration/vector database:** None in this version. The pipeline is short and explicit; a vector database should be introduced when persistence or scale requires it.
- **Session/data:** A random HTTP-only browser cookie separates in-memory libraries between browser sessions. Files are not written to disk, and all libraries disappear on process restart. This is a demo isolation mechanism, not user authentication.
- **Conversation history:** Up to 20 question-and-answer turns are retained per browser session while the server runs, restored after a page refresh, and available to resolve short follow-up questions. Use **Clear history** to remove the current session's conversation. History is in memory and clears on server restart.

## Quality checks and limitations

Run `.\\.venv\\Scripts\\python.exe evaluation/run_evaluation.py` to compare BM25-only and hybrid Recall@4 on the 18 labeled answerable questions in `evaluation/questions.json`; the same set includes four unsupported prompts for manual abstention review. The measured output is recorded in `evaluation/results.json`. Recall@4 only checks whether a chunk contains the expected evidence phrase. It does not measure answer correctness, citation faithfulness, or whether unsupported prompts are safely declined. Review those behaviors in the app, and add more documents and independently labeled examples before drawing broad conclusions.

This version has no OCR, durable storage, account login, rate limiting, automated test suite, answer-generation evaluation, or operational telemetry. First upload requires network access once to download the embedding model; inference is local afterward. A public demo with an API key can incur model usage. Use fictional/sample documents, set provider-side usage limits, and do not upload sensitive files. The API key stays server-side.

## Productionization

Before a real deployment: implement real authentication and authorization, signed/rotating session cookies, per-user storage and deletion, malware and file-content checks, rate limits, and request-size/page limits. Move documents to private object storage and metadata/chunks to a managed database; add a background ingestion queue for larger libraries. Add a curated retrieval/answer evaluation set, citation validation, structured logs, latency/error/cost metrics, backups, secret rotation, and deployment CI. OCR, multi-instance scaling, and data-retention controls should follow actual user needs.

## Deploy to Render

1. Push this folder as the root of a GitHub repository.
2. Create a Render **Web Service** connected to that repo.
3. Set build command to `pip install -r requirements-lock.txt`.
4. Set start command to `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Add `ENVIRONMENT=production`, `OPENAI_API_KEY`, and optionally `OPENAI_MODEL` in Render's environment settings, then deploy.

The demo stores documents in process memory. A restart or scale-out loses the library; do not present this as durable storage.

## AI-assisted development

I used Codex to scaffold the application and help build the retrieval and answer flow. I asked for answers to stay to one concise sentence so employees can scan them easily. When I found that an API key did not provide free usage credits, I kept the demo usable without paid calls by adding a cited extractive fallback. I reviewed the code path and README and kept the retrieved excerpts visible so an answer can be checked against its source. The main trade-off is that lexical retrieval and sentence overlap are simple and inexpensive, but can miss paraphrases or choose an incomplete sentence. Before using this with real policies, I would test it against a labeled set of employee questions and have a human review unsupported or ambiguous answers.

For a walkthrough, see [the demo talk track](docs/DEMO_WALKTHROUGH.md). I would explain the BM25 plus embedding retrieval trade-off, how the prompt limits generated answers to supplied passages, why citations open the evidence, and what authentication, storage, evaluation, and monitoring would need to change before production.

## Demo data

Use `sample-northstar-handbook.pdf` or the matching `.txt` file. Both contain fictional policies. Example question: “Which days are the team's in-office collaboration days?”

## Screenshot

![Sourcewell upload screen](screenshots/home.jpg)

The screenshot above shows the upload screen. For a complete submission, add a second screenshot in this folder showing a question answered with a citation.

`requirements-lock.txt` records the exact dependency versions installed for this build. Use it for deployment and repeatable setup.
