"""Rule sets for `canopy.ontology` (docs/specs/B5-ontology-rules.md).

`generic.py` holds the default source-agnostic set; source-specific modules
(such as `coffeebench.py` in B5b) export `RULES` and are layered in front of
`generic.RULES` by `load_rules(source)`.
"""

from __future__ import annotations

import importlib
from collections.abc import Sequence

from canopy.rules._base import Facts, Rule, tool_matches
from canopy.rules.generic import RULES as GENERIC_RULES

__all__ = ["Facts", "GENERIC_RULES", "Rule", "check_unique_rules", "load_rules", "tool_matches"]


def check_unique_rules(rules: Sequence[Rule]) -> tuple[Rule, ...]:
    """Validate that every item is a Rule and no rule name appears twice."""
    out = tuple(rules)
    seen: set[str] = set()
    for r in out:
        if not isinstance(r, Rule):
            raise TypeError(f"expected Rule, got {type(r).__name__}")
        if r.name in seen:
            raise ValueError(f"duplicate rule name {r.name!r}")
        seen.add(r.name)
    return out


def load_rules(source: str | None = None) -> tuple[Rule, ...]:
    """Return `GENERIC_RULES`, or `<source>.RULES` layered in front of `GENERIC_RULES`.

    Raises LookupError if `source` does not name an existing rule set module,
    and ValueError if the source module's rules lack the `<source>.` prefix or
    collide in name.
    """
    if source is None or source == "generic":
        return check_unique_rules(GENERIC_RULES)
    if not isinstance(source, str) or not source.isidentifier() or source.startswith("_"):
        raise LookupError(f"unknown rule set {source!r}")
    module_name = f"canopy.rules.{source}"
    try:
        mod = importlib.import_module(module_name)
    except ModuleNotFoundError as e:
        if e.name == module_name:
            raise LookupError(f"unknown rule set {source!r}") from e
        raise
    source_rules = getattr(mod, "RULES", None)
    if source_rules is None:
        raise LookupError(f"rule set {source!r} defines no RULES")
    prefix = f"{source}."
    for r in source_rules:
        if not isinstance(r, Rule):
            raise TypeError(f"rule set {source!r}: expected Rule, got {type(r).__name__}")
        if not r.name.startswith(prefix):
            raise ValueError(f"rule {r.name!r} in {source!r} must start with {prefix!r}")
    return check_unique_rules((*source_rules, *GENERIC_RULES))
