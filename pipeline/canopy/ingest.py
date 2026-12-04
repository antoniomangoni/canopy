"""Spans -> rows in the events table (plus agents and parties). Phase 1.

Writes with the service key. The database sets seq, prev_hash and hash;
never send them.
"""

from collections.abc import Iterable

from canopy.spans import Span


def ingest(business_id: str, spans: Iterable[Span]) -> int:
    """Insert the spans as events in order and return how many were written."""
    raise NotImplementedError("Phase 1")
