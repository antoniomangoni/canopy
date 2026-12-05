"""Reading the record for flag rules, and writing their flags in place.

Shared by every flag rule (docs/specs/B8-flags.md). A rule computes the flags
it wants as FlagSpecs; replace_flags() reconciles the `flags` rows of that rule
with them, matching on event_ids. A flag on the same events keeps its row (a
changed summary is updated in place), so its id, pinned head and reviews
survive a rerun (reviews.target_id has no foreign
key, so deleting a reviewed flag would silently orphan its reviews).
"""

from __future__ import annotations

import json
from collections.abc import Iterable, Set as AbstractSet
from dataclasses import dataclass
from datetime import datetime, timezone

DEFAULT_BATCH_SIZE = 500
DEFAULT_DELETE_CHUNK_SIZE = 50
FLAG_COLUMNS = "id,event_ids,summary,created_at"


@dataclass(frozen=True)
class FlagSpec:
    event_ids: tuple[str, ...]   # in seq order
    summary: str


@dataclass(frozen=True)
class FlagResult:
    rule: str
    found: int      # flags the rule produced
    inserted: int
    updated: int    # rows whose summary changed, rewritten in place
    kept: int
    removed: int


# Reading ------------------------------------------------------------------------

def load_events(client, business_id: str) -> list[dict]:
    """The business's events in seq order, each with `payload` as a dict."""
    from canopy.verify import fetch_events

    out = []
    for row in fetch_events(client, business_id):
        row = dict(row)
        text = row.pop("payload_text", None)
        if "payload" not in row:
            row["payload"] = json.loads(text) if isinstance(text, str) else {}
        out.append(row)
    return out


def load_parties(client, business_id: str) -> list[dict]:
    """The business's outside parties: id, kind, name."""
    from canopy.verify import _all

    return _all(lambda a, b: client.table("parties").select("id,kind,name")
                .eq("business_id", business_id).order("id").range(a, b))


def load_commitments(client, business_id: str) -> set[str]:
    """Ids of the events classified as commitments."""
    from canopy.verify import _all

    rows = _all(lambda a, b: client.table("classifications").select("event_id")
                .eq("business_id", business_id).eq("is_commitment", True)
                .order("event_id").range(a, b))
    return {str(r["event_id"]) for r in rows}


def load_link_status(client, business_id: str) -> list[dict]:
    """The business's links with their review status (v_links): from_event,
    to_event, kind, basis, status."""
    from canopy.verify import _all

    return _all(lambda a, b: client.table("v_links")
                .select("from_event,to_event,kind,basis,status")
                .eq("business_id", business_id).order("link_id").range(a, b))


# Planning (pure) ------------------------------------------------------------------

def _key(event_ids: Iterable) -> tuple[str, ...]:
    """A flag's natural key within one business and rule: its events, in order."""
    return tuple(str(i) for i in event_ids)


def _created(row: dict) -> datetime:
    value = row.get("created_at")
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if not isinstance(value, datetime):
        return datetime.min.replace(tzinfo=timezone.utc)
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _dedupe(desired: Iterable[FlagSpec]) -> dict[tuple[str, ...], FlagSpec]:
    want: dict[tuple[str, ...], FlagSpec] = {}
    for spec in desired:
        want.setdefault(_key(spec.event_ids), spec)  # the first flag on these events wins
    return want


def plan_flags(desired: Iterable[FlagSpec], existing: Iterable[dict],
               reviewed: AbstractSet[str] = frozenset()
               ) -> tuple[list[FlagSpec], list[tuple[str, FlagSpec]], list[str], list[str]]:
    """Partition the flags a rule wants against its existing rows.

    Returns (to_insert, to_update: [(row_id, FlagSpec)], kept_ids, to_delete_ids).
    Rows match by event_ids. A matched row whose summary differs is updated in
    place. Among rows on the same events, the one kept is a reviewed one if
    any, then the oldest, then the lowest id; the rest are deleted.
    """
    want = _dedupe(desired)
    groups: dict[tuple[str, ...], list[dict]] = {}
    for row in existing:
        groups.setdefault(_key(row["event_ids"]), []).append(row)

    to_update: list[tuple[str, FlagSpec]] = []
    kept: list[str] = []
    to_delete: list[str] = []
    for key, rows in groups.items():
        rows = sorted(rows, key=lambda r: (str(r["id"]) not in reviewed, _created(r),
                                           str(r["id"])))
        spec = want.get(key)
        if spec is None:
            to_delete += [str(r["id"]) for r in rows]
            continue
        best, extras = rows[0], rows[1:]
        to_delete += [str(r["id"]) for r in extras]
        if best["summary"] == spec.summary:
            kept.append(str(best["id"]))
        else:
            to_update.append((str(best["id"]), spec))
    to_insert = [spec for key, spec in want.items() if key not in groups]
    return to_insert, to_update, kept, to_delete


# Writing --------------------------------------------------------------------------

def _chunks(items: list, size: int):
    for i in range(0, len(items), size):
        yield items[i:i + size]


def _reviewed_ids(client, business_id: str, ids: list[str]) -> set[str]:
    from canopy.verify import _all

    out: set[str] = set()
    for chunk in _chunks(ids, DEFAULT_DELETE_CHUNK_SIZE):
        rows = _all(lambda a, b, c=chunk: client.table("reviews").select("target_id")
                    .eq("business_id", business_id).eq("target_kind", "flag")
                    .in_("target_id", c).order("id").range(a, b))
        out |= {str(r["target_id"]) for r in rows}
    return out


def replace_flags(business_id: str, rule: str, desired: Iterable[FlagSpec], *,
                  client=None, dry_run: bool = False) -> FlagResult:
    """Make the business's flags of this rule match `desired`, in place.

    Inserts new flags first, then deletes stale ones, so the rule never has an
    empty moment. Touches only rows with this rule. Raises ValueError for a
    blank business or rule and LookupError for an unknown business.
    """
    if not isinstance(business_id, str) or not business_id.strip():
        raise ValueError("business id must be a non-empty string")
    if not isinstance(rule, str) or not rule.strip():
        raise ValueError("rule must be a non-empty string")
    from canopy.verify import _all, client_from_env

    if client is None:
        client = client_from_env(require_service_key=not dry_run)
    found = client.table("businesses").select("id").eq("id", business_id).execute().data
    if not found:
        raise LookupError(f"unknown business {business_id!r}")

    desired = list(desired)
    existing = _all(lambda a, b: client.table("flags").select(FLAG_COLUMNS)
                    .eq("business_id", business_id).eq("rule", rule)
                    .order("id").range(a, b))
    want = _dedupe(desired)
    counts: dict[tuple[str, ...], int] = {}
    for r in existing:
        k = _key(r["event_ids"])
        counts[k] = counts.get(k, 0) + 1
    dup_ids = [str(r["id"]) for r in existing
               if counts[_key(r["event_ids"])] > 1 and _key(r["event_ids"]) in want]
    reviewed = _reviewed_ids(client, business_id, dup_ids) if dup_ids else set()
    to_insert, to_update, kept, to_delete = plan_flags(desired, existing, reviewed)

    if not dry_run:
        rows = [{"business_id": business_id, "rule": rule,
                 "event_ids": list(s.event_ids), "summary": s.summary} for s in to_insert]
        for batch in _chunks(rows, DEFAULT_BATCH_SIZE):
            client.table("flags").insert(batch).execute()
        for row_id, spec in to_update:
            (client.table("flags").update({"summary": spec.summary}).eq("id", row_id)
             .eq("business_id", business_id).eq("rule", rule).execute())
        for chunk in _chunks(to_delete, DEFAULT_DELETE_CHUNK_SIZE):
            (client.table("flags").delete().in_("id", chunk)
             .eq("business_id", business_id).eq("rule", rule).execute())

    return FlagResult(rule=rule, found=len(want), inserted=len(to_insert),
                      updated=len(to_update), kept=len(kept), removed=len(to_delete))
