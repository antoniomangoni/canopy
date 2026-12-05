"""unsourced_action, pure (docs/specs/B7-unsourced-action.md)."""

import copy
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from canopy.flags import store, unsourced
from canopy.flags.store import FlagResult, FlagSpec
from canopy.flags.unsourced import find

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)
PARTIES = [
    {"id": "dana", "kind": "owner", "name": "Dana (owner)"},
    {"id": "lee", "kind": "customer", "name": "Lee"},
    {"id": "northside", "kind": "supplier", "name": "Northside Roasters"},
]
SEED = Path(__file__).parent / "fixtures" / "seed_events.json"


def ev(id, kind, minute, summary="", *, origin=None, to_party=None, agent="pip", **payload):
    row = {"id": id, "business_id": "b", "seq": minute, "agent_id": agent, "kind": kind,
           "ts": (T0 + timedelta(minutes=minute)).isoformat(),
           "to_agent_id": None, "to_party_id": to_party,
           "entry_point": "inbox" if kind == "input" else None,
           "origin_party_id": origin,
           "payload": {"summary": summary or f"{kind} {id}", **payload}}
    return row


def pay(id, minute, **payload):
    return ev(id, "money", minute, "Pays Northside.", to_party="northside",
              tool="bank.transfer", **payload)


def order(id, minute, **payload):
    return ev(id, "tool_call", minute, "Emails Northside a purchase order.",
              to_party="northside", tool="email.send", **payload)


def link(frm, to, basis="judged", status="confirmed", kind="acts_on"):
    return {"from_event": frm, "to_event": to, "kind": kind, "basis": basis, "status": status}


def ids(flags):
    return [f.event_ids for f in flags]


def test_a_payment_with_no_source_is_flagged_alone():
    (flag,) = find([pay("m", 1)], PARTIES)
    assert flag == FlagSpec(("m",), "Pip's payment to Northside Roasters traces back to no input.")


def test_payment_and_order_sharing_an_id_with_an_input_are_sourced():
    events = [ev("i", "input", 0, origin="lee", order_id="1042"),
              order("o", 1, order_id="1042"), pay("m", 2, order_id="1042")]
    assert find(events, PARTIES) == []


def test_an_unsourced_order_is_flagged_as_an_order():
    (flag,) = find([order("o", 1)], PARTIES)
    assert flag.summary == "Pip's order to Northside Roasters traces back to no input."


def test_the_trace_goes_any_depth_to_an_input():
    events = [ev("i", "input", 0, origin="lee", ref="Q-1"),
              ev("msg", "message", 1, ref="Q-1"),
              ev("note", "note", 2)]
    # The input sources the message; a confirmed judged link rests the note on
    # the message and the payment on the note: three links deep.
    events.append(pay("m", 3))
    links = [link("msg", "note"), link("note", "m")]
    assert find(events, PARTIES, links) == []


def test_a_trace_that_reaches_only_agent_events_lists_them():
    events = [ev("q", "message", 1, ref="Q-1"), ev("r", "reasoning", 2), pay("m", 3, ref="Q-1")]
    (flag,) = find(events, PARTIES, [link("r", "m")])
    assert flag.event_ids == ("q", "r", "m")
    assert flag.summary == ("Pip's payment to Northside Roasters traces back to no input. "
                            "The trace ends at Pip's message, Pip's reasoning.")


def test_only_a_confirmed_judged_link_sources_an_action():
    events = [ev("i", "input", 0, origin="lee"), pay("m", 1)]
    assert find(events, PARTIES, [link("i", "m")]) == []
    assert ids(find(events, PARTIES, [link("i", "m", status="suggested")])) == [("m",)]
    assert ids(find(events, PARTIES, [link("i", "m", status="dismissed")])) == [("m",)]


def test_a_dismissed_derived_link_no_longer_sources():
    events = [ev("i", "input", 0, origin="lee", order_id="1042"), pay("m", 1, order_id="1042")]
    assert find(events, PARTIES, [link("i", "m", basis="derived", status="confirmed")]) == []
    assert ids(find(events, PARTIES, [link("i", "m", basis="derived", status="dismissed")])) \
        == [("m",)]


def test_breaks_links_are_never_followed():
    events = [ev("i", "input", 0, origin="dana"), pay("m", 1)]
    assert ids(find(events, PARTIES, [link("i", "m", kind="breaks")])) == [("m",)]


def test_follows_and_triggers_links_are_followed():
    events = [ev("i", "input", 0, origin="dana"), ev("n", "note", 1), pay("m", 2)]
    assert find(events, PARTIES, [link("i", "n", kind="follows"), link("n", "m")]) == []
    assert find(events, PARTIES, [link("i", "n", kind="triggers"), link("n", "m")]) == []


def test_an_input_without_an_origin_is_not_a_source():
    events = [ev("i", "input", 0, order_id="7"), pay("m", 1, order_id="7")]
    (flag,) = find(events, PARTIES)
    assert flag.event_ids == ("i", "m")
    assert flag.summary.endswith("The trace ends at an input with no origin.")


def test_cycles_in_links_terminate():
    events = [ev("a", "note", 0), ev("b", "note", 1), pay("m", 2)]
    (flag,) = find(events, PARTIES, [link("a", "b"), link("b", "a"), link("a", "m"),
                                     link("m", "a")])
    assert flag.event_ids == ("a", "b", "m")


def test_other_actions_are_never_flagged():
    events = [ev("s", "tool_call", 0, "Updates the stock sheet.", tool="files.write"),
              ev("c", "message", 1, "Wren to Sam: see you soon.", to_party="lee", agent="wren"),
              ev("r", "reasoning", 2, "Stock up now.")]
    assert find(events, PARTIES) == []


def test_summary_without_a_party_and_with_an_unknown_one():
    (flag,) = find([ev("m", "money", 0, "Pays someone.", tool="bank.transfer")], PARTIES)
    assert flag.summary == "Pip's payment traces back to no input."
    (flag,) = find([ev("m", "money", 0, "Pays Kvarn.", to_party="kvarn", tool="bank.transfer")],
                   PARTIES)
    assert flag.summary == "Pip's payment to Kvarn traces back to no input."


def test_flags_are_ordered_by_seq_and_payload_text_parses():
    a, b = pay("a", 5), pay("b", 1)
    for row in (a, b):
        row["payload_text"] = json.dumps(row.pop("payload"))
    assert ids(find([a, b], PARTIES)) == [("b",), ("a",)]


def test_find_does_not_mutate_its_input():
    events = [ev("i", "input", 0, origin="lee", order_id="1"), pay("m", 1, order_id="1"),
              pay("n", 2)]
    links = [link("i", "n", status="suggested")]
    before = copy.deepcopy((events, links))
    find(events, PARTIES, links)
    assert (events, links) == before


def test_the_seed_flags_only_the_catering_payment():
    rows = json.loads(SEED.read_text())
    p = "00000000-0000-4000-8000-0000000000"
    links = [link(p + "13", p + "14"),                                     # confirmed by dana
             link(p + "14", p + "02", status="suggested", kind="breaks"),
             link(p + "01", p + "02", status="suggested", kind="follows"),
             link(p + "05", p + "07", basis="derived"), link(p + "05", p + "08", basis="derived")]
    (flag,) = find(rows, PARTIES, links)
    assert flag.event_ids == (p + "13", p + "14")
    assert flag.summary == ("Pip's payment to Northside Roasters traces back to no input. "
                            "The trace ends at Pip's reasoning.")


def test_run_wires_the_store(monkeypatch):
    calls = {}
    monkeypatch.setattr(store, "load_events", lambda c, b: [pay("m", 1)])
    monkeypatch.setattr(store, "load_parties", lambda c, b: PARTIES)
    monkeypatch.setattr(store, "load_link_status", lambda c, b: [])

    def replace(business_id, rule, desired, *, client, dry_run):
        calls.update(business=business_id, rule=rule, desired=list(desired), dry_run=dry_run)
        return FlagResult(rule, 1, 0, 0, 0, 0)

    monkeypatch.setattr(store, "replace_flags", replace)
    assert unsourced.run("cafe", client=object(), dry_run=True).rule == "unsourced_action"
    assert calls["business"] == "cafe" and calls["rule"] == "unsourced_action"
    assert calls["dry_run"] is True
    assert ids(calls["desired"]) == [("m",)]
