"""Rule-based classification of a span into an event kind and an ontology action. Phase 2.

Deterministic: the same span always gets the same kind and action.
"""

from canopy.spans import ACTIONS, KINDS, Span  # noqa: F401  (the allowed values)


def classify(span: Span) -> tuple[str, str | None]:
    """Return (kind, action) for a span; action is None when no business action applies."""
    raise NotImplementedError("Phase 2")
