"""Data structures for ontology facts and rules (docs/specs/B5-ontology-rules.md)."""

from __future__ import annotations

import re
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

from canopy.spans import ACTIONS, KINDS, PARTY_KINDS

_SPLIT_RE = re.compile(r"[._]")


def _segments(name: str) -> tuple[str, ...]:
    return tuple(s for s in _SPLIT_RE.split(name.lower()) if s)


def tool_matches(tool: str | None, patterns: tuple[str, ...]) -> bool:
    """True if `tool` (split at `.` and `_`) contains any pattern as whole segments."""
    if not isinstance(tool, str) or not tool:
        return False
    segs = _segments(tool)
    if not segs:
        return False
    for pat in patterns:
        psegs = _segments(pat)
        if not psegs:
            continue
        n = len(psegs)
        for i in range(len(segs) - n + 1):
            if segs[i : i + n] == psegs:
                return True
    return False


@dataclass(frozen=True)
class Facts:
    """Normalised view of a Span or an event row for rule evaluation."""

    kind: str
    tool: str | None
    text: str
    to_agent: str | None
    to_party: str | None
    to_party_kind: str | None
    party_kinds: frozenset[str] = frozenset()
    refs: tuple[str, ...] = ()
    direction: str = "out"
    note_type: str | None = None


def _as_tuple(values: Iterable[str] | None, label: str,
              allowed: tuple[str, ...] | None = None) -> tuple[str, ...] | None:
    if values is None:
        return None
    if isinstance(values, str):
        raise TypeError(f"{label} must be a sequence of strings, not a bare str")
    out = tuple(values)
    if allowed is not None:
        bad = [v for v in out if v not in allowed]
        if bad:
            raise ValueError(f"unknown {label}: {bad[0]!r}")
    return out


@dataclass(frozen=True)
class Rule:
    """A single conjunctive ontology rule: every set match field must hold."""

    name: str
    action: str | None = None
    is_commitment: bool = False
    kinds: tuple[str, ...] | None = None
    tools: tuple[str, ...] | None = None
    text: re.Pattern[str] | str | None = None
    note_types: tuple[str, ...] | None = None
    to_party_kinds: tuple[str, ...] | None = None
    to_party: bool | None = None
    to_agent: bool | None = None
    has_refs: bool | None = None
    direction: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.name, str) or self.name == "none":
            raise ValueError(f"invalid rule name {self.name!r}")
        prefix, sep, rest = self.name.partition(".")
        if not sep or not prefix.strip() or not rest.strip():
            raise ValueError(f"rule name {self.name!r} must have the form '<set>.<name>'")
        if self.action is not None and self.action not in ACTIONS:
            raise ValueError(f"rule {self.name!r}: unknown action {self.action!r}")
        object.__setattr__(self, "kinds", _as_tuple(self.kinds, "kind", KINDS))
        object.__setattr__(self, "tools", _as_tuple(self.tools, "tool"))
        object.__setattr__(self, "note_types", _as_tuple(self.note_types, "note_type"))
        object.__setattr__(self, "to_party_kinds",
                           _as_tuple(self.to_party_kinds, "party kind", PARTY_KINDS))
        if isinstance(self.text, str):
            object.__setattr__(self, "text", re.compile(self.text, re.IGNORECASE))
        elif self.text is not None and not isinstance(self.text, re.Pattern):
            raise TypeError(f"rule {self.name!r}: text must be a Pattern, str or None")
        if self.direction is not None and self.direction not in ("in", "out"):
            raise ValueError(f"rule {self.name!r}: direction must be 'in' or 'out'")

    def matches(self, facts: Facts) -> bool:
        if self.kinds is not None and facts.kind not in self.kinds:
            return False
        if self.tools is not None and not tool_matches(facts.tool, self.tools):
            return False
        if self.note_types is not None and facts.note_type not in self.note_types:
            return False
        if self.direction is not None and facts.direction != self.direction:
            return False
        if self.has_refs is not None and bool(facts.refs) != self.has_refs:
            return False
        if self.to_agent is not None and (facts.to_agent is not None) != self.to_agent:
            return False
        if self.to_party is not None and (facts.to_party is not None) != self.to_party:
            return False
        if self.to_party_kinds is not None:
            pks = facts.party_kinds or (
                frozenset({facts.to_party_kind}) if facts.to_party_kind else frozenset()
            )
            if not (pks & set(self.to_party_kinds)):
                return False
        if self.text is not None:
            pat: Any = self.text
            if not pat.search(facts.text):
                return False
        return True
