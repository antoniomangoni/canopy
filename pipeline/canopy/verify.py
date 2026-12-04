"""Auditor check: re-walk the hash chain outside the database. Phase 3.

Reads the raw event rows, recomputes every hash in Python the way
canopy_event_hash() does, and compares the result with verify_chain(), so the
record is not the only witness to its own integrity.
"""


def verify(business_id: str | None = None) -> list[dict]:
    """Per business: business_id, ok, events_checked, first_bad_seq, and whether it agrees with verify_chain()."""
    raise NotImplementedError("Phase 3")
