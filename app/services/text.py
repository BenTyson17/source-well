from __future__ import annotations

import re

STOP_WORDS = set(
    "a an and are as at be been but by can could did do does done for from get got "
    "had has have he her his how i in is it its just many may might more most much "
    "must of on or our she should some such than that the their them there these "
    "they this to very was we were what when where which who will with would you your "
    "about into".split()
)

TOKEN_ALIASES = {
    "centre": "center",
    "centres": "center",
    "centers": "center",
    "closed": "close",
    "closes": "close",
    "closing": "close",
    "confirmed": "confirm",
    "confirming": "confirm",
    "confirmation": "confirm",
    "confirmations": "confirm",
    "cancelled": "cancel",
    "canceled": "cancel",
    "cancelling": "cancel",
    "canceling": "cancel",
    "cancellation": "cancel",
    "cancellations": "cancel",
    "cancels": "cancel",
    "approved": "approve",
    "approving": "approve",
    "approval": "approve",
    "approvals": "approve",
    "approves": "approve",
    "permission": "approve",
    "submitted": "submit",
    "submitting": "submit",
    "submission": "submit",
    "submits": "submit",
    "reimbursed": "reimburse",
    "reimbursing": "reimburse",
    "reimbursement": "reimburse",
    "reimbursements": "reimburse",
    "reimburses": "reimburse",
    "registered": "register",
    "registering": "register",
    "registration": "register",
    "registers": "register",
    "reserved": "reserve",
    "reserving": "reserve",
    "reservation": "reserve",
    "reservations": "reserve",
    "reserves": "reserve",
    "notified": "notify",
    "notifying": "notify",
    "notification": "notify",
    "annual": "year",
    "annually": "year",
    "yearly": "year",
    "equipment": "gear",
    "training": "learning",
    "budget": "allowance",
    "limit": "cap",
    "doctor": "medical",
    "note": "certificate",
    "refunded": "refund",
    "refundable": "refund",
    "refunds": "refund",
    "purchased": "purchase",
    "purchases": "purchase",
    "buying": "purchase",
    "buy": "purchase",
    "weekday": "week",
    "weekdays": "week",
    "claimed": "claim",
    "claiming": "claim",
    "claims": "claim",
    "booked": "book",
    "booking": "book",
    "bookings": "book",
    "staffed": "staff",
    "requested": "request",
    "requesting": "request",
    "requests": "request",
    "working": "work",
    "works": "work",
    "worked": "work",
    "announced": "announce",
    "announces": "announce",
    "required": "require",
    "requires": "require",
    "returning": "return",
    "returned": "return",
    "returns": "return",
    "ahead": "advance",
    "early": "advance",
    "earlier": "advance",
    "quickly": "within",
    "soon": "within",
    "shorter": "short",
    "longer": "long",
    "robotics": "robotic",
    "accommodations": "accommodation",
}

ABBREVIATIONS = (
    "a.m.",
    "p.m.",
    "e.g.",
    "i.e.",
    "u.s.",
    "dr.",
    "mr.",
    "mrs.",
    "ms.",
    "prof.",
    "sr.",
    "jr.",
    "vs.",
    "etc.",
    "no.",
    "rev.",
    "inc.",
    "ltd.",
)

_ABBREV_PATTERN = re.compile(
    r"(?<!\w)(" + "|".join(re.escape(abbr) for abbr in ABBREVIATIONS) + r")",
    re.IGNORECASE,
)
_DECIMAL_PATTERN = re.compile(r"(?<=\d)\.(?=\d)")
_BULLET_OR_QUESTION_LINE = re.compile(r"^\s*(?:[-*•]\s+|\d+[.)]\s+)")


def normalize_token(word: str) -> str:
    normalized = TOKEN_ALIASES.get(word, word)
    if normalized.endswith("ies") and len(normalized) > 4:
        normalized = normalized[:-3] + "y"
    elif normalized.endswith("s") and len(normalized) > 4 and not normalized.endswith("ss"):
        normalized = normalized[:-1]
    return TOKEN_ALIASES.get(normalized, normalized)


def tokenize(text: str) -> list[str]:
    words = re.findall(r"[^\W_]+", text.casefold(), flags=re.UNICODE)
    return [
        normalize_token(word)
        for word in words
        if len(word) > 1 and word not in STOP_WORDS
    ]


def _is_heading_line(line: str) -> bool:
    stripped = line.strip()
    if not stripped or len(stripped) > 80:
        return False
    if stripped[-1] in ".!?,;:":
        return False
    words = [w for w in re.split(r"\s+", stripped) if w]
    if not words or len(words) > 10:
        return False
    if stripped.isupper():
        return True
    # Title Case heading (e.g. "Hours And Registration", "Youth And Aquatics Programs").
    # Require at least 2 words so a single capitalized word at a PDF line wrap is not treated as a heading.
    if len(words) < 2:
        return False
    alpha_words = [re.sub(r"^[^A-Za-z]+|[^A-Za-z]+$", "", w) for w in words]
    alpha_words = [w for w in alpha_words if w]
    return bool(alpha_words) and all(w[0].isupper() for w in alpha_words)


def _unwrap_paragraph_lines(paragraph: str) -> list[str]:
    """Merge hard-wrapped PDF lines while keeping headings, bullets, and questions separate."""
    blocks: list[str] = []
    buffer: list[str] = []

    def flush() -> None:
        if buffer:
            blocks.append(" ".join(buffer))
            buffer.clear()

    for raw_line in paragraph.splitlines():
        line = re.sub(r"\s+", " ", raw_line).strip()
        if not line:
            flush()
            continue
        if _is_heading_line(line) or _BULLET_OR_QUESTION_LINE.match(line):
            flush()
            blocks.append(line)
            continue
        buffer.append(line)
        if line[-1] in ".!?:":
            flush()
    flush()
    return blocks


def split_sentences(text: str) -> list[str]:
    """Split extracted document or PDF text into intact sentences without cutting at wraps or abbreviations."""
    normalized = re.sub(r"\r\n?", "\n", text).strip()
    if not normalized:
        return []

    sentences: list[str] = []
    for paragraph in re.split(r"\n{2,}", normalized):
        for block in _unwrap_paragraph_lines(paragraph):
            protected = _ABBREV_PATTERN.sub(
                lambda m: m.group(1).replace(".", "\x00"),
                block,
            )
            protected = _DECIMAL_PATTERN.sub("\x00", protected)
            for part in re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(\[])", protected):
                restored = part.replace("\x00", ".").strip()
                if restored:
                    sentences.append(restored)
    return sentences


def chunk_text(text: str, chunk_size: int = 1100, chunk_overlap: int = 160) -> list[str]:
    """Split document text into overlapping chunks aligned to natural boundaries."""
    clean = re.sub(r"\r", "", text)
    clean = re.sub(r"[\t ]+", " ", clean)
    clean = re.sub(r"\n{3,}", "\n\n", clean).strip()
    chunks: list[str] = []
    start = 0
    while start < len(clean):
        end = min(start + chunk_size, len(clean))
        if end < len(clean):
            paragraph_end = clean.rfind("\n", start, end)
            sentence_end = clean.rfind(". ", start, end)
            boundary = max(paragraph_end, sentence_end)
            if boundary > start + int(chunk_size * 0.55):
                end = boundary + 1
        part = clean[start:end].strip()
        if part:
            chunks.append(part)
        if end >= len(clean):
            break

        next_start = max(start + 1, end - chunk_overlap)
        # Snap forward to a nearby paragraph break or sentence boundary so the next chunk
        # doesn't begin mid-sentence.
        if next_start < end:
            para_break = clean.find("\n\n", next_start, end)
            sent_break = clean.find(". ", next_start, end)
            candidates = [
                pos + 2 for pos in (para_break, sent_break) if pos != -1
            ]
            if candidates:
                snapped = min(candidates)
                if snapped < end - 40:
                    next_start = snapped
        start = max(start + 1, next_start)
    return chunks
