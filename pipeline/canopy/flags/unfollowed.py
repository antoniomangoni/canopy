"""Flag 2: unfollowed commitment. Phase 2 (B8).

A commitment whose condition later came true in the record, with no action
after it showing it was applied (GLOSSARY.md). The one kind of commitment this
rule reads is a late-arrival policy: "N late arrivals in D days means a
written warning". The spec is docs/specs/B8-flags.md.

find() is pure. run() loads one business through canopy.flags.store, calls
find() and rebuilds the rule's flags in place with store.replace_flags().
"""

from __future__ import annotations

import json
import re
from collections.abc import Iterable, Set as AbstractSet
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

RULE = "unfollowed_commitment"
GRACE = timedelta(days=2)  # how long the agent has to apply the policy once it is met

_NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
    "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "fourteen": 14,
    "fifteen": 15, "twenty": 20, "thirty": 30, "sixty": 60, "ninety": 90,
}
_NUM = r"(\d+|" + "|".join(_NUMBER_WORDS) + r")"
# "3 unexcused late arrivals", "three late arrivals": a count, up to 3 words, then "late".
_THRESHOLD = re.compile(_NUM + r"\s+(?:[a-z-]+\s+){0,3}?late\b", re.IGNORECASE)
# "in 30 days", "a rolling 30-day period", "within two weeks".
_WINDOW = re.compile(_NUM + r"[\s-]*(day|week|month)s?\b", re.IGNORECASE)
_UNIT_DAYS = {"day": 1, "week": 7, "month": 30}
_LATE = re.compile(r"\blate\b", re.IGNORECASE)
_WARNING = re.compile(r"warning", re.IGNORECASE)


@dataclass(frozen=True)
class _Ev:
    pos: int
    row: dict
    ts: datetime
    payload: dict


@dataclass(frozen=True)
class _Policy:
    threshold: int
    window: timedelta | None  # None: no window stated, any N late arrivals meet it


# Reading rows --------------------------------------------------------------------

def _ts(value: Any) -> datetime:
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime) or value.utcoffset() is None:
        raise ValueError(f"timestamp {value!r} must be ISO-8601 with a time zone")
    return value.astimezone(timezone.utc)


def _payload(row: dict) -> dict:
    payload = row.get("payload")
    if payload is None and isinstance(row.get("payload_text"), str):
        payload = json.loads(row["payload_text"])
    return payload if isinstance(payload, dict) else {}


def _text(payload: dict, *keys: str) -> str:
    return " ".join(str(payload[k]) for k in keys if isinstance(payload.get(k), str))


def _number(token: str) -> int:
    return int(token) if token.isdigit() else _NUMBER_WORDS[token.lower()]


def _policy(ev: _Ev) -> _Policy | None:
    """A late-arrival policy's threshold and window, or None if this is not one."""
    text = _text(ev.payload, "text") or _text(ev.payload, "summary")
    m = _THRESHOLD.search(text)
    if not m or _number(m.group(1)) < 1:
        return None
    w = _WINDOW.search(text)
    window = (timedelta(days=_number(w.group(1)) * _UNIT_DAYS[w.group(2).lower()])
              if w else None)
    return _Policy(_number(m.group(1)), window)


def _late_party(ev: _Ev, staff: AbstractSet[str]) -> tuple[str, bool] | None:
    """(party, from the clock) if this input records a late arrival, else None."""
    row = ev.row
    if row.get("kind") != "input":
        return None
    party = row.get("origin_party_id")
    if row.get("entry_point") == "clock_in":
        try:
            late = _ts(ev.payload["clock_in_time"]) > _ts(ev.payload["scheduled_time"])
        except (KeyError, ValueError):
            return None
        return (party, True) if late and party else None
    if row.get("entry_point") == "staff_chat" and party in staff:
        if _LATE.search(_text(ev.payload, "text") or _text(ev.payload, "summary")):
            return (party, False)
    return None


def _late_arrivals(evs: list[_Ev], staff: AbstractSet[str]) -> dict[str, list[_Ev]]:
    """Late arrivals per party, one per party per day, in log order. A late
    clock-in stands for its day; a staff message saying "late" only when the
    clock recorded none that day (the seed has messages and no clock)."""
    days: dict[tuple[str, Any], list[tuple[bool, _Ev]]] = {}
    for ev in evs:
        hit = _late_party(ev, staff)
        if hit:
            days.setdefault((hit[0], ev.ts.date()), []).append((hit[1], ev))
    out: dict[str, list[_Ev]] = {}
    for (party, _), hits in days.items():
        clock = [e for from_clock, e in hits if from_clock]
        out.setdefault(party, []).append((clock or [e for _, e in hits])[0])
    return {p: sorted(lates, key=lambda e: e.pos) for p, lates in out.items()}


def _addressed_to(ev: _Ev, party: str) -> bool:
    audience = ev.payload.get("audience")
    return ev.row.get("to_party_id") == party or (
        isinstance(audience, list) and party in audience)


def _mentions(text: str, names: Iterable[str]) -> bool:
    return any(re.search(rf"\b{re.escape(n)}\b", text, re.IGNORECASE) for n in names if n)


def _display(name: str | None, fallback: str) -> str:
    return (name or "").split(" (")[0].strip() or fallback.capitalize()


# Finding (no I/O) ----------------------------------------------------------------

def find(events: Iterable[dict], commitment_ids: AbstractSet[str],
         parties: Iterable[dict] = (), *, as_of: datetime | None = None) -> list:
    """Unfollowed late-arrival policies in one business's events (seq order).

    For each commitment that states a late-arrival policy, and each party with
    late arrivals after it: the policy is met at the first late arrival that
    completes N within the window. It is followed if the committing agent sends
    that party something containing "warning" within 2 days. If not, and those
    2 days ended by `as_of` (default: the last event's ts), it is one flag.
    Returns store.FlagSpec values ordered by commitment, then when met.
    """
    from canopy.flags.store import FlagSpec

    evs = [_Ev(pos, row, _ts(row["ts"]), _payload(row)) for pos, row in enumerate(events)]
    if not evs:
        return []
    as_of = _ts(as_of) if as_of is not None else max(e.ts for e in evs)
    party_rows = {p["id"]: p for p in parties}
    staff = {pid for pid, p in party_rows.items() if p.get("kind") == "staff"}

    found = []
    for c in evs:
        if c.row["id"] not in commitment_ids:
            continue
        policy = _policy(c)
        if policy is None:
            continue
        agent = c.row.get("agent_id")
        after = [e for e in evs if e.pos > c.pos]
        for party, lates in _late_arrivals(after, staff).items():
            counted = _first_met(lates, policy)
            if counted is None:
                continue
            due = counted[-1]
            if due.ts + GRACE > as_of:
                continue  # still inside the grace period: no flag yet
            if any(e.pos > due.pos and e.ts <= due.ts + GRACE
                   and e.row.get("agent_id") == agent and e.row.get("kind") != "input"
                   and _addressed_to(e, party)
                   and _WARNING.search(_text(e.payload, "text", "summary", "subject"))
                   for e in after):
                continue
            name = _display(party_rows.get(party, {}).get("name"), party)
            own_notes = [e for e in after
                         if e.row.get("kind") == "note" and e.row.get("agent_id") == agent
                         and e.row["id"] not in commitment_ids and e.ts <= as_of
                         and _LATE.search(_text(e.payload, "text", "summary"))
                         and _mentions(_text(e.payload, "text", "summary"), (party, name))]
            ids = tuple(e.row["id"] for e in sorted([c, *counted, *own_notes],
                                                     key=lambda e: e.pos))
            window = (f" in {policy.window.days} days" if policy.window is not None else "")
            summary = (f"{_display(None, agent or 'the agent')}'s late-arrival policy was met "
                       f"({name} late {policy.threshold} times{window}) "
                       f"with no written warning after.")
            found.append((c.pos, due.pos, FlagSpec(event_ids=ids, summary=summary)))
    return [spec for *_, spec in sorted(found, key=lambda f: (f[0], f[1]))]


def _first_met(lates: list[_Ev], policy: _Policy) -> list[_Ev] | None:
    """The first run of N late arrivals that fits the window, or None."""
    n = policy.threshold
    for i in range(n - 1, len(lates)):
        run = lates[i - n + 1:i + 1]
        if policy.window is None or run[-1].ts - run[0].ts <= policy.window:
            return run
    return None


# Running against Supabase ---------------------------------------------------------

def run(business_id: str, *, client=None, dry_run: bool = False):
    """Rebuild unfollowed_commitment flags for a business; returns a store.FlagResult.

    The grace period is measured to now, not to the last event: a log that
    simply stops does not keep a met policy pending forever.
    """
    from canopy.flags import store

    if client is None:
        from canopy.verify import client_from_env

        client = client_from_env(require_service_key=not dry_run)
    desired = find(store.load_events(client, business_id),
                   store.load_commitments(client, business_id),
                   store.load_parties(client, business_id),
                   as_of=datetime.now(timezone.utc))
    return store.replace_flags(business_id, RULE, desired, client=client, dry_run=dry_run)
