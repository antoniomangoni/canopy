"""Links between events. Phases 2-3.

Derived links follow from a rule (both events carry the same order id).
Judged links are proposed by an LLM and are stored with basis='judged', a
rationale and the events they rest on, so an auditor can tell them apart.
"""


def derive_links(business_id: str) -> int:
    """Write derived links for a business and return how many were written."""
    raise NotImplementedError("Phase 2")


def judge_links(business_id: str) -> int:
    """Write LLM-judged links for a business and return how many were written."""
    raise NotImplementedError("Phase 3")
