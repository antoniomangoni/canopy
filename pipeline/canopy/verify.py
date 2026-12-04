"""Auditor check: re-walk the hash chain. The work is done by verify_chain() in the database."""


def verify(business_id: str | None = None) -> list[dict]:
    """Return verify_chain()'s rows: business_id, ok, events_checked, first_bad_seq."""
    raise NotImplementedError("Phase 3")
