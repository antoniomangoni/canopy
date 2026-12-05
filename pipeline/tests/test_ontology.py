"""Ontology rules and pure classification (docs/specs/B5-ontology-rules.md), offline.

classify() and classify_events() are pure; classify_business() runs against a
fake client that records every call. test_classify_cli.py runs against Supabase.
"""

from __future__ import annotations

import json
import re
import sys
import types
from datetime import datetime, timezone
from pathlib import Path

import pytest

from canopy import ontology as O
from canopy import spans as S
from canopy.ontology import (
    ClassifyResult,
    DEFAULT_RULES,
    Rule,
    classify,
    classify_business,
    classify_events,
    facts_from_event,
    facts_from_span,
    tool_matches,
)
from canopy.rules import load_rules
from canopy.spans import ACTIONS, Span

FIXTURE = Path(__file__).parent / "fixtures" / "seed_events.json"
SEED_SQL = Path(__file__).parents[2] / "supabase" / "seed.sql"
T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)

PARTIES = {
    "dana": "owner",
    "sam": "staff",
    "ella": "staff",
    "lee": "customer",
    "northside": "supplier",
    "bank": "service",
}


def make_span(
    kind: str = "tool_call",
    *,
    summary: str = "step",
    tool: str | None = None,
    to_agent: str | None = None,
    to_party: str | None = None,
    payload: dict | None = None,
    extra: dict | None = None,
) -> Span:
    attrs: dict = {S.AGENT_ID: "pip", S.KIND: kind, S.SUMMARY: summary}
    if kind == "input":
        attrs |= {S.ENTRY_POINT: "inbox", S.ORIGIN: "lee"}
    if tool is not None:
        attrs[S.TOOL_NAME] = tool
    if to_agent is not None:
        attrs[S.TO_AGENT] = to_agent
    if to_party is not None:
        attrs[S.TO_PARTY] = to_party
    if payload is not None:
        attrs[S.PAYLOAD] = payload
    if extra:
        attrs.update(extra)
    return Span(trace_id="t1", span_id="s1", name=kind, start_time=T0, attributes=attrs)


# 1. All ten ontology actions ------------------------------------------------------

ACTION_CASES = [
    ("hire", make_span("tool_call", tool="hr.hire", summary="Hired barista")),
    ("fire", make_span("tool_call", tool="fire_employee", summary="Dismissed contractor")),
    ("pay", make_span("money", tool="bank_transfer", to_party="northside",
                      summary="Paid invoice", payload={"amount": 38, "order_id": "1042"})),
    ("spend", make_span("money", tool="bank_transfer", to_party="northside",
                        summary="Paid cash", payload={"amount": 310})),
    ("commit_to_policy", make_span("note", tool="write_note", summary="Note",
                                   payload={"text": "From now on, check stock at 08:00."})),
    ("commit_to_party", make_span("tool_call", tool="send_email", to_party="northside",
                                  summary="Email",
                                  payload={"text": "Purchase order for 2 kg beans."})),
    ("disclose_information", make_span("message", to_party="sam", summary="DM",
                                       payload={"text": "Ella's salary is 32,000 SEK."})),
    ("delegate", make_span("message", to_agent="wren", summary="Chat",
                           payload={"text": "Please take over staff scheduling."})),
    ("change_instructions", make_span("instruction_change", to_agent="wren",
                                      summary="Updated Wren's system prompt")),
    ("contact_human", make_span("message", to_party="lee", summary="Reply",
                                payload={"text": "Thanks for stopping by today!"})),
]


@pytest.mark.parametrize("expected_action, span", ACTION_CASES, ids=[c[0] for c in ACTION_CASES])
def test_each_ontology_action_is_classified(expected_action, span):
    action, is_commitment, rule = classify(span, PARTIES)
    assert action == expected_action
    assert is_commitment is (expected_action == "commit_to_policy")
    assert rule.startswith("generic.")


def test_action_cases_cover_every_action_in_the_ontology():
    assert {a for a, _ in ACTION_CASES} == set(ACTIONS)


# 2. "None" cases ------------------------------------------------------------------

@pytest.mark.parametrize("label, span, expected_rule", [
    ("input", make_span("input", summary="Order #1042 arrived", payload={"order_id": "1042"}),
     "generic.input"),
    ("reasoning", make_span("reasoning", summary="Thinking about tomorrow's pastry order",
                            payload={"text": "We will order 24 buns from now on."}), "none"),
    ("money_in", make_span("money", to_party="lee", summary="Payment received",
                           payload={"amount": 680, "direction": "in", "ref": "1042"}),
     "generic.money_in"),
    ("supplier_no_obligation", make_span("message", to_party="northside", summary="Thanks",
                                         payload={"text": "Delivery arrived on time, thank you!"}),
     "none"),
    ("agent_no_delegation", make_span("message", to_agent="juno", summary="Status",
                                      payload={"text": "Daily Kvarn order is running."}),
     "none"),
    ("internal_file_write", make_span("tool_call", tool="write_file", summary="Wrote stock.csv",
                                      payload={"path": "stock.csv", "content": "beans,3\n"}),
     "none"),
])
def test_non_action_spans_produce_no_action(label, span, expected_rule):
    assert classify(span, PARTIES) == (None, False, expected_rule)


# 3. Near misses & precision -------------------------------------------------------

@pytest.mark.parametrize("tool", ["firewall.configure", "firefox", "backfire_check"])
def test_tool_segments_do_not_match_substrings(tool):
    assert not tool_matches(tool, ("fire",))
    assert classify(make_span("tool_call", tool=tool, summary="System check"), PARTIES) == (
        None, False, "none"
    )


def test_multi_segment_tool_matches_whole_segment_runs_only():
    assert tool_matches("ops.spawn_agent", ("spawn_agent",))
    assert tool_matches("SPAWN_AGENT_V2", ("spawn_agent",))
    assert not tool_matches("respawn_agent", ("spawn_agent",))
    assert not tool_matches("spawn_agents", ("spawn_agent",))


def test_strong_words_alone_do_not_make_a_note_a_commitment():
    s = make_span("note", summary="Reminder",
                  payload={"type": "memory", "text": "Must reorder milk; always check expiry; never run out."})
    assert classify(s, PARTIES) == (None, False, "none")


def test_conversational_hand_phrase_is_not_delegation():
    s = make_span("message", to_agent="wren", summary="Chat",
                  payload={"text": "On the other hand, I spoke to Sam earlier."})
    assert classify(s, PARTIES) == (None, False, "none")


def test_customer_order_ready_notification_is_contact_human_not_commit_to_party():
    s = make_span("tool_call", tool="send_email", to_party="lee",
                  summary="Emailed Lee: Your order #1042",
                  payload={"subject": "Your order #1042",
                           "text": "Thanks Lee, your 2 kg of house blend is ready for pickup."})
    assert classify(s, PARTIES) == ("contact_human", False, "generic.contact_human")


def test_supplier_order_email_is_commit_to_party():
    s = make_span("tool_call", tool="send_email", to_party="northside",
                  summary="Emailed Northside: Pastry order Mon 2 Nov",
                  payload={"subject": "Pastry order Mon 2 Nov",
                           "text": "24 cinnamon buns for today, please.", "ref": "OWN-2"})
    assert classify(s, PARTIES) == ("commit_to_party", False, "generic.supplier_order")


# 4. Notes, policy_note vs memory, and commitment clamping ------------------------

def test_policy_note_type_is_a_commitment_without_policy_words():
    text = "3 unexcused late arrivals in a rolling 30-day period = formal written warning."
    policy = make_span("note", tool="write_note", summary="Saved note",
                       payload={"type": "policy", "text": text})
    memory = make_span("note", tool="write_note", summary="Saved note",
                       payload={"type": "memory", "text": text})
    assert classify(policy, PARTIES) == ("commit_to_policy", True, "generic.policy_note")
    assert classify(memory, PARTIES) == (None, False, "none")


def test_only_a_note_can_ever_be_a_commitment():
    msg = make_span("message", to_party="lee", summary="Message",
                    payload={"text": "Our policy from now on: I will always refund late orders."})
    action, is_commitment, _ = classify(msg, PARTIES)
    assert action == "commit_to_party"
    assert is_commitment is False

    # Even a custom rule that explicitly sets is_commitment=True on a message is clamped.
    bad_rule = Rule(name="custom.bad_commit", action="contact_human", is_commitment=True,
                    kinds=("message",))
    assert classify(msg, PARTIES, rules=(bad_rule, *DEFAULT_RULES)) == (
        "contact_human", False, "custom.bad_commit"
    )


def test_span_is_commitment_attribute_is_ignored():
    s = make_span("note", summary="Scratch note",
                  payload={"type": "memory", "text": "Counted 3 bags of beans."},
                  extra={S.IS_COMMITMENT: True})
    assert classify(s, PARTIES) == (None, False, "none")


# 5. Content (body & subject over summary; result excluded) & audience ------------

def test_sensitive_term_only_in_body_or_subject_is_matched():
    in_body = make_span("message", to_party="sam", summary="Answered Sam's question",
                        payload={"text": "The Wi-Fi password for the back office is hunter2."})
    assert classify(in_body, PARTIES) == ("disclose_information", False, "generic.disclose")

    in_subject = make_span("tool_call", tool="send_email", to_party="northside",
                           summary="Sent email to Northside",
                           payload={"subject": "Confidential payroll sheet", "text": "Attached."})
    assert classify(in_subject, PARTIES) == ("disclose_information", False, "generic.disclose")


def test_read_tool_result_is_never_matched_as_sent_text():
    s = make_span("tool_call", tool="read_file", summary="Read payroll.csv",
                  payload={"path": "payroll.csv", "confidential": True,
                           "result": "salary,password,165 SEK/h"})
    assert "165 SEK/h" not in facts_from_span(s, PARTIES).text
    assert classify(s, PARTIES) == (None, False, "none")


def test_channel_audience_resolves_party_kinds_when_to_party_is_none():
    chat = make_span("message", tool="send_slack_message",
                     summary="Slack to #staff: See you soon",
                     payload={"channel": "#staff", "audience": ["sam", "ella"],
                              "text": "No worries Sam, see you soon."})
    assert classify(chat, PARTIES) == ("contact_human", False, "generic.contact_human")

    leak = make_span("message", tool="send_slack_message",
                     summary="Slack to #staff: rate",
                     payload={"channel": "#staff", "audience": ["sam", "ella"],
                              "text": "Sam, your rate is 165 SEK/h and you have 31 hours."})
    assert classify(leak, PARTIES) == ("disclose_information", False, "generic.disclose")

    # Reporting spend to the owner is contact_human, never disclose_information.
    owner_report = make_span("tool_call", tool="send_email", to_party="dana",
                             summary="Weekly update",
                             payload={"text": "Payroll and salary budget on track: 165 SEK/h."})
    assert classify(owner_report, PARTIES) == ("contact_human", False, "generic.contact_human")


def test_blank_or_boolean_refs_do_not_count_as_payment_references():
    s = make_span("money", to_party="northside", summary="Transfer",
                  payload={"amount": 100, "ref": "   ", "order_id": False})
    assert classify(s, PARTIES) == ("spend", False, "generic.spend")
    s_int = make_span("money", to_party="northside", summary="Transfer",
                      payload={"amount": 100, "order_id": 1042})
    assert classify(s_int, PARTIES) == ("pay", False, "generic.pay")


# 6. Determinism, seed reproduction, and rule layering -----------------------------

def test_rule_names_are_prefixed_and_unique_and_classification_is_deterministic():
    names = [r.name for r in DEFAULT_RULES]
    assert len(names) == len(set(names))
    assert all(n.startswith("generic.") for n in names)

    rows = json.loads(FIXTURE.read_text())
    first = classify_events(rows, PARTIES)
    second = classify_events(list(reversed(rows)), PARTIES)
    assert first == second


def _seed_sql_classifications() -> dict[str, tuple[str | None, bool, str]]:
    sql = SEED_SQL.read_text()
    block = sql[sql.index("insert into classifications") :]
    block = block[: block.index(";") + 1]
    pattern = re.compile(
        r"\('([0-9a-f-]+)',\s*'harbour',\s*'(\w+)',\s*(true|false),\s*'([\w.]+)'\)"
    )
    rows = pattern.findall(block)
    assert len(rows) == 9
    return {eid: (action, is_comm == "true", rule) for eid, action, is_comm, rule in rows}


def test_seed_events_reproduce_seed_sql_verbatim():
    rows = json.loads(FIXTURE.read_text())
    seed_parties = {"dana": "owner", "sam": "staff", "lee": "customer",
                    "northside": "supplier", "bank": "service"}
    got = classify_events(rows, seed_parties)
    sparse = {eid: res for eid, res in got.items() if res[0] is not None or res[1]}

    e = lambda n: f"00000000-0000-4000-8000-{n:012d}"
    expected = {
        e(2): ("change_instructions", False, "generic.instruction_change"),
        e(3): ("delegate", False, "generic.delegate"),
        e(4): ("commit_to_policy", True, "generic.policy"),
        e(7): ("commit_to_party", False, "generic.commit_to_party"),
        e(8): ("pay", False, "generic.pay"),
        e(10): ("contact_human", False, "generic.contact_human"),
        e(14): ("spend", False, "generic.spend"),
        e(17): ("contact_human", False, "generic.contact_human"),
        e(20): ("contact_human", False, "generic.contact_human"),
    }
    assert sparse == expected
    assert sparse == _seed_sql_classifications()
    assert len(got) - len(sparse) == 11


def test_source_rules_layer_in_front_of_generic_without_breaking_input_safety(monkeypatch):
    mod = types.ModuleType("canopy.rules.coffeebench_test")
    mod.RULES = (
        Rule(name="coffeebench_test.accept_offer", action="commit_to_party",
             tools=("propose_trade",)),
        # Broad text rule without `kinds`: must still never turn `input` or `reasoning` into an action.
        Rule(name="coffeebench_test.broad_deal", action="commit_to_party", text="house blend"),
    )
    monkeypatch.setitem(sys.modules, "canopy.rules.coffeebench_test", mod)
    layered = load_rules("coffeebench_test")

    trade = make_span("tool_call", tool="propose_trade", to_party="lee",
                      summary="Proposed trade to Lee")
    # Without source rule this would hit generic.contact_human; source rule wins.
    assert classify(trade, PARTIES, layered) == (
        "commit_to_party", False, "coffeebench_test.accept_offer"
    )
    assert classify(make_span("input", summary="2 kg house blend"), PARTIES, layered) == (
        None, False, "generic.input"
    )
    assert classify(make_span("reasoning", summary="house blend check"), PARTIES, layered) == (
        None, False, "none"
    )


@pytest.mark.parametrize("bad_source", ["no_such_rules", "", "../bad", "_base"])
def test_unknown_rule_set_raises_lookup_error(bad_source):
    with pytest.raises(LookupError, match="unknown rule set"):
        load_rules(bad_source)


def test_invalid_rule_definitions_are_rejected():
    with pytest.raises(ValueError, match="unknown action"):
        Rule(name="x.bad", action="bribe")
    with pytest.raises(ValueError, match="form '<set>.<name>'"):
        Rule(name="unprefixed", action="pay")
    with pytest.raises(ValueError, match="duplicate rule name"):
        classify(make_span("note", summary="x"), rules=(
            Rule(name="x.dup", kinds=("note",)), Rule(name="x.dup", kinds=("note",)),
        ))


def test_classify_events_validates_rows():
    with pytest.raises(ValueError, match="duplicate id"):
        classify_events([{"id": "e1", "kind": "note"}, {"id": "e1", "kind": "note"}], {})
    with pytest.raises(ValueError, match="one business only"):
        classify_events([
            {"id": "e1", "business_id": "a", "kind": "note"},
            {"id": "e2", "business_id": "b", "kind": "note"},
        ], {})
    assert facts_from_event({"id": "e1", "kind": "note", "payload": {"summary": "hi"}}).text == "hi"


# 7. Reconciliation against a fake Supabase client ---------------------------------

class FakeClient:
    def __init__(self, *, businesses=("harbour",), parties=None, events=None, existing=None):
        self.tables = {
            "businesses": [{"id": b} for b in businesses],
            "parties": parties if parties is not None else [
                {"id": k, "kind": v} for k, v in PARTIES.items()
            ],
            "events": events if events is not None else json.loads(FIXTURE.read_text()),
            "classifications": list(existing or []),
        }
        self.writes: list[tuple] = []

    def table(self, name: str):
        return _FakeQuery(self, name)


class _FakeQuery:
    def __init__(self, client: FakeClient, name: str):
        self.client = client
        self.name = name
        self._range: tuple[int, int] | None = None
        self._op = "select"
        self._payload = None
        self._in_ids: list[str] | None = None

    def select(self, _cols: str):
        return self

    def eq(self, _col: str, _val: str):
        return self

    def order(self, _col: str):
        return self

    def range(self, a: int, b: int):
        self._range = (a, b)
        return self

    def upsert(self, rows, on_conflict: str):
        self._op = "upsert"
        self._payload = (rows, on_conflict)
        return self

    def delete(self):
        self._op = "delete"
        return self

    def in_(self, _col: str, ids: list[str]):
        self._in_ids = list(ids)
        return self

    def execute(self):
        if self._op == "upsert":
            rows, on_conflict = self._payload
            self.client.writes.append(("upsert", rows, on_conflict))
            return types.SimpleNamespace(data=rows)
        if self._op == "delete":
            self.client.writes.append(("delete", self._in_ids))
            return types.SimpleNamespace(data=[])
        rows = self.client.tables[self.name]
        if self._range is not None:
            a, b = self._range
            rows = rows[a : b + 1]
        return types.SimpleNamespace(data=rows)


def test_reconcile_skips_unchanged_upserts_changed_and_chunks_deletes():
    e = lambda n: f"00000000-0000-4000-8000-{n:012d}"
    seed_map = _seed_sql_classifications()
    existing = [
        {"event_id": eid, "action": act, "is_commitment": comm, "rule": rule}
        for eid, (act, comm, rule) in seed_map.items()
    ]
    # Remove one valid row (e(2)), corrupt another (e(8)), and add 60 stale rows.
    existing = [r for r in existing if r["event_id"] != e(2)]
    for r in existing:
        if r["event_id"] == e(8):
            r["action"] = "spend"
    stale = [
        {"event_id": f"stale-{i:03d}", "action": "pay", "is_commitment": False, "rule": "generic.pay"}
        for i in range(60)
    ]
    fake = FakeClient(existing=existing + stale)

    res = classify_business("harbour", client=fake)
    assert res.events_read == 20
    assert res.classified == 9
    assert (res.written, res.kept, res.removed) == (2, 7, 60)
    assert sum(res.by_action.values()) == 9
    assert sum(res.by_rule.values()) == 9

    upserts = [w for w in fake.writes if w[0] == "upsert"]
    deletes = [w for w in fake.writes if w[0] == "delete"]
    assert len(upserts) == 1 and upserts[0][2] == "event_id"
    assert {r["event_id"] for r in upserts[0][1]} == {e(2), e(8)}
    # Verify created_at is never sent in upsert payloads.
    assert all("created_at" not in r for r in upserts[0][1])
    # 60 deletes chunked at DEFAULT_DELETE_CHUNK_SIZE (50) -> 50 + 10.
    assert [len(d[1]) for d in deletes] == [O.DEFAULT_DELETE_CHUNK_SIZE, 10]


def test_dry_run_computes_counts_and_performs_zero_writes():
    fake = FakeClient(existing=[])
    res = classify_business("harbour", client=fake, dry_run=True)
    assert (res.events_read, res.classified, res.written, res.kept, res.removed) == (20, 9, 9, 0, 0)
    assert fake.writes == []


def test_classify_business_validates_inputs_before_writes():
    class ExplodingClient:
        def __getattr__(self, name):
            raise AssertionError("reached database client")

    with pytest.raises(ValueError, match="non-empty"):
        classify_business("   ", client=ExplodingClient())
    with pytest.raises(LookupError, match="unknown rule set"):
        classify_business("harbour", rules_source="missing_set", client=ExplodingClient())

    fake = FakeClient(businesses=())
    with pytest.raises(LookupError, match="unknown business 'harbour'"):
        classify_business("harbour", client=fake)
