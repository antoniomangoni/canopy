"""Rule-based classification of an event into an ontology action. Phase 2.

The converter already set the event's kind. These rules add Canopy's reading
of it: the business action, and whether a note is a commitment. Results go to
the classifications table, which can be rebuilt when the rules change; the
events themselves never change.

Deterministic: the same span always gets the same result.
"""

from canopy.spans import ACTIONS, Span  # noqa: F401  (the allowed values)


def classify(span: Span) -> tuple[str | None, bool, str]:
    """Return (action, is_commitment, rule) for a span.

    action is None when no business action applies; rule names the rule that decided.
    """
    raise NotImplementedError("Phase 2")
