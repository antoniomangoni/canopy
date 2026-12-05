"""Auditor check: re-walk the hash chain outside the database.

Reads the raw event rows, recomputes every hash in Python the way
canopy_event_hash() does, and compares the result with verify_chain(), so the
record is not the only witness to its own integrity. It also checks that every
head pinned by a flag, link or review, and every head cited from outside
(`--head`), is still in the chain: a log rewritten and re-chained end to end
passes the walk, but loses the heads that were cited before the rewrite.

Problems are returned as a list, each naming the business, the seq and the rule
that failed. Nothing is raised for a broken record.

The drift check (docs/specs/B9-drift-check.md) then recomputes the derived
tables (classifications, derived links, flags) from the events in memory and
reports every stored row that differs.
"""

from __future__ import annotations

import hashlib
import importlib
import inspect
import json
import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Iterable

HASH_VERSION = 2

EVENT_COLUMNS = (
    "id,business_id,seq,agent_id,ts,recorded_at,kind,model,to_agent_id,to_party_id,"
    "entry_point,origin_party_id,otel_trace_id,otel_span_id,prev_hash,hash,"
    "payload_text:payload::text"
)
PAGE = 1000


# Rendering ---------------------------------------------------------------------

def _numeric(d: Decimal) -> str:
    if not d.is_finite():
        raise ValueError(f"jsonb has no {d}")
    if d.is_zero():
        d = abs(d)  # numeric has no negative zero
    return format(d, "f")


def _key(k: str) -> tuple[int, bytes]:
    b = k.encode()
    return (len(b), b)


def jsonb_text(value: Any) -> str:
    """Render a JSON value exactly as Postgres renders jsonb as text.

    Object keys are ordered by byte length, then bytes; separators are ", " and
    ": "; numbers are written in full, never with an exponent. Parse Postgres
    output with parse_float=Decimal to keep a number's written scale (1.50).
    """
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False)
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        return _numeric(Decimal(repr(value)))
    if isinstance(value, Decimal):
        return _numeric(value)
    if isinstance(value, dict):
        items = sorted(value.items(), key=lambda kv: _key(kv[0]))
        return "{" + ", ".join(f"{jsonb_text(k)}: {jsonb_text(v)}" for k, v in items) + "}"
    if isinstance(value, (list, tuple)):
        return "[" + ", ".join(jsonb_text(v) for v in value) + "]"
    raise TypeError(f"not a JSON value: {type(value).__name__}")


def parse_jsonb(text: str) -> Any:
    """Parse Postgres jsonb text without losing how its numbers are written."""
    return json.loads(text, parse_float=Decimal)


def utc_text(ts: str | datetime) -> str:
    """A timestamp as canopy_event_hash writes it: UTC, microseconds, Z."""
    if isinstance(ts, str):
        ts = datetime.fromisoformat(ts)
    return ts.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")


def event_hash(row: dict) -> str:
    """The hash canopy_event_hash() gives this row. `payload` is a parsed value,
    or `payload_text` is Postgres's text for it."""
    payload = row["payload"] if "payload" in row else parse_jsonb(row["payload_text"])
    obj = {
        "v": HASH_VERSION,
        "prev_hash": row["prev_hash"],
        "id": row["id"],
        "business_id": row["business_id"],
        "seq": row["seq"],
        "agent_id": row["agent_id"],
        "ts": utc_text(row["ts"]),
        "recorded_at": utc_text(row["recorded_at"]),
        "kind": row["kind"],
        "model": row["model"],
        "to_agent_id": row["to_agent_id"],
        "to_party_id": row["to_party_id"],
        "entry_point": row["entry_point"],
        "origin_party_id": row["origin_party_id"],
        "otel_trace_id": row["otel_trace_id"],
        "otel_span_id": row["otel_span_id"],
        "payload": payload,
    }
    return hashlib.sha256(jsonb_text(obj).encode()).hexdigest()


# Checking (no I/O) ----------------------------------------------------------------

def _problem(business_id: str, seq: int | None, rule: str, detail: str) -> dict:
    return {"business_id": business_id, "seq": seq, "rule": rule, "detail": detail}


def check_chain(business_id: str, rows: Iterable[dict]) -> tuple[list[dict], list[str]]:
    """Walk one business's events in seq order. Returns the problems found and
    the recomputed hash of every event, in order."""
    problems: list[dict] = []
    hashes: list[str] = []
    prev: str | None = None
    for n, row in enumerate(rows, start=1):
        seq = row["seq"]
        if seq != n:
            problems.append(_problem(business_id, seq, "seq", f"expected seq {n}"))
        if row["prev_hash"] != prev:
            problems.append(_problem(business_id, seq, "prev_hash",
                                     "does not match the previous event's hash"))
        recomputed = event_hash(row)
        if row["hash"] != recomputed:
            problems.append(_problem(business_id, seq, "hash",
                                     f"stored {row['hash'][:12]}…, recomputed {recomputed[:12]}…"))
        hashes.append(recomputed)
        prev = row["hash"]
    return problems, hashes


def check_heads(business_id: str, hashes: Iterable[str], pinned: Iterable[dict],
                cited: Iterable[str] = ()) -> list[dict]:
    """Every pinned head ({source, row_id, head_hash}) and every cited head must
    be a hash the chain has had."""
    known = set(hashes)
    problems = [
        _problem(business_id, None, "pinned_head",
                 f"{p['source']} {p['row_id']} pinned {p['head_hash'][:12]}…, not in the chain")
        for p in pinned if p["head_hash"] is not None and p["head_hash"] not in known
    ]
    problems += [
        _problem(business_id, None, "cited_head", f"{h[:12]}… is not in the chain")
        for h in cited if h not in known
    ]
    return problems


# Drift (no I/O) ------------------------------------------------------------------

@dataclass
class Stored:
    """A business's derived rows as read from the tables."""
    classifications: list[dict] = field(default_factory=list)  # event_id, action, is_commitment, rule
    derived_links: list[dict] = field(default_factory=list)    # id, from_event, to_event, kind
    flags: list[dict] = field(default_factory=list)            # id, rule, event_ids
    # Review status of every link (v_links: from_event, to_event, kind, basis,
    # status): a person's decision, not derived, so rules that trace links read it.
    link_status: list[dict] = field(default_factory=list)


def _cls_text(c: tuple) -> str:
    action, is_commitment, rule = c
    return f"{action or 'no action'}{', commitment' if is_commitment else ''} ({rule})"


def _find_kwargs(find, available: dict) -> dict | None:
    """The keyword arguments find() names from `available`, or None if it needs
    one that is unavailable (None)."""
    kwargs = {}
    for name, param in inspect.signature(find).parameters.items():
        if name in available:
            if available[name] is None:
                return None
            kwargs[name] = available[name]
        elif param.default is inspect.Parameter.empty and param.kind not in (
                param.VAR_POSITIONAL, param.VAR_KEYWORD):
            return None
    return kwargs


def check_drift(business_id: str, events: list[dict], parties: list[dict],
                stored: Stored, *, as_of: datetime | None = None,
                rules: dict[str, str] | None = None) -> tuple[list[dict], dict]:
    """Recompute classifications, derived links and flags from `events` (seq
    order, each with `payload` or `payload_text`) the way classify, link and
    flag would, and compare them with `stored`. Returns the problems and a
    summary of what was compared. `rules` defaults to canopy.flags.RULES."""
    from canopy.links import derive_links_for_events
    from canopy.ontology import classify_events

    if rules is None:
        from canopy.flags import RULES as rules
    as_of = as_of or datetime.now(timezone.utc)
    seq_of = {str(e["id"]): e["seq"] for e in events}
    problems: list[dict] = []
    summary: dict = {"classifications": 0, "derived_links": 0, "flags": {}, "skipped_rules": []}

    def by_seq(event_id: str):
        return (seq_of.get(event_id, 0), event_id)

    def seq_text(event_id: str) -> str:
        return str(seq_of.get(event_id, event_id))

    def err(layer: str, e: Exception) -> None:
        problems.append(_problem(business_id, None, "drift_error", f"{layer}: {e}"))

    # Classifications: only the sparse rows classify_business stores.
    commitment_ids: set[str] | None = None
    try:
        kinds = {p["id"]: p["kind"] for p in parties}
        recomputed = {str(eid): res for eid, res in classify_events(events, kinds).items()
                      if res[0] is not None or res[1]}
    except ValueError as e:
        err("classifications", e)
    else:
        commitment_ids = {eid for eid, res in recomputed.items() if res[1]}
        have = {str(r["event_id"]): (r["action"], bool(r["is_commitment"]), r["rule"])
                for r in stored.classifications}
        for eid in sorted(set(recomputed) | set(have), key=by_seq):
            want, got = recomputed.get(eid), have.get(eid)
            if want == got:
                continue
            if got is None:
                detail = f"missing: recomputed {_cls_text(want)}"
            elif want is None:
                detail = f"unexpected: stored {_cls_text(got)}"
            else:
                detail = f"stored {_cls_text(got)}, recomputed {_cls_text(want)}"
            problems.append(_problem(business_id, seq_of.get(eid), "drift_classification", detail))
        summary["classifications"] = len(recomputed)

    # Derived links, by (from_event, to_event, kind); the rationale is wording.
    try:
        want_links = {(l.from_event, l.to_event, l.kind) for l in derive_links_for_events(events)}
    except ValueError as e:
        err("derived links", e)
    else:
        have_links = {(str(r["from_event"]), str(r["to_event"]), r["kind"])
                      for r in stored.derived_links}
        for state, keys in (("missing", want_links - have_links),
                            ("unexpected", have_links - want_links)):
            for f, t, kind in sorted(keys, key=lambda k: (by_seq(k[1]), by_seq(k[0]), k[2])):
                problems.append(_problem(business_id, seq_of.get(t), "drift_link",
                                         f"{state}: {kind} from seq {seq_text(f)} "
                                         f"to seq {seq_text(t)}"))
        summary["derived_links"] = len(want_links)

    # Flags, rule by rule, by their sorted event_ids; the summary is wording.
    # Commitments are the recomputed ones, so a bad classification is reported once.
    available = {"events": events, "parties": parties,
                 "commitment_ids": commitment_ids, "as_of": as_of,
                 "stored_links": stored.link_status}
    for rule, module_path in rules.items():
        try:
            find = importlib.import_module(module_path).find
        except (ImportError, AttributeError):
            summary["skipped_rules"].append(rule)
            continue
        kwargs = _find_kwargs(find, available)
        if kwargs is None:  # it needs the commitments, and classifying failed
            summary["skipped_rules"].append(rule)
            continue
        try:
            specs = find(**kwargs)
        except NotImplementedError:
            summary["skipped_rules"].append(rule)
            continue
        except ValueError as e:
            err(f"flags {rule}", e)
            continue
        want_flags = {tuple(sorted(str(i) for i in s.event_ids)) for s in specs}
        have_flags = {tuple(sorted(str(i) for i in r["event_ids"]))
                      for r in stored.flags if r["rule"] == rule}
        for state, keys in (("missing", want_flags - have_flags),
                            ("unexpected", have_flags - want_flags)):
            for ids in sorted(keys):
                seqs = ", ".join(seq_text(i) for i in sorted(ids, key=by_seq))
                problems.append(_problem(business_id, None, "drift_flag",
                                         f"{rule}: {state} flag on seq {seqs}"))
        summary["flags"][rule] = len(want_flags)
    return problems, summary


# Reading from Supabase ------------------------------------------------------------

def client_from_env(require_service_key: bool = False):
    """A Supabase client from SUPABASE_URL and SUPABASE_SERVICE_KEY. For reading
    (all verify does) SUPABASE_ANON_KEY will do; a writer passes
    require_service_key=True so it never falls back to the anon key."""
    from supabase import create_client

    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_SERVICE_KEY")
    if not key and not require_service_key:
        key = os.environ.get("SUPABASE_ANON_KEY")
    if not url or not key:
        raise RuntimeError("set SUPABASE_URL and SUPABASE_SERVICE_KEY (see .env.example)")
    return create_client(url, key)


def _all(query_for_range) -> list[dict]:
    out: list[dict] = []
    while True:
        page = query_for_range(len(out), len(out) + PAGE - 1).execute().data
        out += page
        if len(page) < PAGE:
            return out


def fetch_events(client, business_id: str) -> list[dict]:
    return _all(lambda a, b: client.table("events").select(EVENT_COLUMNS)
                .eq("business_id", business_id).order("seq").range(a, b))


def fetch_pinned(client, business_id: str) -> list[dict]:
    pinned = []
    for table in ("flags", "links", "reviews"):
        rows = _all(lambda a, b, t=table: client.table(t).select("id,head_hash")
                    .eq("business_id", business_id).order("id").range(a, b))
        pinned += [{"source": table, "row_id": str(r["id"]), "head_hash": r["head_hash"]}
                   for r in rows]
    return pinned


def fetch_parties(client, business_id: str) -> list[dict]:
    return _all(lambda a, b: client.table("parties").select("id,kind,name")
                .eq("business_id", business_id).order("id").range(a, b))


def fetch_stored(client, business_id: str) -> Stored:
    """The business's stored classifications, derived links, flags and link review status."""
    from canopy.flags.store import load_link_status

    return Stored(
        classifications=_all(lambda a, b: client.table("classifications")
                             .select("event_id,action,is_commitment,rule")
                             .eq("business_id", business_id).order("event_id").range(a, b)),
        derived_links=_all(lambda a, b: client.table("links").select("id,from_event,to_event,kind")
                           .eq("business_id", business_id).eq("basis", "derived")
                           .order("id").range(a, b)),
        flags=_all(lambda a, b: client.table("flags").select("id,rule,event_ids")
                   .eq("business_id", business_id).order("id").range(a, b)),
        link_status=load_link_status(client, business_id),
    )


def _with_payload(rows: list[dict]) -> list[dict]:
    """Rows with `payload` parsed once from `payload_text`, as the writers read
    them (flags.store.load_events). A payload that doesn't parse keeps its text,
    so each recompute reports it as a drift_error."""
    out = []
    for row in rows:
        row = dict(row)
        if "payload" not in row and isinstance(row.get("payload_text"), str):
            try:
                row["payload"] = json.loads(row["payload_text"])
                del row["payload_text"]
            except json.JSONDecodeError:
                pass
        out.append(row)
    return out


@dataclass
class Report:
    businesses: list[dict] = field(default_factory=list)
    problems: list[dict] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def verify(business_id: str | None = None, heads: Iterable[str] = (), client=None, *,
           drift: bool = True) -> Report:
    """Re-walk each business's chain in Python, check pinned and cited heads, and
    compare with verify_chain(). A cited head must be in the named business, or
    in some business when none is named. With drift (the default), also
    recompute the derived tables and report rows that differ (check_drift)."""
    client = client or client_from_env()
    heads = list(heads)
    if business_id:
        ids = [business_id]
    else:
        ids = [b["id"] for b in client.table("businesses").select("id").order("id").execute().data]

    report = Report()
    found_heads: set[str] = set()
    for b in ids:
        rows = fetch_events(client, b)
        problems, hashes = check_chain(b, rows)
        problems += check_heads(b, hashes, fetch_pinned(client, b))
        found_heads |= set(hashes) & set(heads)

        first_bad = min((p["seq"] for p in problems if p["seq"] is not None), default=None)
        db = client.rpc("verify_chain", {"p_business_id": b}).execute().data
        db = db[0] if db else {"ok": True, "first_bad_seq": None, "events_checked": 0}
        agrees = (db["ok"] == (first_bad is None) and db["first_bad_seq"] == first_bad
                  and db["events_checked"] == len(rows))
        if not agrees:
            problems.append(_problem(b, first_bad, "disagrees_with_verify_chain",
                                     f"verify_chain says ok={db['ok']}, first_bad_seq="
                                     f"{db['first_bad_seq']}, events_checked={db['events_checked']}"))
        drift_summary = None
        if drift:
            drift_problems, drift_summary = check_drift(
                b, _with_payload(rows), fetch_parties(client, b), fetch_stored(client, b))
            problems += drift_problems
        report.businesses.append({
            "business_id": b, "events_checked": len(rows), "first_bad_seq": first_bad,
            "head": rows[-1]["hash"] if rows else None, "agrees_with_verify_chain": agrees,
            "drift_checked": drift, "drift": drift_summary,
        })
        report.problems += problems

    scope = business_id or "any business"
    report.problems += [_problem(scope, None, "cited_head", f"{h[:12]}… is not in the chain")
                        for h in heads if h not in found_heads]
    return report
