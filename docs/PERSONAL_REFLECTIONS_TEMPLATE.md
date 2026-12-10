# Personal reflection worksheet

The assignment asks for your own thoughts. Replace the prompts below with your actual experience and wording before submission; do not submit this worksheet unchanged.

## Why I chose this design

I chose a hybrid lexical and semantic retriever because ____________________________________.

I kept embeddings local and left out a vector database because ____________________________________.

The trade-off I would explain to an interviewer is ____________________________________.

## What I learned from evaluation

The result that surprised me was ____________________________________.

The current evaluation is limited because ____________________________________.

Before I trusted this for real policy documents, I would ____________________________________.

## How I used AI tools

I used Codex for ____________________________________.

One suggestion I accepted was ____________________________________ because ____________________________________.

One suggestion I changed or rejected was ____________________________________ because ____________________________________.

I personally checked the result by ____________________________________.

## What I would do with more time

The first improvement I would make is ____________________________________ because ____________________________________.

The production risk I would tackle first is ____________________________________.

## Project facts you may want to discuss

- The app uses BM25 plus local BGE-small embeddings combined with reciprocal-rank fusion.
- BM25 and hybrid retrieval each achieved 18/18 Recall@4 on the included 18 answerable examples; that small set did not show a hybrid lift.
- All four unsupported examples still returned passages, so abstention needs more work.
- The app uses in-memory documents and chat history; a server restart clears them.
- OpenAI generation is optional. Without a key, the app uses an extractive answer fallback.
- The repo contains a syntax-checked application and an evaluation script, but no automated unit or integration test suite.
