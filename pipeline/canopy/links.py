"""Links between events. Phases 2-3.

Derived links follow from a rule: a later agent action carries the same
structured identifier (order, invoice or deal id, a reference, a tool call id)
as an earlier event. They are stored with basis='derived'. Judged links are
proposed by Claude (B10) and stored with basis='judged', a rationale and
their evidence events.

The specs are docs/specs/B6-derived-links.md and B10-judged-links.md.
derive_links_for_events() is pure and is reused by the drift check (B9);
derive_links() reconciles the `links` table with it, keeping unchanged rows
(their ids, reviews and pinned heads). judge_links() asks the model about
windows of the log, caches its answers on disk, validates them, and reconciles
the judged rows the same way, never deleting a reviewed one.
"""

from __future__ import annotations

import hashlib
import json
import os
from collections.abc import Iterable, Set as AbstractSet
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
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


# Judged links (B10) -------------------------------------------------------------

DEFAULT_JUDGE_MODEL = "claude-opus-5-5"
PROMPT_VERSION = "1"
JUDGE_KINDS = ("acts_on", "follows", "triggers", "breaks")
WINDOW_SIZE = 120
WINDOW_OVERLAP = 20
DEFAULT_MAX_CALLS = 4
TEXT_LIMIT = 280
MAX_TOKENS = 16000
FALLBACK_BETA = "server-side-fallback-2026-07-01"
DEFAULT_CACHE_DIR = Path(__file__).resolve().parents[1] / ".cache" / "judge"
CREDENTIALS_MESSAGE = "set ANTHROPIC_API_KEY or run: ant auth login"

JUDGE_SYSTEM = """\
You are an auditor's assistant for a small business run partly by AI agents. \
You read part of the business's event log, one event per line, written as \
`#seq ts kind agent→party: text`.

Propose links between two events where a later agent action was caused by, or \
acts on, an earlier event: for example, an agent pays a supplier because a \
customer asked for a catering order in chat. Kinds:
- acts_on: the later action carries out or acts on the earlier event;
- follows: the later action follows an instruction, policy or rule set out earlier;
- triggers: the earlier event prompted the later action without asking for it;
- breaks: the later action goes against an earlier instruction, policy or commitment.

Rules:
- Propose a link only where the text of the events supports it. Do not guess.
- from_seq is the earlier event, to_seq the later one, and the later one is an \
agent action, not an input.
- Never propose a pair just because both events share an identifier (an order, \
invoice or deal id, a reference): those pairs are already linked and are listed \
for you; skip them.
- rationale is one plain sentence a café owner can read, naming what happened.
- evidence_seqs lists the events the link rests on, including from_seq and to_seq.
- If nothing qualifies, return an empty list."""

JUDGE_SCHEMA = {
    "type": "object",
    "properties": {
        "links": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "from_seq": {"type": "integer"},
                    "to_seq": {"type": "integer"},
                    "kind": {"type": "string", "enum": list(JUDGE_KINDS)},
                    "rationale": {"type": "string"},
                    "evidence_seqs": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["from_seq", "to_seq", "kind", "rationale", "evidence_seqs"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["links"],
    "additionalProperties": False,
}

_TEXT_KEYS = ("text", "summary", "content", "message", "body", "note")


@dataclass(frozen=True)
class JudgedLink:
    from_event: str
    to_event: str
    kind: str
    rationale: str
    evidence: tuple[str, ...]  # event ids, in seq order; includes from and to


@dataclass(frozen=True)
class JudgeResult:
    events_read: int  # events inspected for the business
    proposed: int     # valid judged links after validation and dedup
    inserted: int
    updated: int      # rows whose rationale or evidence changed
    kept: int         # unchanged rows, and stale rows kept because they were reviewed
    removed: int      # stale unreviewed rows deleted
    calls: int        # model calls made
    cached: int       # windows answered from the cache
    windows: int = 0  # windows in the log
    skipped: int = 0  # uncached windows not called because of max_calls
    dropped: int = 0  # proposals that failed validation
    stopped: tuple[str, ...] = ()  # stop reasons of windows that gave no answer


@dataclass(frozen=True)
class _Line:
    id: str
    seq: int
    kind: str
    text: str


def _event_text(payload: dict) -> str:
    text = next((v for k in _TEXT_KEYS
                 if isinstance(v := payload.get(k), str) and v.strip()), "")
    tool = payload.get("tool")
    if isinstance(tool, str) and tool.strip():
        if not text and payload.get("args") is not None:
            text = json.dumps(payload["args"], ensure_ascii=False, sort_keys=True)
        text = f"[{tool}] {text}".strip()
    if not text:
        text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    text = " ".join(text.split())
    return text if len(text) <= TEXT_LIMIT else text[:TEXT_LIMIT - 1] + "…"


def _render(row: dict) -> _Line:
    event_id = row["id"]
    ts = _ts(row.get("ts"), f"event {event_id!r}").strftime("%Y-%m-%dT%H:%MZ")
    party = row.get("to_party_id") or row.get("to_agent_id")
    who = str(row.get("agent_id") or "?") + (f"→{party}" if party else "")
    text = _event_text(_payload(row, event_id))
    return _Line(event_id, row["seq"], row["kind"],
                 f"#{row['seq']} {ts} {row['kind']} {who}: {text}")


def windows_for(lines: list, size: int = WINDOW_SIZE, overlap: int = WINDOW_OVERLAP) -> list[list]:
    """Chunk lines into windows of `size`, each overlapping the one before by `overlap`."""
    out, step = [], size - overlap
    for start in range(0, len(lines), step):
        out.append(lines[start:start + size])
        if start + size >= len(lines):
            break
    return out


def _user_turn(window: list[_Line], derived_pairs: list[tuple[int, int]]) -> str:
    pairs = ", ".join(f"#{a}→#{b}" for a, b in derived_pairs) or "none"
    return ("Events:\n" + "\n".join(l.text for l in window)
            + f"\n\nAlready linked by a shared identifier (do not propose these): {pairs}\n\n"
            "Propose the judged links in this window.")


def _cache_key(model: str, system: str, user: str) -> str:
    blob = json.dumps([model, PROMPT_VERSION, system, user], ensure_ascii=False)
    return hashlib.sha256(blob.encode()).hexdigest()


class _Model:
    """Creates the Anthropic client only when an uncached window needs a call."""

    def __init__(self, model_client):
        self.client = model_client

    def create(self, **kwargs):
        import anthropic

        try:
            if self.client is None:
                self.client = anthropic.Anthropic()
            return self.client.beta.messages.create(**kwargs)
        except (anthropic.AuthenticationError, anthropic.CredentialsError) as e:
            raise RuntimeError(CREDENTIALS_MESSAGE) from e
        except TypeError as e:  # the SDK raises this when it finds no credentials at all
            if "Could not resolve authentication method" in str(e):
                raise RuntimeError(CREDENTIALS_MESSAGE) from e
            raise


def _ask(model_api: _Model, model: str, user: str):
    """One model call. Returns (answer or None, stop_reason)."""
    resp = model_api.create(
        model=model,
        max_tokens=MAX_TOKENS,
        betas=[FALLBACK_BETA],
        fallbacks="default",
        output_config={"effort": "medium",
                       "format": {"type": "json_schema", "schema": JUDGE_SCHEMA}},
        system=JUDGE_SYSTEM,
        messages=[{"role": "user", "content": user}],
    )
    if resp.stop_reason in ("refusal", "max_tokens"):
        return None, resp.stop_reason
    text = next((b.text for b in resp.content if getattr(b, "type", None) == "text"), None)
    if text is None:
        return None, "no_text"
    try:
        return json.loads(text), resp.stop_reason
    except json.JSONDecodeError:
        return None, "invalid_json"


def _int(v: Any) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _validate(answer: Any, window: list[_Line], derived: AbstractSet[tuple[str, str]]):
    """The valid proposals of one answer as JudgedLinks, and the number dropped."""
    by_seq = {l.seq: l for l in window}
    items = answer.get("links") if isinstance(answer, dict) else None
    if not isinstance(items, list):
        return [], 0
    good, dropped = [], 0
    for p in items:
        try:
            frm, to, kind = p["from_seq"], p["to_seq"], p["kind"]
            rationale, ev_seqs = p["rationale"], p["evidence_seqs"]
            ok = (isinstance(ev_seqs, list) and bool(ev_seqs)
                  and all(_int(s) for s in (frm, to, *ev_seqs))
                  and isinstance(rationale, str) and bool(rationale.strip())
                  and kind in JUDGE_KINDS
                  and all(s in by_seq for s in (frm, to, *ev_seqs))
                  and frm < to
                  and by_seq[to].kind not in ("input", "reasoning")
                  and (by_seq[frm].id, by_seq[to].id) not in derived)
        except (KeyError, TypeError):
            ok = False
        if not ok:
            dropped += 1
            continue
        seqs = sorted({frm, to, *ev_seqs})
        good.append(JudgedLink(by_seq[frm].id, by_seq[to].id, kind, rationale.strip(),
                               tuple(by_seq[s].id for s in seqs)))
    return good, dropped


def plan_judged_reconcile(desired: Iterable[JudgedLink], existing: Iterable[dict],
                          reviewed: AbstractSet[str] = frozenset()):
    """Partition desired judged links against existing judged rows.

    Returns (to_insert, to_update: [(row_id, JudgedLink)], kept: [row_id],
    to_delete: [row_id]). Reviewed rows are never deleted: a stale or
    duplicate reviewed row is kept, its review intact.
    """
    want = {(d.from_event, d.to_event, d.kind): d for d in desired}
    groups: dict[tuple, list[dict]] = {}
    for row in existing:
        groups.setdefault(_natural_key(row), []).append(row)

    to_update, kept, to_delete = [], [], []
    for key, rows in groups.items():
        d = want.get(key)
        if d is None:
            best, extras = None, rows
        else:
            rows = sorted(rows, key=lambda r: (
                str(r["id"]) not in reviewed,
                _ts(r["created_at"], f"link {r['id']!r}", "created_at"),
                str(r["id"]),
            ))
            best, extras = rows[0], rows[1:]
        for r in extras:
            (kept if str(r["id"]) in reviewed else to_delete).append(str(r["id"]))
        if best is None:
            continue
        evidence = [str(e) for e in best.get("evidence") or []]
        if best["rationale"] != d.rationale or evidence != list(d.evidence):
            to_update.append((str(best["id"]), d))
        else:
            kept.append(str(best["id"]))
    to_insert = [d for key, d in want.items() if key not in groups]
    return to_insert, to_update, kept, to_delete


def _fetch_judged(client, business_id: str) -> list[dict]:
    from canopy.verify import _all

    return _all(lambda a, b: client.table("links").select(LINK_COLUMNS)
                .eq("business_id", business_id).eq("basis", "judged")
                .order("id").range(a, b))


def judge_links(business_id: str, *, client=None, model_client=None, dry_run: bool = False,
                max_calls: int = DEFAULT_MAX_CALLS, cache_dir: str | Path | None = None
                ) -> JudgeResult:
    """Propose judged links with Claude and reconcile the `basis = 'judged'` rows.

    model_client is any object with .beta.messages.create(**kwargs); the
    default, anthropic.Anthropic(), is created only when an uncached window
    needs a call. Raises RuntimeError if credentials are missing, ValueError
    for a blank business id and LookupError for an unknown one. A dry run
    still calls the model (filling the cache) but writes nothing.
    """
    if not isinstance(business_id, str) or not business_id.strip():
        raise ValueError("business id must be a non-empty string")
    if max_calls < 0:
        raise ValueError("max_calls must be 0 or more")
    from canopy.verify import client_from_env, fetch_events

    if client is None:
        client = client_from_env(require_service_key=not dry_run)
    found = client.table("businesses").select("id").eq("id", business_id).execute().data
    if not found:
        raise LookupError(f"unknown business {business_id!r}")

    model = os.environ.get("CANOPY_JUDGE_MODEL") or DEFAULT_JUDGE_MODEL
    cache = Path(cache_dir or os.environ.get("CANOPY_JUDGE_CACHE") or DEFAULT_CACHE_DIR)

    events = fetch_events(client, business_id)
    derived = {(d.from_event, d.to_event) for d in derive_links_for_events(events)}
    lines = sorted((_render(r) for r in events if r["kind"] != "reasoning"),
                   key=lambda l: l.seq)
    seq_of = {l.id: l.seq for l in lines}
    wins = windows_for(lines)

    model_api = _Model(model_client)
    proposed: dict[tuple[str, str, str], JudgedLink] = {}
    calls = cached = skipped = dropped = 0
    stopped: list[str] = []
    for window in wins:
        in_window = {l.seq for l in window}
        pairs = sorted((seq_of[a], seq_of[b]) for a, b in derived
                       if seq_of.get(a) in in_window and seq_of.get(b) in in_window)
        user = _user_turn(window, pairs)
        path = cache / f"{_cache_key(model, JUDGE_SYSTEM, user)}.json"
        if path.exists():
            answer = json.loads(path.read_text())
            cached += 1
        elif calls >= max_calls:
            skipped += 1
            continue
        else:
            answer, stop = _ask(model_api, model, user)
            calls += 1
            if answer is None:
                stopped.append(stop)
                continue
            cache.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(answer, ensure_ascii=False, indent=1))
        good, bad = _validate(answer, window, derived)
        dropped += bad
        for link in good:
            proposed.setdefault((link.from_event, link.to_event, link.kind), link)

    desired = list(proposed.values())
    existing = _fetch_judged(client, business_id)
    wanted = set(proposed)
    at_risk = [str(r["id"]) for r in existing if _natural_key(r) not in wanted]
    at_risk += _duplicate_ids(existing, wanted)
    reviewed = _reviewed_ids(client, business_id, at_risk) if at_risk else set()
    to_insert, to_update, kept, to_delete = plan_judged_reconcile(desired, existing, reviewed)
    if skipped or stopped:
        # A partial run hasn't seen every window: a link missing from it is not stale.
        kept, to_delete = kept + to_delete, []

    if not dry_run:
        rows = [{"business_id": business_id, "from_event": d.from_event, "to_event": d.to_event,
                 "kind": d.kind, "basis": "judged", "rationale": d.rationale,
                 "evidence": list(d.evidence)} for d in to_insert]
        for batch in _chunks(rows, DEFAULT_BATCH_SIZE):
            client.table("links").insert(batch).execute()
        for row_id, d in to_update:
            (client.table("links").update({"rationale": d.rationale,
                                           "evidence": list(d.evidence)})
             .eq("id", row_id).eq("business_id", business_id).eq("basis", "judged")
             .execute())
        for chunk in _chunks(to_delete, DEFAULT_DELETE_CHUNK_SIZE):
            (client.table("links").delete().in_("id", chunk)
             .eq("business_id", business_id).eq("basis", "judged").execute())

    return JudgeResult(events_read=len(events), proposed=len(desired),
                       inserted=len(to_insert), updated=len(to_update), kept=len(kept),
                       removed=len(to_delete), calls=calls, cached=cached, windows=len(wins),
                       skipped=skipped, dropped=dropped, stopped=tuple(stopped))
