# Personal reflection

## Why I chose this design

I structured Sourcewell with a React + TypeScript + Vite frontend and a layered FastAPI backend (`config`, `schemas`, `stores`, `services`, `dependencies`, `routers`) so each concern—HTTP routing, session/vector/history storage, document ingestion, hybrid retrieval, and answer generation—can be inspected and tested independently.

For retrieval, I combined BM25 lexical ranking with local `BAAI/bge-small-en-v1.5` semantic embeddings stored in ChromaDB using reciprocal-rank fusion. Keyword matching catches exact policy terms and numbers, while dense embeddings handle paraphrased queries. Keeping embeddings and SQLite conversation history local avoids external database dependencies in a single-instance demo, while trading off multi-instance sharing and encryption at rest (which I addressed in the proposed AWS production design).

## What I learned from debugging and evaluation

Testing the no-key mode against real PDF exports exposed concrete failure modes that retrieval metrics alone missed:

1. **Retrieval Recall@4 is not enough:** Both BM25 and hybrid retrieval scored 18/18 Recall@4 on the Northstar set, yet the default no-key extractive mode initially missed questions on both sample PDFs.
2. **PDF formatting breaks naive sentence splitters:** Hard-wrapped PDF lines and time abbreviations (`a.m.`, `p.m.`) caused sentences to split mid-phrase (for example, returning `"Open swim is available Tuesdays and [1]"`). Unwrapping paragraph lines while preserving headings and protecting abbreviations resolved those truncations.
3. **Stop-words, context, and abstention matter together:** Missing auxiliary stop-words (such as `"does"`) allowed a negative disclaimer sentence about transit and food service to outrank the actual Saturday closing hours. Adding section/chunk context, question-intent alignment, and stricter lexical overlap thresholds brought extractive QA on the evaluation set to 12/12 on Lakeside and 18/18 on Northstar, while abstaining cleanly on all unsupported prompts.
4. **Automated tests catch subtle state bugs:** Writing `pytest` integration tests caught a follow-up context bug where a short unrelated question inherited terms from the previous turn instead of abstaining.

## How I used AI tools

I used AI coding assistance to accelerate scaffolding the React components, refactoring the backend into layered modules, and drafting test cases. I kept explicit control over the architecture, reviewed the extractive QA scoring failures directly against the extracted PDF text, and verified every behavior with `pytest` and the evaluation script.

## What I would do with more time

Before deploying beyond a local or single-instance demo, I would add real user authentication and tenant authorization, move local ChromaDB and SQLite state to managed RDS PostgreSQL (`pgvector`) with encryption and backups, add rate limiting and malware scanning on uploads, and implement semantic citation verification (checking that each cited passage actually entails the claim rather than only validating `[n]` indices).
