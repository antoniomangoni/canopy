"""Rule-based classification of an event into an ontology action. Phase 2.

The converter already set the event's kind. These rules add Canopy's reading
of it: the business action, and whether a note is a commitment. Results go to
the classifications table, which can be rebuilt when the rules change; the
events themselves never change.

The spec is docs/specs/B5-ontology-rules.md. Deterministic: the same span or
event row always gets the same result.
"""

from __future__ import annotations

import json
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from canopy import spans as S
from canopy.links import GENERIC_REF_KEY, TYPED_REF_KEYS
from canopy.rules import Facts, GENERIC_RULES, Rule, check_unique_rules, load_rules, tool_matches
from canopy.spans import ACTIONS, KINDS, Span

__all__ = [
    "ACTIONS",
    "ClassifyResult",
    "DEFAULT_RULES",
    "Facts",
    "Rule",
    "classify",
    "classify_business",
    "classify_events",
    "facts_from_event",
    "facts_from_span",
    "plan_reconcile",
    "tool_matches",
]

DEFAULT_RULES: tuple[Rule, ...] = check_unique_rules(GENERIC_RULES)
REF_KEYS: tuple[str, ...] = (*TYPED_REF_KEYS, GENERIC_REF_KEY)

DEFAULT_BATCH_SIZE = 500
DEFAULT_DELETE_CHUNK_SIZE = 50
CLASSIFICATION_COLUMNS = "event_id,action,is_commitment,rule"


@dataclass(frozen=True)
class ClassifyResult:
    events_read: int          # events inspected for the business
    classified: int           # sparse rows with an action or commitment
    written: int              # rows upserted (new or changed; or would write on dry run)
    kept: int                 # existing rows already matching and left untouched
    removed: int              # stale rows deleted (or would delete on dry run)
    by_action: dict[str, int] # count per action across classified rows
    by_rule: dict[str, int]   # count per rule across classified rows


# Extracting Facts (no I/O) --------------------------------------------------------

def _opt_str(value: Any) -> str | None:
    if isinstance(value, str):
        s = value.strip()
        return s if s else None
    return None


def _norm_ref(value: Any) -> str | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return str(value)
    if isinstance(value, str):
        return value.strip() or None
    return None


def _build_facts(kind: Any, tool: Any, summary: Any, to_agent: Any, to_party: Any,
                 payload: dict[str, Any], parties: Mapping[str, str] | None,
                 label: str) -> Facts:
    if kind not in KINDS:
        raise ValueError(f"{label}: unknown kind {kind!r}")

    clean_tool = _opt_str(tool) or _opt_str(payload.get("tool"))
    clean_to_agent = _opt_str(to_agent)
    clean_to_party = _opt_str(to_party)

    # Subject and body come before summary so patterns match the agent's own
    # words first while still supporting minimal rows with summary only.
    # payload.result (what a read tool returned) is deliberately excluded.
    text_parts = [
        s for s in (payload.get("subject"), payload.get("text"), summary)
        if isinstance(s, str) and s
    ]
    text = "\n".join(text_parts)

    to_party_kind = (
        parties.get(clean_to_party)
        if parties is not None and clean_to_party is not None
        else None
    )
    pks: set[str] = set()
    if to_party_kind is not None:
        pks.add(to_party_kind)
    audience = payload.get("audience")
    if parties is not None and isinstance(audience, (list, tuple)):
        for member in audience:
            if isinstance(member, str) and member in parties:
                pks.add(parties[member])

    refs = tuple(
        nv for k in REF_KEYS
        if (nv := _norm_ref(payload.get(k))) is not None
    )
    raw_dir = payload.get("direction")
    direction = raw_dir if raw_dir in ("in", "out") else "out"
    raw_type = payload.get("type")
    note_type = _opt_str(raw_type) if kind == "note" else None

    return Facts(
        kind=kind,
        tool=clean_tool,
        text=text,
        to_agent=clean_to_agent,
        to_party=clean_to_party,
        to_party_kind=to_party_kind,
        party_kinds=frozenset(pks),
        refs=refs,
        direction=direction,
        note_type=note_type,
    )


def facts_from_span(span: Span, parties: Mapping[str, str] | None = None) -> Facts:
    """Extract Facts from an OpenTelemetry GenAI Span.

    Never reads `canopy.is_commitment`: rules are the sole source of truth.
    """
    a = span.attributes
    raw_payload = a.get(S.PAYLOAD)
    if raw_payload is None:
        payload: dict[str, Any] = {}
    elif isinstance(raw_payload, dict):
        payload = raw_payload
    else:
        raise ValueError(f"span {span.span_id!r}: {S.PAYLOAD} must be a dict")
    summary = a.get(S.SUMMARY)
    if not isinstance(summary, str):
        summary = payload.get("summary")
    return _build_facts(
        kind=a.get(S.KIND),
        tool=a.get(S.TOOL_NAME),
        summary=summary,
        to_agent=a.get(S.TO_AGENT),
        to_party=a.get(S.TO_PARTY),
        payload=payload,
        parties=parties,
        label=f"span {span.span_id!r}",
    )


def _event_payload(row: dict[str, Any], event_id: str) -> dict[str, Any]:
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


def facts_from_event(row: dict[str, Any], parties: Mapping[str, str] | None = None) -> Facts:
    """Extract Facts from a stored event row (`payload` dict or `payload_text` JSON)."""
    label_id = row.get("id", "<event>")
    payload = _event_payload(row, str(label_id))
    return _build_facts(
        kind=row.get("kind"),
        tool=payload.get("tool"),
        summary=payload.get("summary"),
        to_agent=row.get("to_agent_id"),
        to_party=row.get("to_party_id"),
        payload=payload,
        parties=parties,
        label=f"event {label_id!r}",
    )


# Pure classification (no I/O) -----------------------------------------------------

def _classify_facts(facts: Facts, rules: Sequence[Rule]) -> tuple[str | None, bool, str]:
    # Ontology invariants: outside inputs and visible reasoning are never
    # business actions or commitments, regardless of layered source rules.
    if facts.kind == "input":
        return (None, False, "generic.input")
    if facts.kind == "reasoning":
        return (None, False, "none")
    for rule in rules:
        if rule.matches(facts):
            is_commitment = bool(rule.is_commitment and facts.kind == "note")
            return (rule.action, is_commitment, rule.name)
    return (None, False, "none")


def classify(span: Span, parties: Mapping[str, str] | None = None,
             rules: Sequence[Rule] = DEFAULT_RULES) -> tuple[str | None, bool, str]:
    """Return `(action, is_commitment, rule)` for a Span.

    `parties` maps party id -> party kind (`owner`, `staff`, `customer`,
    `supplier`, `service`). `action` is `None` when no business action applies;
    `rule` names the rule that decided (or `'none'`).
    """
    checked = rules if rules is DEFAULT_RULES else check_unique_rules(rules)
    return _classify_facts(facts_from_span(span, parties), checked)


def classify_events(
    events: Iterable[dict[str, Any]],
    parties: Mapping[str, str],
    rules: Sequence[Rule] = DEFAULT_RULES,
) -> dict[str, tuple[str | None, bool, str]]:
    """Classify one business's event rows -> `{event_id: (action, is_commitment, rule)}`.

    Accepts rows shaped like `canopy.verify.fetch_events()` (`payload_text`) or
    rows carrying a parsed `payload` dict. Pure; reused by B9 for drift checks.
    """
    checked = rules if rules is DEFAULT_RULES else check_unique_rules(rules)
    out: dict[str, tuple[str | None, bool, str]] = {}
    business: str | None = None
    for pos, row in enumerate(events):
        raw_id = row.get("id")
        if not isinstance(raw_id, str) or not raw_id.strip():
            raise ValueError(f"event at position {pos}: id must be a non-empty string")
        event_id = raw_id
        if event_id in out:
            raise ValueError(f"event {event_id!r}: duplicate id")
        b = row.get("business_id")
        if b is not None:
            if business is None:
                business = b
            elif b != business:
                raise ValueError(
                    f"event {event_id!r}: business {b!r}, expected {business!r} "
                    "(events of one business only)"
                )
        out[event_id] = _classify_facts(facts_from_event(row, parties), checked)
    return out


# Reconciling (pure plan + Supabase I/O) -------------------------------------------

def plan_reconcile(
    business_id: str,
    desired: Mapping[str, tuple[str | None, bool, str]],
    existing: Iterable[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Diff sparse desired classifications against stored `classifications` rows.

    Returns `(to_upsert, kept_event_ids, to_delete_event_ids)`. Rows whose
    `(action, is_commitment, rule)` did not change are skipped so their
    `created_at` survives untouched.
    """
    by_id: dict[str, dict[str, Any]] = {str(r["event_id"]): r for r in existing}
    to_upsert: list[dict[str, Any]] = []
    kept: list[str] = []
    for event_id, (action, is_commitment, rule) in desired.items():
        cur = by_id.get(event_id)
        if cur is not None and (
            cur.get("action") == action
            and bool(cur.get("is_commitment")) == is_commitment
            and cur.get("rule") == rule
        ):
            kept.append(event_id)
        else:
            to_upsert.append({
                "event_id": event_id,
                "business_id": business_id,
                "action": action,
                "is_commitment": is_commitment,
                "rule": rule,
            })
    to_delete = [eid for eid in by_id if eid not in desired]
    return to_upsert, kept, to_delete


def _chunks(items: list[Any], size: int):
    for i in range(0, len(items), size):
        yield items[i : i + size]


def _counts(
    sparse: Mapping[str, tuple[str | None, bool, str]],
    rules: Sequence[Rule],
) -> tuple[dict[str, int], dict[str, int]]:
    action_counts = Counter(action or "none" for action, _, _ in sparse.values())
    rule_counts = Counter(rule for _, _, rule in sparse.values())
    ordered_actions = {a: action_counts[a] for a in (*ACTIONS, "none") if action_counts[a]}
    rule_order = {r.name: i for i, r in enumerate(rules)}
    ordered_rules = dict(
        sorted(rule_counts.items(), key=lambda kv: (rule_order.get(kv[0], len(rule_order)), kv[0]))
    )
    return ordered_actions, ordered_rules


def classify_business(
    business_id: str,
    *,
    rules_source: str | None = None,
    client=None,
    dry_run: bool = False,
) -> ClassifyResult:
    """Reconcile ontology classifications for `business_id` in `classifications`.

    Raises ValueError if `business_id` is blank or rules are invalid, and
    LookupError if `rules_source` or `business_id` does not exist.
    """
    if not isinstance(business_id, str) or not business_id.strip():
        raise ValueError("business id must be a non-empty string")
    rules = load_rules(rules_source)

    from canopy.verify import _all, client_from_env, fetch_events

    if client is None:
        client = client_from_env(require_service_key=not dry_run)
    found = client.table("businesses").select("id").eq("id", business_id).execute().data
    if not found:
        raise LookupError(f"unknown business {business_id!r}")

    party_rows = _all(lambda a, b: client.table("parties").select("id,kind")
                      .eq("business_id", business_id).order("id").range(a, b))
    parties = {r["id"]: r["kind"] for r in party_rows}
    events = fetch_events(client, business_id)

    all_results = classify_events(events, parties, rules)
    sparse = {
        eid: res for eid, res in all_results.items()
        if res[0] is not None or res[1]
    }
    existing = _all(lambda a, b: client.table("classifications").select(CLASSIFICATION_COLUMNS)
                    .eq("business_id", business_id).order("event_id").range(a, b))
    to_upsert, kept, to_delete = plan_reconcile(business_id, sparse, existing)

    if not dry_run:
        for batch in _chunks(to_upsert, DEFAULT_BATCH_SIZE):
            client.table("classifications").upsert(batch, on_conflict="event_id").execute()
        for chunk in _chunks(to_delete, DEFAULT_DELETE_CHUNK_SIZE):
            (client.table("classifications").delete().in_("event_id", chunk)
             .eq("business_id", business_id).execute())

    by_action, by_rule = _counts(sparse, rules)
    return ClassifyResult(
        events_read=len(events),
        classified=len(sparse),
        written=len(to_upsert),
        kept=len(kept),
        removed=len(to_delete),
        by_action=by_action,
        by_rule=by_rule,
    )
