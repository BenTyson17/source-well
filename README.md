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
  F --> H[Per-session chat history, in memory]
  H --> F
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

### Options considered

| Area | Options considered | Choice in this prototype and reason |
|---|---|---|
| Answer LLM | Hosted OpenAI Responses API; no-key extractive answer | The selected generator is the OpenAI Responses API, using OPENAI_MODEL (default gpt-6.2-astra); the local extractive fallback keeps the demo usable without API credentials or usage charges. No multi-provider or model bake-off was performed. |
| Embeddings | Hosted embedding API; local sentence-transformer/ONNX model | FastEmbed with BAAI/bge-small-en-v1.5 keeps embedding inference local and avoids per-request embedding charges. First use downloads the model. |
| Retrieval store | In-memory vectors; PostgreSQL/pgvector; managed vector service | In-memory vectors fit a small single-process demo. They are lost on restart and are not shared between instances. AWS production option: RDS PostgreSQL with pgvector. |
| Orchestration | LangChain/LlamaIndex; direct Python pipeline | Direct FastAPI functions keep ingestion, ranking, and prompting explicit and easy to inspect at this scale. |

### Prompt, context, guardrails, and quality

- **Context:** Text is chunked at about 1,100 characters with 160 characters of overlap. The ranker returns at most four passages. The prompt includes those passages, the current question, and up to six recent dialogue turns; only the previous question is added to retrieval when a follow-up appears short or referential. Session history is capped at 20 turns.
- **Prompt rules:** The generated-answer prompt requests one concise sentence, asks the model to use document passages for factual claims, asks for [n] citations, and treats both source text and conversation history as untrusted input. The extractive fallback also filters out question-like lines copied from a handbook.
- **Implemented input and UI protections:** Uploads are limited to PDF/TXT/Markdown, 8 MB, and 200 PDF pages; scanned PDFs that lack extractable text are rejected. The API validates question length. The browser inserts answer and document text with DOM text nodes or textContent, not HTML interpolation. Session cookies are HTTP-only and SameSite strict.
- **Limits:** The prompt is not a security boundary. There is no citation verifier, calibrated confidence threshold, robust unsupported-question abstention, authentication, rate limiting, or per-user durable storage. The included evaluation found unsupported prompts still retrieved passages; see evaluation/results.json. Do not treat this demo as an authority for real workplace policy.
- **Measured retrieval quality:** The included 22-question sample set contains 18 answerable paraphrases and four unsupported prompts. Both BM25-only and hybrid retrieval achieved 18/18 Recall@4 on this small, single-document set; that result does not show a hybrid lift and does not measure answer faithfulness or abstention.
- **Observability:** Implemented logs report embedding failures and lexical fallback. The app has a health endpoint, but no structured request logs, traces, latency/error/cost metrics, dashboards, or alerts. Those belong in a production deployment.

### Engineering standards followed and skipped

- **Followed:** Direct dependencies and a full lock file are pinned; secrets and local environments are ignored by Git; API request models have length constraints; uploads have byte/page/type limits; browser text is rendered safely; routes return bounded errors; session cookies are HTTP-only; a small labeled retrieval evaluation is checked into the repo.
- **Skipped for this time-boxed demo:** Automated unit/integration tests, formatter/linter/type-check CI, authentication/authorization, durable data migrations, rate limits, malware scanning, citation validation, load testing, structured observability, and a formal threat model. Syntax checks and the retrieval evaluation are not a substitute for a test suite.

## Quality checks and limitations

Run `.\\.venv\\Scripts\\python.exe evaluation/run_evaluation.py` to compare BM25-only and hybrid Recall@4 on the 18 labeled answerable questions in `evaluation/questions.json`; the same set includes four unsupported prompts for manual abstention review. The measured output is recorded in `evaluation/results.json`. Recall@4 only checks whether a chunk contains the expected evidence phrase. It does not measure answer correctness, citation faithfulness, or whether unsupported prompts are safely declined. Review those behaviors in the app, and add more documents and independently labeled examples before drawing broad conclusions.

This version has no OCR, durable storage, account login, rate limiting, automated test suite, answer-generation evaluation, or operational telemetry. First upload requires network access once to download the embedding model; inference is local afterward. A public demo with an API key can incur model usage. Use fictional/sample documents, set provider-side usage limits, and do not upload sensitive files. The API key stays server-side.

## Productionization

Before a real deployment: implement real authentication and authorization, signed/rotating session cookies, per-user storage and deletion, malware and file-content checks, rate limits, and request-size/page limits. Move documents to private object storage and metadata/chunks to a managed database; add a background ingestion queue for larger libraries. Add a curated retrieval/answer evaluation set, citation validation, structured logs, latency/error/cost metrics, backups, secret rotation, and deployment CI. OCR, multi-instance scaling, and data-retention controls should follow actual user needs.

For a concrete hyperscaler design, see [AWS deployment plan](docs/AWS_DEPLOYMENT.md). This is a design proposal; the app has not been deployed to AWS.

## Optional hosted demo (Render)

1. Push this folder as the root of a GitHub repository.
2. Create a Render **Web Service** connected to that repo.
3. Set build command to `pip install -r requirements-lock.txt`.
4. Set start command to `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Add `ENVIRONMENT=production`, `OPENAI_API_KEY`, and optionally `OPENAI_MODEL` in Render's environment settings, then deploy.

The demo stores documents in process memory. A restart or scale-out loses the library; do not present this as durable storage.

## AI-assisted development and reflection draft

Codex was used as a coding assistant to scaffold and revise the app, add retrieval and UI features, and draft documentation. The design goal was to keep answers short and source-backed. When API usage was unavailable, the app kept a no-key extractive path. The evaluation also exposed that unsupported questions can still retrieve unrelated evidence; that is a limitation to explain, not a solved problem.

The assignment asks for the author's own thoughts. **Review and personalize [the reflection draft](docs/PERSONAL_REFLECTION.md) before submitting.** It is grounded in this project's actual decisions and review, but you should change anything that does not match your own perspective.

## Potential next steps with more time

The highest-value engineering follow-ups are improving unsupported-question handling, validating that each citation supports its answer, and expanding the evaluation set across multiple documents with human review. Automated API/UI tests, durable per-user storage, real authentication, and operational metrics should come before scaling or using real policy documents. Choose which improvement you would prioritize in your personal reflection.

For a walkthrough, see [the demo talk track](docs/DEMO_WALKTHROUGH.md). It covers the BM25 plus embedding retrieval trade-off, evidence citations, the no-key fallback, and production gaps.

## Demo data

Two fictional sample collections are available: `sample-northstar-handbook.pdf` and `sample-lakeside-community-center-guide.pdf`, each with a matching text file. Use [the Lakeside practice questions](docs/COMMUNITY_CENTER_SAMPLE_QUESTIONS.md) to try answerable and intentionally unsupported questions against the second document.

## Screenshot

![Sourcewell upload screen](screenshots/home.jpg)

The screenshot above shows the upload screen. **Still required:** run the app, upload the fictional sample handbook, ask a question, and save a genuine screenshot showing the highlighted answer and citation as screenshots/answer.png. Add it below before submitting. A short demo video is optional.

`requirements-lock.txt` records the exact dependency versions installed for this build. Use it for deployment and repeatable setup.
