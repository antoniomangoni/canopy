"""Links between events. Phases 2-3.

Derived links follow from a rule: a later agent action carries the same
structured identifier (order, invoice or deal id, a reference, a tool call id)
as an earlier event. They are stored with basis='derived'. Judged links are
proposed by an LLM (B10) and stored with basis='judged'.

The spec is docs/specs/B6-derived-links.md. derive_links_for_events() is pure
and is reused by the drift check (B9); derive_links() reconciles the `links`
table with it, keeping unchanged rows (their ids, reviews and pinned heads).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Set as AbstractSet
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

TYPED_REF_KEYS = ("order_id", "invoice_id", "deal_id")
GENERIC_REF_KEY = "ref"
TOOL_CALL_KEY = "tool_call_id"
ALL_ID_KEYS = (*TYPED_REF_KEYS, GENERIC_REF_KEY, TOOL_CALL_KEY)
KEY_ORDER = {k: i for i, k in enumerate(ALL_ID_KEYS)}

LINK_KIND = "acts_on"
DEFAULT_BATCH_SIZE = 500
DEFAULT_DELETE_CHUNK_SIZE = 50

LINK_COLUMNS = "id,from_event,to_event,kind,rationale,evidence,created_at"


@dataclass(frozen=True)
class DerivedLink:
    from_event: str   # UUID string of the earlier source/anchor event
    to_event: str     # UUID string of the later acting event
    kind: str         # "acts_on"
    rationale: str    # deterministic human-readable explanation


@dataclass(frozen=True)
class LinkResult:
    events_read: int  # events inspected for the business
    derived: int      # derived links produced by the rules
    inserted: int     # new derived rows inserted (or would insert on dry run)
    updated: int      # existing derived rows whose rationale or evidence changed
    kept: int         # existing derived rows left untouched
    removed: int      # stale or duplicate derived rows deleted


# Deriving (no I/O) -----------------------------------------------------------------

@dataclass(frozen=True)
class _Ev:
    id: str
    kind: str
    seq: int
    ts: datetime  # UTC
    ids: dict[str, str]


def _norm(value: Any) -> str | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return value.strip() or None
    return None


def _extract_ids(payload: dict) -> dict[str, str]:
    out = {}
    for key in ALL_ID_KEYS:
        v = _norm(payload.get(key))
        if v is not None:
            out[key] = v
    return out


def _ts(value: Any, label: str, field: str = "ts") -> datetime:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value)
        except ValueError as e:
            raise ValueError(f"{label}: {field} {value!r} is not ISO-8601") from e
    if not isinstance(value, datetime):
        raise ValueError(f"{label}: {field} must be a datetime or ISO-8601 string")
    if value.tzinfo is None or value.utcoffset() is None:
        raise ValueError(f"{label}: {field} {value.isoformat()} has no time zone")
    return value.astimezone(timezone.utc)


def _payload(row: dict, event_id: str) -> dict:
    if "payload" in row:
        payload = row["payload"]
    elif "payload_text" in row:
        raw = row["payload_text"]
        if not isinstance(raw, str):
            raise ValueError(f"event {event_id!r}: payload_text must be a JSON string")
        try:
            payload = json.loads(raw)
        except json.JSONDecodeError as e:
            raise ValueError(f"event {event_id!r}: payload_text is not valid JSON") from e
    else:
        return {}
    if not isinstance(payload, dict):
        raise ValueError(f"event {event_id!r}: payload must be a JSON object")
    return payload


def _prepare(events: Iterable[dict]) -> list[_Ev]:
    out: list[_Ev] = []
    seen: set[str] = set()
    business: str | None = None
    for pos, row in enumerate(events):
        event_id = row.get("id")
        if not isinstance(event_id, str) or not event_id.strip():
            raise ValueError(f"event at position {pos}: id must be a non-empty string")
        if event_id in seen:
            raise ValueError(f"event {event_id!r}: duplicate id")
        seen.add(event_id)
        kind = row.get("kind")
        if not isinstance(kind, str) or not kind.strip():
            raise ValueError(f"event {event_id!r}: kind must be a non-empty string")
        b = row.get("business_id")
        if b is not None:
            if business is None:
                business = b
            elif b != business:
                raise ValueError(f"event {event_id!r}: business {b!r}, expected {business!r} "
                                 "(events of one business only)")
        seq = row.get("seq")
        out.append(_Ev(id=event_id, kind=kind,
                       seq=pos if seq is None else seq,
                       ts=_ts(row.get("ts"), f"event {event_id!r}"),
                       ids=_extract_ids(_payload(row, event_id))))
    return out


class _Index:
    """The earliest event that introduced each identifier."""

    def __init__(self) -> None:
        self.by_key: dict[tuple[str, str], tuple[str, str]] = {}
        self.first_ref: dict[str, tuple[str, str]] = {}

    def lookup(self, key: str, value: str) -> tuple[str, str] | None:
        if key == TOOL_CALL_KEY:
            return self.by_key.get((TOOL_CALL_KEY, value))
        if key in TYPED_REF_KEYS:
            return self.by_key.get((key, value)) or self.by_key.get((GENERIC_REF_KEY, value))
        return self.first_ref.get(value)  # a bare ref bridges to any business reference

    def register(self, ev: _Ev) -> None:
        for k in TYPED_REF_KEYS:
            v = ev.ids.get(k)
            if v is None:
                continue
            if (k, v) not in self.by_key and (GENERIC_REF_KEY, v) not in self.by_key:
                self.by_key[(k, v)] = (ev.id, k)
            self.first_ref.setdefault(v, (ev.id, k))
        v = ev.ids.get(GENERIC_REF_KEY)
        if v is not None and v not in self.first_ref:
            self.by_key[(GENERIC_REF_KEY, v)] = (ev.id, GENERIC_REF_KEY)
            self.first_ref[v] = (ev.id, GENERIC_REF_KEY)
        v = ev.ids.get(TOOL_CALL_KEY)
        if v is not None:
            self.by_key.setdefault((TOOL_CALL_KEY, v), (ev.id, TOOL_CALL_KEY))


def _clause(from_key: str, to_key: str, value: str) -> str:
    if from_key == to_key:
        return f"Both carry {from_key} {value}."
    return f"Matches {from_key} {value} via {to_key}."


def derive_links_for_events(events: Iterable[dict]) -> list[DerivedLink]:
    """Derive links purely from one business's event rows.

    Accepts rows shaped like canopy.verify.fetch_events() (`payload_text`) or
    rows carrying a parsed `payload` dict. Pure; does not mutate inputs;
    reused by B9 for drift checks.
    """
    evs = sorted(_prepare(events),
                 key=lambda e: (e.ts, 0 if e.kind == "input" else 1, e.seq, e.id))
    rank = {e.id: i for i, e in enumerate(evs)}
    input_index, any_index = _Index(), _Index()
    # (from, to) -> (namespace, value) -> (from_key, to_key)
    matches: dict[tuple[str, str], dict[tuple[str, str], tuple[str, str]]] = {}

    for e in evs:
        if e.kind == "reasoning":
            continue
        if e.kind != "input":
            for key in ALL_ID_KEYS:
                value = e.ids.get(key)
                if value is None:
                    continue
                hit = input_index.lookup(key, value) or any_index.lookup(key, value)
                if hit is None or hit[0] == e.id:
                    continue
                from_id, from_key = hit
                namespace = TOOL_CALL_KEY if key == TOOL_CALL_KEY else GENERIC_REF_KEY
                pair = matches.setdefault((from_id, e.id), {})
                old = pair.get((namespace, value))
                if old is None or (old[0] != old[1] and from_key == key):
                    pair[(namespace, value)] = (from_key, key)
        any_index.register(e)
        if e.kind == "input":
            input_index.register(e)

    links = []
    for (from_id, to_id), found in matches.items():
        clauses = sorted(((fk, tk, v) for (_, v), (fk, tk) in found.items()),
                         key=lambda c: (KEY_ORDER[c[0]], KEY_ORDER[c[1]], c[2]))
        links.append(DerivedLink(from_id, to_id, LINK_KIND,
                                 " ".join(_clause(*c) for c in clauses)))
    links.sort(key=lambda link: (rank[link.from_event], rank[link.to_event], link.kind))
    return links


# Reconciling (pure plan) ---------------------------------------------------------

def _natural_key(row: dict) -> tuple[str, str, str]:
    return (str(row["from_event"]), str(row["to_event"]), row["kind"])


def _duplicate_ids(existing: Iterable[dict],
                   wanted: AbstractSet[tuple[str, str, str]]) -> list[str]:
    groups: dict[tuple[str, str, str], list[dict]] = {}
    for row in existing:
        key = _natural_key(row)
        if key in wanted:
            groups.setdefault(key, []).append(row)
    return [str(r["id"]) for rows in groups.values() if len(rows) > 1 for r in rows]


def plan_reconcile(desired: Iterable[DerivedLink], existing: Iterable[dict],
                   reviewed: AbstractSet[str] = frozenset()):
    """Partition desired links against existing derived rows.

    Returns (to_insert: [DerivedLink], to_update: [(row_id, DerivedLink)],
    kept: [row_id], to_delete: [row_id]). Among rows sharing a natural key the
    one kept is a reviewed one if any, then the oldest.
    """
    want = {(d.from_event, d.to_event, d.kind): d for d in desired}
    groups: dict[tuple, list[dict]] = {}
    for row in existing:
        groups.setdefault(_natural_key(row), []).append(row)

    to_insert, to_update, kept, to_delete = [], [], [], []
    for key, rows in groups.items():
        d = want.get(key)
        if d is None:
            to_delete += [str(r["id"]) for r in rows]
            continue
        if len(rows) > 1:
            rows = sorted(rows, key=lambda r: (
                str(r["id"]) not in reviewed,
                _ts(r["created_at"], f"link {r['id']!r}", "created_at"),
                str(r["id"]),
            ))
        best, extras = rows[0], rows[1:]
        to_delete += [str(r["id"]) for r in extras]
        if best["rationale"] != d.rationale or (best.get("evidence") or []) != []:
            to_update.append((str(best["id"]), d))
        else:
            kept.append(str(best["id"]))
    to_insert = [d for key, d in want.items() if key not in groups]
    return to_insert, to_update, kept, to_delete


# Reading and writing Supabase -----------------------------------------------------

def _chunks(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def _fetch_existing(client, business_id: str) -> list[dict]:
    from canopy.verify import _all

    return _all(lambda a, b: client.table("links").select(LINK_COLUMNS)
                .eq("business_id", business_id).eq("basis", "derived")
                .order("id").range(a, b))


def _reviewed_ids(client, business_id: str, ids: list[str]) -> set[str]:
    from canopy.verify import _all

    out: set[str] = set()
    for chunk in _chunks(ids, DEFAULT_DELETE_CHUNK_SIZE):
        rows = _all(lambda a, b, c=chunk: client.table("reviews").select("target_id")
                    .eq("business_id", business_id).eq("target_kind", "link")
                    .in_("target_id", c).order("id").range(a, b))
        out |= {str(r["target_id"]) for r in rows}
    return out


def derive_links(business_id: str, *, client=None,
                 dry_run: bool = False) -> LinkResult:
    """Reconcile derived links for a business in the `links` table.

    Raises ValueError if business_id is blank and LookupError if no business
    with that id exists. Leaves `basis = 'judged'` rows untouched.
    """
    if not isinstance(business_id, str) or not business_id.strip():
        raise ValueError("business id must be a non-empty string")
    from canopy.verify import client_from_env, fetch_events

    if client is None:
        client = client_from_env(require_service_key=not dry_run)
    found = client.table("businesses").select("id").eq("id", business_id).execute().data
    if not found:
        raise LookupError(f"unknown business {business_id!r}")

    events = fetch_events(client, business_id)
    desired = derive_links_for_events(events)
    existing = _fetch_existing(client, business_id)
    wanted = {(d.from_event, d.to_event, d.kind) for d in desired}
    dups = _duplicate_ids(existing, wanted)
    reviewed = _reviewed_ids(client, business_id, dups) if dups else set()
    to_insert, to_update, kept, to_delete = plan_reconcile(desired, existing, reviewed)

    if not dry_run:
        rows = [{"business_id": business_id, "from_event": d.from_event, "to_event": d.to_event,
                 "kind": d.kind, "basis": "derived", "rationale": d.rationale, "evidence": []}
                for d in to_insert]
        for batch in _chunks(rows, DEFAULT_BATCH_SIZE):
            client.table("links").insert(batch).execute()
        for row_id, d in to_update:
            (client.table("links").update({"rationale": d.rationale, "evidence": []})
             .eq("id", row_id).eq("business_id", business_id).eq("basis", "derived")
             .execute())
        for chunk in _chunks(to_delete, DEFAULT_DELETE_CHUNK_SIZE):
            (client.table("links").delete().in_("id", chunk)
             .eq("business_id", business_id).eq("basis", "derived").execute())

    return LinkResult(events_read=len(events), derived=len(desired),
                      inserted=len(to_insert), updated=len(to_update),
                      kept=len(kept), removed=len(to_delete))


def judge_links(business_id: str) -> int:
    """Write LLM-judged links for a business (Phase 3, B10)."""
    raise NotImplementedError("Phase 3")
