"""Spans -> rows in the events table, plus the business, its agents and parties.

The spec is docs/specs/B3-ingest.md. Everything is validated before anything is
written, because the log is append-only and a half-loaded run cannot be
removed. Rows go in through the SQL function ingest_events() in ts order, so
seq follows time; the database sets seq, recorded_at, prev_hash and hash, and
skips a span already loaded (same business, otel trace id and span id), so
re-running is safe. Actions and commitments are not set here: `classify` writes
them to the classifications table.
"""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import timezone
from typing import Any

from canopy.spans import (
    AGENT_ID, ENTRY_POINT, KIND, KINDS, ORIGIN, PAYLOAD, REQUEST_MODEL, RESPONSE_MODEL,
    SUMMARY, TO_AGENT, TO_PARTY, TOOL_CALL_ID, TOOL_NAME, Business, Span,
)

DEFAULT_BATCH_SIZE = 500

# Span attributes ingest maps to a column or a reserved payload key. Every other
# attribute is kept under payload["attributes"].
CONSUMED = (
    AGENT_ID, KIND, RESPONSE_MODEL, REQUEST_MODEL, TO_AGENT, TO_PARTY, ENTRY_POINT,
    ORIGIN, SUMMARY, TOOL_NAME, TOOL_CALL_ID, PAYLOAD,
)
RESERVED_PAYLOAD_KEYS = ("summary", "tool", "tool_call_id", "parent_span_id", "attributes")


@dataclass(frozen=True)
class IngestResult:
    sent: int       # spans given
    inserted: int   # new events written
    skipped: int    # already loaded (same trace and span id)
    late: int       # inserted with a ts earlier than an event already in the log


class IngestError(ValueError):
    """Validation failed; nothing was written. `.problems` lists every problem found."""

    def __init__(self, problems: list[str]):
        self.problems = list(problems)
        n = len(self.problems)
        super().__init__(f"{n} problem(s):\n" + "\n".join(f"  {p}" for p in self.problems))


# Validation helpers ---------------------------------------------------------------

def _blank(v: Any) -> bool:
    return not isinstance(v, str) or not v.strip()


def _nul_problem(value: Any, path: str = "") -> str | None:
    """The first place a NUL byte or a non-string dict key appears, if any."""
    if isinstance(value, str):
        return f"NUL byte in {path or 'value'}" if "\x00" in value else None
    if isinstance(value, dict):
        for k, v in value.items():
            if not isinstance(k, str):
                return f"non-string key {k!r} in {path or 'payload'}"
            if "\x00" in k:
                return f"NUL byte in a key of {path or 'payload'}"
            found = _nul_problem(v, f"{path}.{k}" if path else k)
            if found:
                return found
    elif isinstance(value, (list, tuple)):
        for i, v in enumerate(value):
            found = _nul_problem(v, f"{path}[{i}]")
            if found:
                return found
    return None


def _check_business(business: Business) -> list[str]:
    where = f"business {business.id!r}"
    problems: list[str] = []
    if _blank(business.id):
        problems.append(f"{where}: id: empty")
    if _blank(business.name):
        problems.append(f"{where}: name: empty")
    for what, members in (("agent", business.agents), ("party", business.parties)):
        seen: set[str] = set()
        for m in members:
            if _blank(m.id):
                problems.append(f"{where}: {what} id: empty")
            if _blank(m.name):
                problems.append(f"{where}: {what} {m.id!r} name: empty")
            if m.id in seen:
                problems.append(f"{where}: {what} id: {m.id!r} appears twice")
            seen.add(m.id)
    strings = [business.id, business.name]
    for a in business.agents:
        strings += [a.id, a.name, a.role, a.model]
    for p in business.parties:
        strings += [p.id, p.name]
    if any(isinstance(s, str) and "\x00" in s for s in strings):
        problems.append(f"{where}: NUL byte in a business, agent or party field")
    return problems


def _attr(attrs: dict, key: str) -> Any:
    """An attribute's value; explicit None is the same as unset."""
    return attrs.get(key)


def _in(value: Any, ids: set[str]) -> bool:
    return isinstance(value, str) and value in ids


def _row(business: Business, agent_ids: set[str], party_ids: set[str],
         span: Span) -> tuple[dict, list[str]]:
    """One span's event row, and the problems found in it."""
    problems: list[str] = []
    a = span.attributes
    sid = span.span_id

    def bad(rule: str, detail: str) -> None:
        problems.append(f"span {sid!r}: {rule}: {detail}")

    if _blank(span.trace_id):
        bad("trace_id", "empty")
    if _blank(span.span_id):
        bad("span_id", "empty")

    agent = _attr(a, AGENT_ID)
    if _blank(agent):
        bad("agent", f"{AGENT_ID} is required")
    elif not _in(agent, agent_ids):
        bad("agent", f"{agent!r} is not an agent of {business.id!r}")

    ts = span.start_time
    if ts.tzinfo is None or ts.utcoffset() is None:
        bad("ts", "start_time has no time zone")

    kind = _attr(a, KIND)
    if kind not in KINDS:
        bad("kind", f"{kind!r} is not one of {', '.join(KINDS)}")
    is_input = kind == "input"

    model = _attr(a, RESPONSE_MODEL)
    if model is None:
        model = _attr(a, REQUEST_MODEL)
    if model is not None and not isinstance(model, str):
        bad("model", "must be a string")
    if model is not None and is_input:
        bad("model", "an input has no model")

    to_agent, to_party = _attr(a, TO_AGENT), _attr(a, TO_PARTY)
    if to_agent is not None and not _in(to_agent, agent_ids):
        bad("to_agent", f"{to_agent!r} is not an agent of {business.id!r}")
    if to_party is not None and not _in(to_party, party_ids):
        bad("to_party", f"{to_party!r} is not a party of {business.id!r}")
    if to_agent is not None and to_party is not None:
        bad("recipient", f"{TO_AGENT} and {TO_PARTY} cannot both be set")

    entry_point, origin = _attr(a, ENTRY_POINT), _attr(a, ORIGIN)
    if is_input:
        if _blank(entry_point):
            bad("entry_point", "an input needs an entry point")
        if origin is None:
            bad("origin", "an input needs an origin")
        elif not _in(origin, party_ids):
            bad("origin", f"{origin!r} is not a party of {business.id!r}")
    else:
        if entry_point is not None:
            bad("entry_point", "only an input has an entry point")
        if origin is not None:
            bad("origin", "only an input has an origin")

    source_payload = _attr(a, PAYLOAD)
    if source_payload is None:
        source_payload = {}
    if not isinstance(source_payload, dict):
        bad("payload", f"{PAYLOAD} must be a dict, not {type(source_payload).__name__}")
        source_payload = {}
    payload = dict(source_payload)
    for key in RESERVED_PAYLOAD_KEYS:
        if key in payload:
            bad("payload", f"{PAYLOAD} cannot use the reserved key {key!r}")

    summary = _attr(a, SUMMARY)
    if _blank(summary):
        bad("summary", f"{SUMMARY} is required")
    else:
        payload["summary"] = summary
    for key, value in (("tool", _attr(a, TOOL_NAME)), ("tool_call_id", _attr(a, TOOL_CALL_ID)),
                       ("parent_span_id", span.parent_span_id)):
        if value is None:
            continue
        if _blank(value):
            bad(key, "must be a non-empty string when set")
        else:
            payload[key] = value

    consumed = set(CONSUMED)
    extra = {k: v for k, v in a.items() if k not in consumed}
    if extra:
        payload["attributes"] = extra

    found = _nul_problem(payload)
    if found:
        bad("payload", found)
    else:
        try:
            json.dumps(payload, allow_nan=False)
        except (TypeError, ValueError) as e:
            bad("payload", f"not plain JSON: {e}")

    row = {
        "business_id": business.id,
        "agent_id": agent,
        "ts": ts.astimezone(timezone.utc).isoformat(),  # discarded if ts was naive
        "kind": kind,
        "model": model,
        "to_agent_id": to_agent,
        "to_party_id": to_party,
        "entry_point": entry_point,
        "origin_party_id": origin,
        "otel_trace_id": span.trace_id,
        "otel_span_id": span.span_id,
        "payload": payload,
    }
    for col in ("agent_id", "kind", "model", "to_agent_id", "to_party_id", "entry_point",
                "origin_party_id", "otel_trace_id", "otel_span_id"):
        if isinstance(row[col], str) and "\x00" in row[col]:
            bad(col, "NUL byte")
    return row, problems


# Public ---------------------------------------------------------------------------

def event_rows(business: Business, spans: Iterable[Span]) -> list[dict]:
    """Validate and map spans to JSON-ready event rows, sorted by ts (stable).
    Pure; raises IngestError listing every problem."""
    problems = _check_business(business)
    agent_ids = {x.id for x in business.agents}
    party_ids = {x.id for x in business.parties}

    keyed: list[tuple[Any, dict]] = []
    seen: set[tuple[str, str]] = set()
    for span in spans:
        row, span_problems = _row(business, agent_ids, party_ids, span)
        key = (span.trace_id, span.span_id)
        if key in seen:
            span_problems.append(f"span {span.span_id!r}: duplicate: trace {span.trace_id!r} "
                                 "and span id appear twice")
        seen.add(key)
        problems += span_problems
        keyed.append((span.start_time, row))

    if problems:
        raise IngestError(problems)
    keyed.sort(key=lambda kv: kv[0])  # stable: equal times keep their given order
    return [row for _, row in keyed]


def ingest(business: Business, spans: Iterable[Span], client=None,
           batch_size: int = DEFAULT_BATCH_SIZE) -> IngestResult:
    """Upsert the business, agents and parties, then append the events in ts order."""
    if batch_size < 1:
        raise ValueError(f"batch_size must be at least 1, not {batch_size}")
    rows = event_rows(business, spans)

    if client is None:
        from canopy.verify import client_from_env
        client = client_from_env(require_service_key=True)

    client.table("businesses").upsert(
        {"id": business.id, "name": business.name}, on_conflict="id").execute()
    if business.agents:
        client.table("agents").upsert(
            [{"business_id": business.id, "id": x.id, "name": x.name, "role": x.role,
              "model": x.model} for x in business.agents],
            on_conflict="business_id,id").execute()
    if business.parties:
        client.table("parties").upsert(
            [{"business_id": business.id, "id": x.id, "name": x.name, "kind": x.kind}
             for x in business.parties],
            on_conflict="business_id,id").execute()

    inserted = late = 0
    for i in range(0, len(rows), batch_size):
        batch = rows[i:i + batch_size]
        counts = client.rpc("ingest_events",
                            {"p_business_id": business.id, "p_events": batch}).execute().data[0]
        inserted += counts["inserted"]
        late += counts["late"]

    return IngestResult(sent=len(rows), inserted=inserted, skipped=len(rows) - inserted, late=late)
