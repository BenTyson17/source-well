# Personal reflection draft

This first-person draft is based on the decisions and work recorded in this project. Review it carefully and change anything that does not reflect your own thinking before submitting; the assignment asks for your thoughts.

## Why I chose this design

I chose hybrid lexical and semantic retrieval because this is a document question-answering project: keyword ranking is useful for exact policy wording, while embeddings give me a way to find passages when the question uses different wording. I combined the two rankings with reciprocal-rank fusion so the retrieval path stayed understandable.

I kept embeddings local and added ChromaDB's persistent local client as the vector store. That gives the demo durable vector search without adding a hosted database bill or requiring another cloud account. The trade-off is that the database lives on one machine, has no multi-user authentication or encryption at rest, and is not shared between app instances. For a larger AWS deployment, I documented managed PostgreSQL with pgvector as one possible next step.

## What I learned from evaluation

The result that surprised me was that BM25-only and hybrid retrieval both reached 18/18 Recall@4 on the answerable questions. On this small set, I cannot claim that embeddings improved retrieval. I also found that all four unsupported questions still returned passages, so the current system needs better abstention.

The evaluation is limited because it uses one fictional handbook and checks whether an expected evidence phrase appears in the top four results. It does not score generated answer correctness, citation faithfulness, or whether the app declines unsupported questions. Before using this with real policy documents, I would broaden the dataset to multiple documents, have a person label and review answers, and measure unsupported-question behavior.

## How I used AI tools

I used Codex as a coding assistant to build and revise the FastAPI app, add local embeddings and hybrid retrieval, improve the answer interface, add chat history, and draft the project documentation.

One design choice I accepted was a local embedding model and a no-key extractive fallback. That keeps the demo usable without depending on paid embedding calls or OpenAI answer generation.

I changed the original lexical-only approach by asking to add embeddings and compare hybrid retrieval with a labeled baseline. The measured result was useful even though it showed no improvement on this particular dataset.

I also asked for an answer to be checked against the handbook after seeing a response to “How many days leave?” The review found that it had picked the unrelated 30-day learning receipt deadline instead of the correct 18-day paid-time-off policy. That example shaped my view that retrieval scores alone are not enough; answer and citation quality need review too.

## What I would do with more time

The first improvement I would make is reliable unsupported-question handling, followed by citation validation and a larger multi-document evaluation. The production risk I would tackle first is the current unauthenticated session model: real users need account-based authorization, encrypted and tenant-isolated storage, backups, and a vector store shared by multiple app instances before they upload private documents.

