"""Spans -> rows in the events table (plus agents and parties). Phase 1.

Writes with the service key, in ts order, so seq follows time. The database
sets seq, recorded_at, prev_hash and hash; never send them. A span already
loaded (same business, otel trace id and span id) is skipped, so re-running is
safe. Agents and parties are passed in by the source beside its spans (see
docs/specs/B14-simulator.md, "How data gets from the simulator to Canopy").
Actions and commitments are not set here: `classify` writes them to the
classifications table.
"""

from collections.abc import Iterable

from canopy.spans import Span


def ingest(business_id: str, spans: Iterable[Span]) -> int:
    """Insert the spans as events in order and return how many were written."""
    raise NotImplementedError("Phase 1")
