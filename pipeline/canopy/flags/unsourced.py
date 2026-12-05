"""Flag 1: unsourced action. Phase 2 (B7).

An agent action that traces back to no input, or to something an agent
created, rather than to an input with an outside origin (GLOSSARY.md). The
spec is docs/specs/B7-unsourced-action.md.

find() is pure and reused by the drift check (B9). It classifies the events
and derives their links in memory (B5's classify_events, B6's
derive_links_for_events), so it needs neither `canopy classify` nor
`canopy link` to have run; stored links only add reviews and judged links.
run() loads one business through canopy.flags.store, calls find() and rebuilds
the rule's flags in place with store.replace_flags().
"""

from __future__ import annotations

import json
from collections import deque
from collections.abc import Iterable, Sequence

from canopy.ontology import DEFAULT_RULES, classify_events
from canopy.rules import Rule

RULE = "unsourced_action"
SOURCED_ACTIONS = frozenset({"pay", "spend", "commit_to_party"})
TRACE_KINDS = frozenset({"acts_on", "follows", "triggers"})
_NOUN = {"pay": "payment", "spend": "payment", "commit_to_party": "order"}


def _display(name: object, fallback: str) -> str:
    """A party's name without its "(role)", or the id with a capital letter."""
    text = name.split(" (")[0].strip() if isinstance(name, str) else ""
    return text or fallback[:1].upper() + fallback[1:]


def _edges(events: list[dict], stored_links: Iterable[dict]) -> set[tuple[str, str]]:
    """(from, to) pairs a trace may follow: links whose status is, or would be,
    confirmed. Derived links are recomputed from the events, less any whose
    stored row was dismissed; judged links count only once confirmed."""
    from canopy.links import derive_links_for_events

    dismissed: set[tuple[str, str, str]] = set()
    edges: set[tuple[str, str]] = set()
    for link in stored_links:
        key = (str(link["from_event"]), str(link["to_event"]), link["kind"])
        if link["basis"] == "derived" and link.get("status") == "dismissed":
            dismissed.add(key)
        elif (link["basis"] == "judged" and link.get("status") == "confirmed"
              and link["kind"] in TRACE_KINDS):
            edges.add(key[:2])
    for link in derive_links_for_events(events):
        if link.kind in TRACE_KINDS and (link.from_event, link.to_event, link.kind) not in dismissed:
            edges.add((link.from_event, link.to_event))
    return edges


def _trace(action: str, rests_on: dict[str, set[str]], by_id: dict[str, dict]
           ) -> set[str] | None:
    """Every event the action rests on, or None if any of them is an input
    with an outside origin (the action is sourced)."""
    reached: set[str] = set()
    queue = deque([action])
    while queue:
        for prior in rests_on.get(queue.popleft(), ()):
            if prior in reached or prior == action or prior not in by_id:
                continue
            row = by_id[prior]
            if row.get("kind") == "input" and row.get("origin_party_id"):
                return None
            reached.add(prior)
            queue.append(prior)
    return reached


def _summary(row: dict, action: str, ends_at: list[dict], names: dict[str, object]) -> str:
    agent = _display(None, row.get("agent_id") or "the agent")
    party = row.get("to_party_id")
    to = f" to {_display(names.get(party), party)}" if party else ""
    text = f"{agent}'s {_NOUN[action]}{to} traces back to no input."
    if ends_at:
        parts: list[str] = []
        for r in ends_at:
            if r.get("kind") == "input":
                part = "an input with no origin"
            else:
                kind = str(r.get("kind", "event")).replace("_", " ")
                part = f"{_display(None, r.get('agent_id') or 'an agent')}'s {kind}"
            if part not in parts:
                parts.append(part)
        text += f" The trace ends at {', '.join(parts)}."
    return text


def find(events: Iterable[dict], parties: Iterable[dict] = (),
         stored_links: Iterable[dict] = (), *, rules: Sequence[Rule] = DEFAULT_RULES) -> list:
    """Unsourced actions in one business's events.

    An event classified as pay, spend or commit_to_party is sourced when a walk
    back along its links (acts_on, follows, triggers; any depth) reaches an
    input with an origin party. Otherwise it is one flag on the action and
    every event the walk reached, in seq order. `stored_links` are rows of
    v_links (from_event, to_event, kind, basis, status). Returns
    store.FlagSpec values ordered by the action's seq.
    """
    from canopy.flags.store import FlagSpec

    rows = []
    for pos, row in enumerate(events):
        row = dict(row)
        if not isinstance(row.get("payload"), dict):
            text = row.get("payload_text")
            row["payload"] = json.loads(text) if isinstance(text, str) else {}
        row.setdefault("seq", pos)
        rows.append(row)
    if not rows:
        return []
    party_rows = list(parties)
    names = {p["id"]: p.get("name") for p in party_rows}
    kinds = {p["id"]: p.get("kind") for p in party_rows}

    actions = {eid: a for eid, (a, _, _) in classify_events(rows, kinds, rules).items()
               if a in SOURCED_ACTIONS}
    by_id = {str(r["id"]): r for r in rows}
    rests_on: dict[str, set[str]] = {}
    for frm, to in _edges(rows, stored_links):
        rests_on.setdefault(to, set()).add(frm)

    found = []
    for eid, action in actions.items():
        reached = _trace(eid, rests_on, by_id)
        if reached is None:
            continue
        row = by_id[eid]
        evidence = sorted((by_id[i] for i in reached | {eid}), key=lambda r: r["seq"])
        summary = _summary(row, action, [r for r in evidence if str(r["id"]) != eid], names)
        found.append((row["seq"], FlagSpec(event_ids=tuple(str(r["id"]) for r in evidence),
                                           summary=summary)))
    return [spec for _, spec in sorted(found, key=lambda f: f[0])]


def run(business_id: str, *, client=None, dry_run: bool = False):
    """Rebuild unsourced_action flags for a business; returns a store.FlagResult."""
    from canopy.flags import store

    if client is None:
        from canopy.verify import client_from_env

        client = client_from_env(require_service_key=not dry_run)
    desired = find(store.load_events(client, business_id),
                   store.load_parties(client, business_id),
                   store.load_link_status(client, business_id))
    return store.replace_flags(business_id, RULE, desired, client=client, dry_run=dry_run)
