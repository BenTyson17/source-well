# Demo walkthrough (about 2 minutes)

1. Start the FastAPI server and open the local app. Explain that a browser session gets its own temporary in-memory document library.
2. Upload `sample-northstar-handbook.pdf`. Point out that text extraction and chunking happen in the app; the first upload downloads the small embedding model for local CPU inference.
3. Ask, “When does the team usually work in person together?” Explain that BM25 and semantic similarity each rank evidence, then reciprocal-rank fusion combines their rankings.
4. Show the concise answer and click its `[1]` citation. The matching source passage expands so the user can verify the evidence.
5. Ask a short follow-up and refresh the page. The last 20 turns are restored for this browser session; the previous question can help resolve a short follow-up. Use **Clear history** to reset the conversation.
6. Ask an unsupported question, such as the parental leave policy. Explain that retrieval may show related text and that unsupported-answer behavior needs evaluation and confidence calibration; this demo is not a production policy authority.
7. Close by describing the optional OpenAI answer synthesis path, the no-key extractive fallback, and production work: persistent per-user storage, real authentication, evaluation of answer quality and abstention, monitoring, and rate limits.

Keep the demo on fictional sample content and do not imply that the in-memory library persists across restarts.
