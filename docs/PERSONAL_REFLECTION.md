# Personal reflection draft

This first-person draft is based on the decisions and work recorded in this project. Review it carefully and change anything that does not reflect your own thinking before submitting; the assignment asks for your thoughts.

## Why I chose this design

I chose hybrid lexical and semantic retrieval because this is a document question-answering project: keyword ranking is useful for exact policy wording, while embeddings give me a way to find passages when the question uses different wording. I combined the two rankings with reciprocal-rank fusion so the retrieval path stayed understandable.

I kept embeddings local and left out a vector database because the assignment demo uses a small document collection in one process. That avoids adding a paid embedding call or another service to operate. The trade-off is that documents and vectors are temporary, disappear on restart, and cannot be shared across multiple app instances. For an AWS production version, I documented PostgreSQL with pgvector as a reasonable next step.

## What I learned from evaluation

The result that surprised me was that BM25-only and hybrid retrieval both reached 18/18 Recall@4 on the answerable questions. On this small set, I cannot claim that embeddings improved retrieval. I also found that all four unsupported questions still returned passages, so the current system needs better abstention.

The evaluation is limited because it uses one fictional handbook and checks whether an expected evidence phrase appears in the top four results. It does not score generated answer correctness, citation faithfulness, or whether the app declines unsupported questions. Before using this with real policy documents, I would broaden the dataset to multiple documents, have a person label and review answers, and measure unsupported-question behavior.

## How I used AI tools

I used Codex as a coding assistant to build and revise the FastAPI app, add local embeddings and hybrid retrieval, improve the answer interface, add chat history, and draft the project documentation.

One design choice I accepted was a local embedding model and a no-key extractive fallback. That keeps the demo usable without depending on paid embedding calls or OpenAI answer generation.

I changed the original lexical-only approach by asking to add embeddings and compare hybrid retrieval with a labeled baseline. The measured result was useful even though it showed no improvement on this particular dataset.

I also asked for an answer to be checked against the handbook after seeing a response to “How many days leave?” The review found that it had picked the unrelated 30-day learning receipt deadline instead of the correct 18-day paid-time-off policy. That example shaped my view that retrieval scores alone are not enough; answer and citation quality need review too.

## What I would do with more time

The first improvement I would make is reliable unsupported-question handling, followed by citation validation and a larger multi-document evaluation. The production risk I would tackle first is the current in-memory, unauthenticated session model: real users need durable, tenant-isolated storage and access control before they upload private documents.
