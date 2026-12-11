from __future__ import annotations

import json
from pathlib import Path

from app.services.documents import build_chunks, extract_text
from app.services.generation import extractive_answer, validate_generated_citations
from app.services.retrieval import retrieve
from app.services.text import split_sentences

ROOT = Path(__file__).resolve().parents[1]

LAKESIDE_CASES = [
    ("4:00 p.m.", "What time does the center close on Saturdays?"),
    ("Sundays and Mondays", "Which days is the center closed?"),
    (
        "first Monday of the month before the program begins",
        "When does registration open for a new program?",
    ),
    ("emails a confirmation", "How do I know my program place is confirmed?"),
    ("full refund", "What refund do I get if I cancel three days before the first class?"),
    (
        "credit for a future program",
        "What happens if I cancel between 24 and 48 hours before the first class?",
    ),
    ("ages 10 through 14", "What ages can join Junior Robotics Club?"),
    (
        "Thursdays from 5:30 p.m. to 7:00 p.m.",
        "When does Junior Robotics Club meet?",
    ),
    ("12 participants", "How many participants can join the robotics club?"),
    ("10:00 a.m. to noon", "When is open swim on Saturdays?"),
    ("30 calendar days in advance", "How far ahead can I book a meeting room?"),
    (
        "48 hours before the visit",
        "How early should I request a program accommodation?",
    ),
    (None, "Which bus route stops outside the center?"),
    (None, "What meals are served at the center cafe?"),
    (None, "Is there a late fee for returning pool equipment?"),
    (None, "How many parking spaces are in the west lot?"),
    (None, "What is the CEO's favorite color?"),
]


def test_split_sentences_preserves_times_and_wrapped_lines() -> None:
    wrapped = (
        "Youth And Aquatics Programs\n"
        "The six-week Junior Robotics Club is for ages 10 through 14. It meets on Thursdays from 5:30 p.m. to 7:00 p.m. and is\n"
        "limited to 12 participants. Open swim is available Tuesdays and\n"
        "Fridays from 5:00 p.m. to 7:00 p.m. and Saturdays from 10:00 a.m. to noon."
    )
    sentences = split_sentences(wrapped)
    assert "It meets on Thursdays from 5:30 p.m. to 7:00 p.m. and is limited to 12 participants." in sentences
    assert (
        "Open swim is available Tuesdays and Fridays from 5:00 p.m. to 7:00 p.m. and Saturdays from 10:00 a.m. to noon."
        in sentences
    )


def test_lakeside_pdf_extractive_qa_and_abstention() -> None:
    pdf_bytes = (ROOT / "sample-lakeside-community-center-guide.pdf").read_bytes()
    text = extract_text("sample-lakeside-community-center-guide.pdf", pdf_bytes)
    chunks = build_chunks(text, "sample-lakeside-community-center-guide.pdf", with_embeddings=False)
    library = [{"id": "lakeside", "name": "sample-lakeside-community-center-guide.pdf", "chunks": chunks}]

    for expected, question in LAKESIDE_CASES:
        matches = retrieve(question, library, use_semantic=False)
        sources = [
            {"number": idx + 1, "name": item["name"], "passage": item["number"], "text": item["text"]}
            for idx, item in enumerate(matches)
        ]
        answer, answered = extractive_answer(question, sources)
        if expected is None:
            assert not answered, f"Expected abstention for '{question}', got '{answer}'"
        else:
            assert answered, f"Expected answer for '{question}', got abstention"
            assert expected.casefold() in answer.casefold(), f"Expected '{expected}' in '{answer}'"


def test_northstar_pdf_extractive_qa_and_abstention() -> None:
    pdf_bytes = (ROOT / "sample-northstar-handbook.pdf").read_bytes()
    text = extract_text("sample-northstar-handbook.pdf", pdf_bytes)
    chunks = build_chunks(text, "sample-northstar-handbook.pdf", with_embeddings=False)
    library = [{"id": "northstar", "name": "sample-northstar-handbook.pdf", "chunks": chunks}]
    questions = json.loads((ROOT / "evaluation" / "questions.json").read_text(encoding="utf-8-sig"))

    for item in questions:
        matches = retrieve(item["question"], library, use_semantic=False)
        sources = [
            {"number": idx + 1, "name": m["name"], "passage": m["number"], "text": m["text"]}
            for idx, m in enumerate(matches)
        ]
        answer, answered = extractive_answer(item["question"], sources)
        if item["answerable"]:
            assert answered, f"Expected answer for '{item['question']}'"
            assert item["expected_phrase"].casefold() in answer.casefold(), (
                f"Expected '{item['expected_phrase']}' in '{answer}'"
            )
        else:
            assert not answered, f"Expected abstention for '{item['question']}', got '{answer}'"


def test_validate_generated_citations() -> None:
    sources = [{"number": 1}, {"number": 2}]
    assert validate_generated_citations("The office is open Tuesday [1].", sources)
    assert validate_generated_citations("Confirmed by email [1][2].", sources)
    assert not validate_generated_citations("The office is open Tuesday.", sources)
    assert not validate_generated_citations("The office is open Tuesday [3].", sources)
