from __future__ import annotations

import hashlib


def session_key(session_id: str) -> str:
    """Hash a raw cookie secret into a one-way identifier for storage."""
    return hashlib.sha256(session_id.encode("utf-8")).hexdigest()
