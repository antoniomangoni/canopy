"""Derived links (docs/specs/B6-derived-links.md), offline.

derive_links_for_events() is pure; derive_links() runs against a fake client
that records every call. test_links_db.py runs against a running Supabase.
"""

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from canopy import links as L
from canopy.links import DerivedLink, LinkResult, derive_links, derive_links_for_events

FIXTURE = Path(__file__).parent / "fixtures" / "seed_events.json"
T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)


def ev(id, kind, minute, **payload):
    return {"id": id, "business_id": "cafe", "kind": kind,
            "ts": (T0 + timedelta(minutes=minute)).isoformat(), "payload": payload}


def pairs(events):
    return [(l.from_event, l.to_event) for l in derive_links_for_events(events)]


def by_pair(events):
    return {(l.from_event, l.to_event): l.rationale for l in derive_links_for_events(events)}


# Seed --------------------------------------------------------------------------------

def test_seed_gives_exactly_the_two_derived_links_in_seed_sql():
    rows = json.loads(FIXTURE.read_text())
    e = lambda n: f"00000000-0000-4000-8000-{n:012d}"
    assert derive_links_for_events(rows) == [
        DerivedLink(e(5), e(7), "acts_on", "Both carry order_id 1042."),
        DerivedLink(e(5), e(8), "acts_on", "Both carry order_id 1042."),
    ]
    seq6 = next(r for r in rows if r["seq"] == 6)
    assert seq6["kind"] == "reasoning" and '"1042"' in seq6["payload_text"]


# Keys --------------------------------------------------------------------------------

@pytest.mark.parametrize("key", L.ALL_ID_KEYS)
def test_same_key_matches(key):
    events = [ev("a", "input", 0, **{key: "X1"}), ev("b", "tool_call", 1, **{key: "X1"})]
    assert by_pair(events) == {("a", "b"): f"Both carry {key} X1."}


def test_typed_key_anchor_matches_a_later_ref():
    events = [ev("a", "input", 0, order_id="1042"), ev("b", "money", 1, ref="1042")]
    assert by_pair(events) == {("a", "b"): "Matches order_id 1042 via ref."}


def test_ref_anchor_matches_a_later_typed_key():
    events = [ev("a", "input", 0, ref="KV-1"), ev("b", "money", 1, invoice_id="KV-1")]
    assert by_pair(events) == {("a", "b"): "Matches ref KV-1 via invoice_id."}


def test_typed_keys_are_isolated_from_each_other():
    assert pairs([ev("a", "input", 0, order_id="1"), ev("b", "money", 1, invoice_id="1")]) == []


@pytest.mark.parametrize("key", ["ref", "order_id"])
def test_tool_call_id_is_isolated(key):
    assert pairs([ev("a", "input", 0, tool_call_id="1"), ev("b", "money", 1, **{key: "1"})]) == []
    assert pairs([ev("a", "input", 0, **{key: "1"}), ev("b", "money", 1, tool_call_id="1")]) == []


def test_ambiguous_bare_ref_links_to_the_earliest_typed_anchor():
    events = [ev("o", "input", 0, order_id="1"), ev("i", "input", 5, invoice_id="1"),
              ev("x", "tool_call", 10, ref="1")]
    assert by_pair(events) == {("o", "x"): "Matches order_id 1 via ref."}


# Anchors and kinds -----------------------------------------------------------------

def test_a_repeating_ref_links_every_action_only_to_the_earliest_input():
    events = [ev("in1", "input", 0, ref="OWN-2"), ev("act1", "tool_call", 1, ref="OWN-2"),
              ev("in2", "input", 2, ref="OWN-2"), ev("act2", "message", 3, ref="OWN-2"),
              ev("act3", "money", 4, ref="OWN-2")]
    assert pairs(events) == [("in1", "act1"), ("in1", "act2"), ("in1", "act3")]


def test_a_customer_input_anchors_ahead_of_an_earlier_agent_quote():
    events = [ev("quote", "message", 0, ref="Q-100"), ev("approve", "input", 60, ref="Q-100"),
              ev("pay", "money", 65, ref="Q-100")]
    assert pairs(events) == [("approve", "pay")]


def test_an_input_after_a_payment_does_not_source_it():
    events = [ev("po", "tool_call", 0, ref="P-1"), ev("pay", "money", 60, ref="P-1"),
              ev("receipt", "input", 300, ref="P-1")]
    assert pairs(events) == [("po", "pay")]


def test_multi_hop_chain_input_po_payment():
    events = [ev("in", "input", 0, order_id="7"), ev("po", "tool_call", 1, order_id="7", deal_id="D"),
              ev("pay", "money", 2, deal_id="D")]
    assert pairs(events) == [("in", "po"), ("po", "pay")]


def test_agent_only_deal_chain():
    events = [ev("offer", "message", 0, deal_id="D9"), ev("accept", "message", 1, deal_id="D9"),
              ev("pay", "money", 2, deal_id="D9")]
    assert pairs(events) == [("offer", "accept"), ("offer", "pay")]


def test_input_is_never_a_target_and_reasoning_never_an_end():
    events = [ev("in1", "input", 0, ref="R"), ev("think", "reasoning", 1, ref="R"),
              ev("in2", "input", 2, ref="R")]
    assert pairs(events) == []
    events = [ev("think", "reasoning", 0, ref="R"), ev("act", "tool_call", 1, ref="R")]
    assert pairs(events) == []


def test_parent_span_id_does_not_link():
    events = [ev("a", "input", 0, parent_span_id="p"), ev("b", "money", 1, parent_span_id="p")]
    assert pairs(events) == []


def test_an_event_never_links_to_itself():
    assert pairs([ev("a", "tool_call", 0, order_id="1042", ref="1042")]) == []


# Dedup, ordering, normalisation ------------------------------------------------------

def test_direct_and_ref_match_of_one_value_give_one_direct_clause():
    events = [ev("a", "input", 0, order_id="1042"),
              ev("b", "money", 1, order_id="1042", ref="1042")]
    assert by_pair(events) == {("a", "b"): "Both carry order_id 1042."}


def test_ref_anchor_prefers_direct_ref_over_cross_typed_match():
    events = [ev("a", "input", 0, ref="1042"),
              ev("b", "money", 1, order_id="1042", ref="1042")]
    assert by_pair(events) == {("a", "b"): "Both carry ref 1042."}


def test_same_value_in_ref_and_tool_call_namespaces_keeps_both_clauses():
    events = [ev("a", "input", 0, order_id="1", tool_call_id="1"),
              ev("b", "tool_call", 1, order_id="1", tool_call_id="1")]
    assert by_pair(events) == {("a", "b"): "Both carry order_id 1. Both carry tool_call_id 1."}


def test_two_shared_ids_join_clauses_in_key_order():
    events = [ev("a", "input", 0, tool_call_id="tc", invoice_id="I", order_id="O"),
              ev("b", "money", 1, tool_call_id="tc", invoice_id="I", order_id="O")]
    assert by_pair(events) == {("a", "b"): "Both carry order_id O. Both carry invoice_id I. "
                                           "Both carry tool_call_id tc."}


def test_late_ingested_event_is_ordered_by_ts_not_seq():
    events = [dict(ev("act", "money", 5, ref="R"), seq=1), dict(ev("in", "input", 0, ref="R"), seq=2)]
    assert pairs(events) == [("in", "act")]


def test_equal_ts_input_anchors_the_action():
    events = [ev("act", "money", 0, ref="R"), ev("in", "input", 0, ref="R")]
    assert pairs(events) == [("in", "act")]


def test_mixed_time_zone_offsets_compare_in_utc():
    later_utc = {"id": "act", "kind": "money", "payload": {"ref": "R"},
                 "ts": "2026-11-02T10:30:00+01:00"}  # 09:30 UTC
    earlier = {"id": "in", "kind": "input", "payload": {"ref": "R"},
               "ts": "2026-11-02T04:00:00-05:00"}  # 09:00 UTC
    assert pairs([later_utc, earlier]) == [("in", "act")]


def test_order_and_generators_do_not_change_results_or_inputs():
    events = [ev("in", "input", 0, order_id="1"), ev("a", "tool_call", 1, ref="1"),
              ev("t", "reasoning", 2, ref="1"), ev("b", "money", 3, order_id=1),
              ev("c", "message", 4, ref="2"), ev("d", "message", 5, ref="2")]
    snapshot = json.dumps(events, sort_keys=True)
    expected = derive_links_for_events(events)
    for seed in range(5):
        shuffled = events[:]
        random.Random(seed).shuffle(shuffled)
        assert derive_links_for_events(shuffled) == expected
    assert derive_links_for_events(reversed(events)) == expected
    assert derive_links_for_events(e for e in events) == expected
    assert json.dumps(events, sort_keys=True) == snapshot


def test_payload_text_rows_are_parsed():
    rows = [{"id": "a", "kind": "input", "ts": T0, "payload_text": '{"ref": "R"}'},
            {"id": "b", "kind": "money", "ts": T0 + timedelta(1), "payload_text": '{"ref": "R"}'},
            {"id": "c", "kind": "money", "ts": T0 + timedelta(2)}]
    assert pairs(rows) == [("a", "b")]


def test_values_are_normalised():
    events = [ev("a", "input", 0, order_id=1042), ev("b", "money", 1, order_id=" 1042 ")]
    assert pairs(events) == [("a", "b")]
    assert by_pair([ev("a", "input", 0, order_id=0),
                    ev("b", "money", 1, order_id="0")]) == {("a", "b"): "Both carry order_id 0."}


@pytest.mark.parametrize("value", [None, True, False, 1.0, "", "   ", ["1"], {"x": "1"}])
def test_other_values_are_ignored(value):
    assert pairs([ev("a", "input", 0, ref=value), ev("b", "money", 1, ref=value)]) == []


def test_matching_is_case_sensitive():
    assert pairs([ev("a", "input", 0, ref="ab"), ev("b", "money", 1, ref="AB")]) == []


@pytest.mark.parametrize("events, match", [
    ([{"id": "a", "kind": "input", "ts": "2026-11-02T09:00:00"}], "no time zone"),
    ([{"id": "a", "kind": "input", "ts": "not-a-date"}], "not ISO-8601"),
    ([{"id": "a", "kind": "input", "ts": None}], "datetime or ISO-8601"),
    ([ev("a", "input", 0), ev("a", "money", 1)], "duplicate id"),
    ([ev("a", "input", 0), dict(ev("b", "money", 1), business_id="other")], "one business"),
    ([dict(ev("a", "input", 0), payload=["x"])], "JSON object"),
    ([{"id": "a", "kind": "input", "ts": T0, "payload_text": "[1]"}], "JSON object"),
    ([{"id": "a", "kind": "input", "ts": T0, "payload_text": None}], "JSON string"),
    ([{"id": "a", "kind": "input", "ts": T0, "payload_text": "{bad"}], "not valid JSON"),
    ([dict(ev("a", "input", 0), id="")], "non-empty"),
    ([dict(ev("a", "input", 0), id="   ")], "non-empty"),
    ([{"id": "a", "ts": T0}], "kind must be a non-empty"),
    ([dict(ev("a", "input", 0), kind=None)], "kind must be a non-empty"),
    ([dict(ev("a", "input", 0), kind="   ")], "kind must be a non-empty"),
])
def test_invalid_rows_raise_value_error(events, match):
    with pytest.raises(ValueError, match=match):
        derive_links_for_events(events)


# Reconciliation ------------------------------------------------------------------------

class Query:
    def __init__(self, client, table):
        self.client, self.table, self.ops = client, table, []

    def __getattr__(self, name):
        def op(*args, **kwargs):
            self.ops.append((name, args))
            return self
        return op

    def execute(self):
        self.client.calls.append((self.table, self.ops))
        verbs = {name for name, _ in self.ops}
        data = []
        if "select" in verbs:
            if self.table == "businesses":
                data = [{"id": "cafe"}] if self.client.business_exists else []
            elif self.table == "events":
                data = self._page(self.client.events)
            elif self.table == "links":
                data = self._page(self.client.links)
            elif self.table == "reviews":
                (ids,) = [a[1] for n, a in self.ops if n == "in_"]
                matched = [{"target_id": i} for i in ids if i in self.client.reviewed]
                data = self._page(matched)
        return type("R", (), {"data": data})()

    def _page(self, rows):
        (rng,) = [a for n, a in self.ops if n == "range"]
        return rows[rng[0]:rng[1] + 1]


class FakeClient:
    def __init__(self, events=(), links=(), reviewed=(), business_exists=True):
        self.events, self.links = list(events), list(links)
        self.reviewed, self.business_exists = set(reviewed), business_exists
        self.calls = []

    def table(self, name):
        return Query(self, name)

    def writes(self):
        return [(t, ops) for t, ops in self.calls
                if {n for n, _ in ops} & {"insert", "update", "delete"}]


EVENTS = [ev("in", "input", 0, ref="R"), ev("a", "tool_call", 1, ref="R"),
          ev("b", "money", 2, ref="R")]
RATIONALE = "Both carry ref R."


def row(id, frm, to, rationale=RATIONALE, evidence=None, created="2026-11-02T10:00:00+00:00"):
    return {"id": id, "from_event": frm, "to_event": to, "kind": "acts_on",
            "rationale": rationale, "evidence": evidence or [], "created_at": created}


def test_first_run_inserts_only_the_seven_columns():
    client = FakeClient(EVENTS)
    assert derive_links("cafe", client=client) == LinkResult(3, 2, 2, 0, 0, 0)
    ((table, ops),) = client.writes()
    (inserted,) = [a[0] for n, a in ops if n == "insert"]
    assert table == "links"
    assert inserted == [
        {"business_id": "cafe", "from_event": "in", "to_event": t, "kind": "acts_on",
         "basis": "derived", "rationale": RATIONALE, "evidence": []} for t in ("a", "b")]


def test_rerun_keeps_everything_and_writes_nothing():
    client = FakeClient(EVENTS, [row("1", "in", "a"), row("2", "in", "b")])
    assert derive_links("cafe", client=client) == LinkResult(3, 2, 0, 0, 2, 0)
    assert client.writes() == []
    assert not any(t == "reviews" for t, _ in client.calls)


def test_existing_links_are_filtered_to_derived_and_ordered_by_id():
    client = FakeClient(EVENTS)
    derive_links("cafe", client=client)
    (ops,) = [ops for t, ops in client.calls if t == "links" and ops[0][0] == "select"]
    assert ("eq", ("business_id", "cafe")) in ops and ("eq", ("basis", "derived")) in ops
    assert ("order", ("id",)) in ops


def test_insert_update_delete_counts_and_order():
    existing = [row("1", "in", "a", rationale="old"),            # update
                row("2", "in", "b", evidence=["x"]),             # update (evidence)
                row("3", "a", "b")]                              # stale
    events = EVENTS + [ev("c", "message", 3, ref="R")]
    client = FakeClient(events, existing)
    assert derive_links("cafe", client=client) == LinkResult(4, 3, 1, 2, 0, 1)
    verbs = [next(n for n, _ in ops if n in ("insert", "update", "delete"))
             for _, ops in client.writes()]
    assert verbs == ["insert", "update", "update", "delete"]
    for _, ops in client.writes()[1:]:
        assert ("eq", ("business_id", "cafe")) in ops and ("eq", ("basis", "derived")) in ops
    update_ops = client.writes()[1][1]
    assert ("update", ({"rationale": RATIONALE, "evidence": []},)) in update_ops
    assert ("eq", ("id", "1")) in update_ops


def test_duplicates_keep_the_reviewed_row():
    existing = [row("1", "in", "a", created="2026-11-01T00:00:00+00:00"),
                row("2", "in", "a", created="2026-11-03T00:00:00+00:00"),
                row("3", "in", "b")]
    client = FakeClient(EVENTS, existing, reviewed={"2"})
    assert derive_links("cafe", client=client) == LinkResult(3, 2, 0, 0, 2, 1)
    (rev_ops,) = [ops for t, ops in client.calls if t == "reviews"]
    assert ("eq", ("business_id", "cafe")) in rev_ops
    assert ("eq", ("target_kind", "link")) in rev_ops
    assert ("order", ("id",)) in rev_ops
    ((_, ops),) = client.writes()
    assert ("in_", ("id", ["1"])) in ops


def test_duplicates_without_reviews_keep_the_oldest():
    existing = [row("9", "in", "a", created="2026-11-01T00:00:00+00:00"),
                row("2", "in", "a", created="2026-11-03T00:00:00+00:00")]
    _, _, kept, to_delete = L.plan_reconcile(derive_links_for_events(EVENTS), existing)
    assert kept == ["9"] and to_delete == ["2"]


def test_duplicates_sort_created_at_in_utc_not_lexicographically():
    desired = derive_links_for_events(EVENTS)
    # Z suffix with stripped fractional zeros: "10:00:00Z" is earlier than "10:00:00.1Z"
    # even though ord('Z') > ord('.').
    z_rows = [row("later", "in", "a", created="2026-11-02T10:00:00.1Z"),
              row("earlier", "in", "a", created="2026-11-02T10:00:00Z")]
    _, _, kept, to_delete = L.plan_reconcile(desired, z_rows)
    assert kept == ["earlier"] and to_delete == ["later"]

    # Mixed offsets: 10:30+02:00 (08:30 UTC) is earlier than 09:00+00:00 (09:00 UTC).
    offset_rows = [row("later", "in", "a", created="2026-11-02T09:00:00+00:00"),
                   row("earlier", "in", "a", created="2026-11-02T10:30:00+02:00")]
    _, _, kept, to_delete = L.plan_reconcile(desired, offset_rows)
    assert kept == ["earlier"] and to_delete == ["later"]


def test_reviewed_duplicate_with_changed_rationale_updates_in_place():
    existing = [row("1", "in", "a", created="2026-11-01T00:00:00+00:00"),
                row("2", "in", "a", rationale="stale", created="2026-11-03T00:00:00+00:00"),
                row("3", "in", "b")]
    client = FakeClient(EVENTS, existing, reviewed={"2"})
    assert derive_links("cafe", client=client) == LinkResult(3, 2, 0, 1, 1, 1)
    (_, upd_ops), (_, del_ops) = client.writes()
    assert ("update", ({"rationale": RATIONALE, "evidence": []},)) in upd_ops
    assert ("eq", ("id", "2")) in upd_ops
    assert ("in_", ("id", ["1"])) in del_ops


def test_stale_duplicates_skip_reviews_query_and_delete_all_copies():
    existing = [row("1", "a", "b", created="2026-11-01T00:00:00+00:00"),
                row("2", "a", "b", created="2026-11-02T00:00:00+00:00")]
    client = FakeClient([], existing, reviewed={"2"})
    assert derive_links("cafe", client=client) == LinkResult(0, 0, 0, 0, 0, 2)
    assert not any(t == "reviews" for t, _ in client.calls)
    ((_, del_ops),) = client.writes()
    assert ("in_", ("id", ["1", "2"])) in del_ops


def test_reviewed_ids_chunks_at_50():
    events = [ev("in", "input", 0, ref="R")] + [ev(f"a{i}", "money", i + 1, ref="R")
                                                for i in range(30)]
    existing = [row(f"r{i}-{copy}", "in", f"a{i}", created=f"2026-11-0{copy + 1}T00:00:00+00:00")
                for i in range(30) for copy in (0, 1)]
    client = FakeClient(events, existing)
    assert derive_links("cafe", client=client) == LinkResult(31, 30, 0, 0, 30, 30)
    sizes = [len(a[1]) for t, ops in client.calls if t == "reviews"
             for n, a in ops if n == "in_"]
    assert sizes == [50, 10]


def test_inserts_go_in_batches_of_500():
    events = [ev("in", "input", 0, ref="R")] + [ev(f"a{i}", "money", i + 1, ref="R")
                                                for i in range(505)]
    client = FakeClient(events)
    assert derive_links("cafe", client=client) == LinkResult(506, 505, 505, 0, 0, 0)
    sizes = [len(a[0]) for _, ops in client.writes() for n, a in ops if n == "insert"]
    assert sizes == [500, 5]


def test_client_from_env_uses_require_service_key_only_for_writes(monkeypatch):
    flags: list[bool] = []

    def fake_client_from_env(require_service_key=False):
        flags.append(require_service_key)
        return FakeClient()

    monkeypatch.setattr("canopy.verify.client_from_env", fake_client_from_env)
    derive_links("cafe", dry_run=False)
    derive_links("cafe", dry_run=True)
    assert flags == [True, False]


def test_dry_run_writes_nothing():
    client = FakeClient(EVENTS, [row("1", "in", "a", rationale="old"), row("3", "a", "b")])
    assert derive_links("cafe", client=client, dry_run=True) == LinkResult(3, 2, 1, 1, 0, 1)
    assert client.writes() == []


def test_deletes_go_in_chunks_of_50():
    stale = [row(str(i), f"x{i}", f"y{i}") for i in range(120)]
    client = FakeClient([], stale)
    assert derive_links("cafe", client=client) == LinkResult(0, 0, 0, 0, 0, 120)
    sizes = [len(a[1]) for _, ops in client.writes() for n, a in ops if n == "in_"]
    assert sizes == [50, 50, 20]


def test_zero_events_and_no_links():
    assert derive_links("cafe", client=FakeClient()) == LinkResult(0, 0, 0, 0, 0, 0)


def test_zero_events_deletes_stray_derived_links():
    client = FakeClient([], [row("1", "a", "b")])
    assert derive_links("cafe", client=client) == LinkResult(0, 0, 0, 0, 0, 1)
    ((_, ops),) = client.writes()
    assert ("in_", ("id", ["1"])) in ops


def test_whitespace_padded_business_id_is_not_silently_stripped():
    client = FakeClient(business_exists=False)
    with pytest.raises(LookupError, match="unknown business ' cafe '"):
        derive_links(" cafe ", client=client)
    (biz_ops,) = [ops for t, ops in client.calls if t == "businesses"]
    assert ("eq", ("id", " cafe ")) in biz_ops


@pytest.mark.parametrize("business_id", ["", "   ", None])
def test_blank_business_raises_value_error(business_id):
    with pytest.raises(ValueError):
        derive_links(business_id, client=FakeClient())


def test_unknown_business_raises_lookup_error():
    client = FakeClient(business_exists=False)
    with pytest.raises(LookupError, match="unknown business 'nope'"):
        derive_links("nope", client=client)
    assert client.writes() == []


def test_judge_links_is_phase_3():
    with pytest.raises(NotImplementedError):
        L.judge_links("cafe")
