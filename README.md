# Sourcewell - Chat With Your Docs

A compact full-stack document Q&A demo. Upload text, Markdown, or text-based PDFs; the app extracts text, chunks it, combines BM25-style lexical retrieval with local semantic embeddings persisted in ChromaDB, and shows evidence beside the answer. With an OpenAI API key and available API credits, the Responses API synthesizes an answer and is prompted to cite its sources. Without a key, the app selects a relevant sentence from retrieved evidence and cites it locally, with no API usage.

## Run locally

Requirements: Python 3.12+ and PowerShell on Windows.

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000. API docs are at http://127.0.0.1:8000/docs. Stop the server with `Ctrl+C`. Using the environment's Python executable avoids PowerShell activation policy issues.

Document chunks and vectors persist locally in `data/chroma/` through ChromaDB. Up to 20 chat turns per browser session persist in a local SQLite file at `CHAT_HISTORY_PATH` (default: `CHROMA_PATH/chat_history.sqlite3`) and survive app restarts. Abandoned history rows older than 30 days are removed during a later save. Both stores are local and unencrypted; the Chroma directory is ignored by Git, so back up the volume if you need the data. The project uses local ChromaDB and SQLite, so neither requires a hosted database fee.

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
  F --> H[Per-session chat history in local SQLite]
  H --> F
  F --> P[PDF or UTF-8 text extraction]
  P --> C[Overlapping text chunks]
  C --> R[BM25 lexical ranking]
  C --> V[ChromaDB persistent collection with local BGE vectors]
  R --> X[Reciprocal-rank fusion]
  V --> X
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
- **Retrieval:** BM25-style lexical ranking is fused with ChromaDB cosine search using reciprocal-rank fusion. FastEmbed's `BAAI/bge-small-en-v1.5` model generates vectors locally on CPU through ONNX; its files download on first use. ChromaDB's `PersistentClient` stores chunk text, vectors, and source metadata under `data/chroma/`. Session identifiers are SHA-256 hashed before they are written as metadata, and retrieval filters by that session key. The browser session cookie lasts 30 days so a user can return to the same local library after restarting the app. If embedding or Chroma storage fails, upload returns a clear service error rather than claiming an unpersisted document was saved.
- **Generation:** Optional OpenAI Responses API call with the top four unique passages. The prompt requests one concise sentence on a single line, treats passage text as untrusted, asks the model to use only the supplied context, requests `[n]` citations, and tells it to abstain if evidence is insufficient. Generated answers are shown only when they include citation markers that map to retrieved passages; missing or unknown markers produce a verification message and retain the source excerpts. This checks citation IDs, not whether a cited passage semantically supports each claim. With no API key, a lightweight extractive fallback selects a sentence with query-term overlap and cites its source.
- **Orchestration/vector database:** None in this version. The pipeline is short and explicit; a vector database should be introduced when persistence or scale requires it.
- **Session/data:** A random HTTP-only browser cookie scopes each browser's Chroma records and SQLite conversation history. The cookie value is SHA-256 hashed before it is stored in either database. This is demo isolation, not user authentication. Chroma chunks/vectors and chat turns (including source excerpts) are stored locally and are not encrypted, so use fictional/sample files and protect the storage directory.
- **Conversation history:** Up to 20 question-and-answer turns per browser session are saved in SQLite, restored after page refreshes and app restarts, and available to resolve short follow-up questions. Use **Clear history** to remove the current session's conversation. `CHAT_HISTORY_PATH` can move the SQLite file; by default it lives beside Chroma data.

### Options considered

| Area | Options considered | Choice in this prototype and reason |
|---|---|---|
| Answer LLM | Hosted OpenAI Responses API; no-key extractive answer | The selected generator is the OpenAI Responses API, using OPENAI_MODEL (default gpt-6.2-astra); the local extractive fallback keeps the demo usable without API credentials or usage charges. No multi-provider or model bake-off was performed. |
| Embeddings | Hosted embedding API; local sentence-transformer/ONNX model | FastEmbed with BAAI/bge-small-en-v1.5 keeps embedding inference local and avoids per-request embedding charges. First use downloads the model. |
| Retrieval store | In-memory vectors; local ChromaDB; PostgreSQL/pgvector; managed vector service | Local persistent ChromaDB adds durable vector search without another hosted service or recurring database fee. Its data stays on one machine and is not shared across instances. AWS production option: managed PostgreSQL with pgvector or a managed vector service after measuring scale and operations needs. |
| Orchestration | LangChain/LlamaIndex; direct Python pipeline | Direct FastAPI functions keep ingestion, ranking, and prompting explicit and easy to inspect at this scale. |

### Prompt, context, guardrails, and quality

- **Context:** Text is chunked at about 1,100 characters with 160 characters of overlap. The ranker returns at most four passages. The prompt includes those passages, the current question, and up to six recent dialogue turns; only the previous question is added to retrieval when a follow-up appears short or referential. Session history is capped at 20 turns.
- **Prompt rules:** The generated-answer prompt requests one concise sentence, asks the model to use document passages for factual claims, asks for [n] citations, and treats both source text and conversation history as untrusted input. A post-generation check rejects missing or out-of-range citation markers. The check does not establish semantic faithfulness. The extractive fallback also filters out question-like lines copied from a handbook.
- **Implemented input and UI protections:** Uploads are limited to PDF/TXT/Markdown, 8 MB, and 200 PDF pages; scanned PDFs that lack extractable text are rejected. The API validates question length. The browser inserts answer and document text with DOM text nodes or textContent, not HTML interpolation. Session cookies are HTTP-only and SameSite strict.
- **Limits:** The prompt is not a security boundary. Citation validation checks marker IDs only; there is no semantic citation verifier, calibrated confidence threshold, robust unsupported-question abstention, authentication, or rate limiting. Chroma data and SQLite history persist locally but are not encrypted or shared across instances; there is no user account system. The included evaluation found unsupported prompts still retrieved passages; see evaluation/results.json. Do not treat this demo as an authority for real workplace policy.
- **Measured retrieval quality:** The included 22-question sample set contains 18 answerable paraphrases and four unsupported prompts. Both BM25-only and hybrid retrieval achieved 18/18 Recall@4 on this small, single-document set; that result does not show a hybrid lift and does not measure answer faithfulness or abstention.
- **Observability:** Implemented logs report embedding failures and lexical fallback. The app has a health endpoint, but no structured request logs, traces, latency/error/cost metrics, dashboards, or alerts. Those belong in a production deployment.

### Engineering standards followed and skipped

- **Followed:** Direct dependencies and a full lock file are pinned; secrets and local environments are ignored by Git; API request models have length constraints; uploads have byte/page/type limits; browser text is rendered safely; routes return bounded errors; session cookies are HTTP-only; local chat history is persisted; generated citation IDs are checked against retrieved sources; a small labeled retrieval evaluation is checked into the repo.
- **Skipped for this time-boxed demo:** Automated unit/integration tests, formatter/linter/type-check CI, authentication/authorization, durable data migrations, rate limits, malware scanning, semantic citation-faithfulness checks, load testing, structured observability, and a formal threat model. Syntax checks and the retrieval evaluation are not a substitute for a test suite.

## Quality checks and limitations

Run `.\\.venv\\Scripts\\python.exe evaluation/run_evaluation.py` to compare BM25-only and hybrid Recall@4 on the 18 labeled answerable questions in `evaluation/questions.json`; the same set includes four unsupported prompts for manual abstention review. The measured output is recorded in `evaluation/results.json`. Recall@4 only checks whether a chunk contains the expected evidence phrase. It does not measure answer correctness, citation faithfulness, or whether unsupported prompts are safely declined. Review those behaviors in the app, and add more documents and independently labeled examples before drawing broad conclusions.

This version has no OCR, account login, rate limiting, automated test suite, answer-generation evaluation, or operational telemetry. Chroma chunks/vectors and up to 20 conversation turns per session persist on local disk; the data is unencrypted and tied to one instance. First upload requires network access once to download the embedding model; inference is local afterward. A public demo with an API key can incur model usage. Use fictional/sample documents, set provider-side usage limits, and do not upload sensitive files. The API key stays server-side.

## Productionization

Before a real deployment: implement real authentication and authorization, signed/rotating session cookies, per-user storage and deletion, malware and file-content checks, rate limits, and request-size/page limits. Back up local Chroma and SQLite data or migrate to managed, shared stores; move originals to private object storage and add a background ingestion queue for larger libraries. Add a curated retrieval/answer evaluation set, semantic citation validation, structured logs, latency/error/cost metrics, backups, secret rotation, and deployment CI. OCR, multi-instance scaling, and data-retention controls should follow actual user needs.

For the assignment demo, Sourcewell was deployed temporarily to a single Amazon Linux 2023 EC2 instance using Docker. The repository was cloned manually on the instance, the image was built there, and a named Docker volume persisted ChromaDB data on that instance. The security group allowed TCP port 8000 from the demo operator’s IP, and the app was served over HTTP on the instance’s public IPv4 address. This was a small, single-instance demonstration, not a production deployment; it had no TLS/domain, user authentication, managed database, or automated GitHub-to-AWS deployment. See [AWS deployment notes and reproduction steps](docs/AWS_DEPLOYMENT.md).

## Optional hosted demo (Render)

1. Push this folder as the root of a GitHub repository.
2. Create a Render **Web Service** connected to that repo.
3. Set build command to `pip install -r requirements-lock.txt`.
4. Set start command to `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
5. Add `ENVIRONMENT=production`, `OPENAI_API_KEY`, and optionally `OPENAI_MODEL` in Render's environment settings, then deploy.

The demo persists vectors, chunk text, and SQLite chat history on local disk. On Render, attach a persistent disk and set `CHROMA_PATH` to its mount location (the default history path is inside that directory); without a persistent disk, redeploys may lose this data. A single local Chroma database is not shared between multiple app instances.

## AI-assisted development and reflection draft

Codex was used as a coding assistant to scaffold and revise the app, add retrieval and UI features, and draft documentation. The design goal was to keep answers short and source-backed. When API usage was unavailable, the app kept a no-key extractive path. The evaluation also exposed that unsupported questions can still retrieve unrelated evidence; that is a limitation to explain, not a solved problem.

The assignment asks for the author's own thoughts. **Review and personalize [the reflection draft](docs/PERSONAL_REFLECTION.md) before submitting.** It is grounded in this project's actual decisions and review, but you should change anything that does not match your own perspective.

## Potential next steps with more time

The highest-value engineering follow-ups are improving unsupported-question handling, semantically validating that each citation supports its answer, and expanding the evaluation set across multiple documents with human review. Automated API/UI tests, durable per-user storage, real authentication, and operational metrics should come before scaling or using real policy documents. Choose which improvement you would prioritize in your personal reflection.

For a walkthrough, see [the demo talk track](docs/DEMO_WALKTHROUGH.md). It covers the BM25 plus embedding retrieval trade-off, evidence citations, the no-key fallback, and production gaps.

## Demo data

Two fictional sample collections are available: `sample-northstar-handbook.pdf` and `sample-lakeside-community-center-guide.pdf`, each with a matching text file. Use [the Lakeside practice questions](docs/COMMUNITY_CENTER_SAMPLE_QUESTIONS.md) to try answerable and intentionally unsupported questions against the second document.

## Screenshots

![Sourcewell upload screen](screenshots/home.jpg)

![Sourcewell answer with citation](screenshots/answer.png)

The screenshots show the upload screen and an answer with supporting citation. Watch the [Sourcewell demo video](<source-well-demo video.mp4>) in the repository.

`requirements-lock.txt` pins the app packages and the ChromaDB package. Pip resolves ChromaDB's transitive dependencies during installation; regenerate the lock after changing the Python version or dependency set.

