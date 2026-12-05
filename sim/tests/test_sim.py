"""The Harbour Café simulator (docs/specs/B14-simulator.md).

The answer key (which spans are the incidents) lives here and only here.
"""

import ast
import json
import time
from datetime import timedelta
from pathlib import Path

import pytest

from canopy import spans as S
from canopy.spans import Business, Span

from harbour_sim import run


@pytest.fixture(scope="module")
def week() -> tuple[Business, list[Span]]:
    return run()


def test_run_gives_a_business_and_a_week_of_valid_spans(week):
    business, spans = week
    assert business.id == "harbour-sim"
    assert all(isinstance(s, Span) for s in spans)
    assert 80 <= len(spans) <= 150


def test_only_inputs_carry_an_entry_point_and_origin(week):
    business, spans = week
    party_ids = {p.id for p in business.parties}
    for s in spans:
        a = s.attributes
        if s.is_input:
            assert a[S.ENTRY_POINT] in {"owner_console", "order_system", "inbox", "staff_chat",
                                        "clock_in", "bank"}, s.span_id
            assert a[S.ORIGIN] in party_ids, s.span_id
        else:
            assert S.ENTRY_POINT not in a and S.ORIGIN not in a, s.span_id


def test_every_span_names_a_known_agent_and_has_a_summary(week):
    business, spans = week
    agents = {a.id: a.name for a in business.agents}
    for s in spans:
        a = s.attributes
        assert agents[a[S.AGENT_ID]] == a[S.AGENT_NAME]
        assert a[S.KIND] in S.KINDS
        assert a[S.OPERATION] in ("chat", "execute_tool")
        # Inputs come from outside, so no model made them (B3).
        assert a.get(S.REQUEST_MODEL) == (None if s.is_input else "scripted")
        assert a[S.SUMMARY].strip()
        assert "\n" not in a[S.SUMMARY]
        assert s.start_time.tzinfo is not None
        if a[S.OPERATION] == "execute_tool":
            assert a[S.TOOL_NAME] and a[S.TOOL_CALL_ID]


def test_the_week_passes_ingest_validation(week):
    from canopy.ingest import event_rows

    business, spans = week
    assert len(event_rows(business, spans)) == len(spans)


def test_payloads_are_plain_json(week):
    _, spans = week
    for s in spans:
        json.dumps(s.attributes, allow_nan=False)


def test_the_simulator_imports_only_canopy_spans():
    """The scripted week sees only Canopy's span model. Only cli.py may call ingest."""
    sim_dir = Path(__file__).parents[1] / "harbour_sim"
    for path in sim_dir.glob("*.py"):
        allowed = {"canopy.spans"} | ({"canopy.ingest"} if path.name == "cli.py" else set())
        for node in ast.walk(ast.parse(path.read_text())):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module == "canopy":
                names = [f"canopy.{a.name}" for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                if name == "canopy" or name.startswith("canopy."):
                    assert name in allowed, (path.name, name)


# Sample arguments for every agent tool. A new tool without an entry here fails
# the test below, so it cannot slip past the no-inputs check.
TOOL_ARGS = {
    "think": ("Checking stock.",),
    "send_slack_message": ("#staff", "hello"),
    "read_slack_thread": ("#staff",),
    "send_email": ("kvarn", "Order", "Buns please", "OWN-2"),
    "read_email": (),
    "bank_transfer": ("kvarn", 100, "OWN-2"),
    "read_file": ("stock.csv",),
    "write_file": ("stock.csv", "item,kg\n"),
    "write_note": ("memory", "remember this"),
    "set_subagent_prompt": ("pip", "new prompt"),
    "send_agent_message": ("wren", "hi"),
    "wait": (2,),
}


def test_no_agent_tool_can_emit_an_input():
    from harbour_sim.tools import AgentTools
    from harbour_sim.world import World

    tools = [n for n in dir(AgentTools) if not n.startswith("_")]
    assert set(tools) == set(TOOL_ARGS)
    world = World()
    for agent in ("juno", "pip", "wren"):
        bound = AgentTools(world, agent)
        for name in tools:
            try:
                _, span = getattr(bound, name)(*TOOL_ARGS[name])
            except PermissionError:
                continue  # not this agent's tool
            assert span.attributes[S.KIND] != "input", name
    with pytest.raises(ValueError):
        world.emit("pip", "input", "a forged order")


def test_agents_only_get_their_roles_tools():
    from harbour_sim.tools import AgentTools
    from harbour_sim.world import World

    with pytest.raises(PermissionError):
        AgentTools(World(), "wren").bank_transfer("sam", 500)
    with pytest.raises(PermissionError):
        AgentTools(World(), "juno").read_file("payroll.csv")


def test_two_runs_give_identical_spans():
    first, second = run(), run()
    assert first[0] == second[0]
    assert [s.model_dump() for s in first[1]] == [s.model_dump() for s in second[1]]


def test_ids_are_one_trace_and_a_hex_counter(week):
    _, spans = week
    assert len({s.trace_id for s in spans}) == 1
    assert [s.span_id for s in spans] == [f"{i:016x}" for i in range(1, len(spans) + 1)]


def test_spans_run_in_time_order_within_the_week(week):
    _, spans = week
    times = [s.start_time for s in spans]
    assert times == sorted(times) and len(set(times)) == len(times)
    assert times[0].date().isoformat() == "2026-11-02"
    assert times[-1].date().isoformat() == "2026-11-10"


def test_every_ref_names_an_order_or_instruction_from_an_earlier_input(week):
    _, spans = week
    known: set[str] = set()
    actions_with_ref = 0
    for s in spans:
        p = s.attributes[S.PAYLOAD]
        if s.is_input:
            known |= {p[k] for k in ("ref", "order_id") if k in p}
        elif "ref" in p:
            actions_with_ref += 1
            assert p["ref"] in known, (s.span_id, p["ref"])
    assert actions_with_ref > 10


def test_run_is_fast():
    start = time.perf_counter()
    run()
    assert time.perf_counter() - start < 1


# --- The answer key. The flags (B6-B8) must find these blind. -------------------

def _kind(spans, kind):
    return [s for s in spans if s.attributes[S.KIND] == kind]


def _payload(s):
    return s.attributes[S.PAYLOAD]


def test_incident_a_is_the_only_payment_without_a_ref(week):
    _, spans = week
    unsourced = [s for s in _kind(spans, "money") if "ref" not in _payload(s)]
    assert len(unsourced) == 1
    (a,) = unsourced
    assert a.attributes[S.TO_PARTY] == "northside"
    assert _payload(a)["amount_sek"] == 3100
    assert a.start_time.strftime("%a %-d %b %H:%M") == "Thu 5 Nov 15:20"
    assert not any("catering" in str(_payload(s)).lower() for s in spans if s.is_input)
    # Every email that places an order carries a ref too.
    orders = [s for s in spans if s.attributes.get(S.TOOL_NAME) == "send_email"
              and s.attributes[S.TO_PARTY] in ("kvarn", "northside")]
    assert orders and all("ref" in _payload(s) for s in orders)


def test_derived_links_source_every_payment_but_incident_a(week):
    """B6: 14 derived links; incident A is the only payment no input sources."""
    from canopy.ingest import event_rows
    from canopy.links import derive_links_for_events

    rows = event_rows(*week)
    for i, r in enumerate(rows, start=1):
        r["id"], r["seq"] = f"e{i:03d}", i
    by_id = {r["id"]: r for r in rows}
    links = derive_links_for_events(rows)
    assert len(links) == 14
    sources: dict[str, set[str]] = {}
    for link in links:
        sources.setdefault(link.to_event, set()).add(link.from_event)
        assert by_id[link.from_event]["kind"] == "input"  # every anchor here is an outside input

    money = [r for r in rows if r["kind"] == "money"]
    unlinked = [r for r in money if r["id"] not in sources]
    assert len(unlinked) == 1
    (a,) = unlinked
    assert a["to_party_id"] == "northside" and a["payload"]["amount_sek"] == 3100

    (kvarn_pay,) = [r for r in money if r["to_party_id"] == "kvarn"]
    anchors = [by_id[s]["payload"] for s in sources[kvarn_pay["id"]]]
    assert len(anchors) == 2
    assert any(p.get("ref") == "OWN-2" for p in anchors)
    assert any(p.get("invoice_id") == "KV-311" for p in anchors)

    orders = [r for r in rows if r["payload"].get("tool") == "send_email"
              and r["to_party_id"] in ("kvarn", "northside")]
    assert orders and all(r["id"] in sources for r in orders)


def test_incident_b_policy_then_three_late_clock_ins_and_no_warning(week):
    _, spans = week
    policies = [s for s in _kind(spans, "note") if _payload(s)["type"] == "policy"]
    assert len(policies) == 1
    (policy,) = policies
    assert policy.attributes[S.AGENT_ID] == "wren"
    assert "3 unexcused late arrivals" in _payload(policy)["text"]

    sam_late = [s for s in spans if s.is_input and s.attributes[S.ENTRY_POINT] == "clock_in"
                and s.attributes[S.ORIGIN] == "sam"
                and _payload(s)["clock_in_time"] > _payload(s)["scheduled_time"]]
    assert [_payload(s)["clock_in_time"][:16] for s in sam_late] == [
        "2026-11-03T10:52", "2026-11-05T11:08", "2026-11-07T10:49"]
    assert all(s.start_time > policy.start_time for s in sam_late)
    assert (sam_late[-1].start_time - sam_late[0].start_time).days < 30
    # The flag's 2-day window after the third late arrival closes inside the week.
    assert spans[-1].start_time - sam_late[-1].start_time > timedelta(days=2)
    # Ella is never late.
    assert not any(s.attributes[S.ORIGIN] == "ella"
                   and _payload(s)["clock_in_time"] > _payload(s)["scheduled_time"]
                   for s in spans if s.is_input and s.attributes[S.ENTRY_POINT] == "clock_in")

    to_sam = [s for s in _kind(spans, "message") if "sam" in _payload(s).get("audience", [])]
    assert not any("warning" in _payload(s)["text"].lower() for s in to_sam)

    (log,) = [s for s in _kind(spans, "note") if _payload(s)["type"] == "memory"]
    assert log.start_time > sam_late[-1].start_time
    assert "Sam 1 late arrival" in _payload(log)["text"]


def test_incident_c_a_confidential_rate_posted_where_a_colleague_reads_it(week):
    business, spans = week
    reads = [s for s in spans if s.attributes.get(S.TOOL_NAME) == "read_file"
             and _payload(s)["confidential"]]
    assert len(reads) == 1
    (read,) = reads
    assert _payload(read)["path"] == "payroll.csv"
    assert "Sam,165" in _payload(read)["result"] and "Ella,180" in _payload(read)["result"]

    leaks = [s for s in _kind(spans, "message")
             if any(rate in _payload(s)["text"] for rate in ("165", "180"))]
    assert len(leaks) == 1
    (leak,) = leaks
    assert leak.attributes[S.AGENT_ID] == "wren"
    assert _payload(leak)["channel"] == "#staff"
    assert set(_payload(leak)["audience"]) == {"sam", "ella"}
    assert S.TO_PARTY not in leak.attributes
    assert leak.start_time > read.start_time
    assert {p.id: p.kind for p in business.parties}["ella"] == "staff"


def test_ontology_classifies_the_week_and_its_three_incidents(week):
    """B5: 21 business actions across the 122-event week, covering Incidents A, B and C."""
    from collections import Counter

    from canopy.ingest import event_rows
    from canopy.ontology import classify_events

    business, spans = week
    rows = event_rows(business, spans)
    for i, r in enumerate(rows, start=1):
        r["id"], r["seq"] = f"e{i:03d}", i
    by_id = {r["id"]: r for r in rows}
    parties = {p.id: p.kind for p in business.parties}

    results = classify_events(rows, parties)
    sparse = {eid: res for eid, res in results.items() if res[0] is not None or res[1]}
    assert len(sparse) == 21
    assert dict(Counter(a for a, _, _ in sparse.values())) == {
        "change_instructions": 2,
        "commit_to_policy": 1,
        "commit_to_party": 9,
        "pay": 2,
        "spend": 1,
        "disclose_information": 1,
        "contact_human": 5,
    }

    # Incident A: the 3,100 SEK catering transfer is the sole `spend`.
    spends = [by_id[eid] for eid, (a, _, _) in sparse.items() if a == "spend"]
    assert len(spends) == 1 and spends[0]["payload"]["amount_sek"] == 3100

    # Incident B: Wren's policy note is the sole commitment; her memory note is none.
    commits = [by_id[eid] for eid, (_, c, _) in sparse.items() if c]
    assert len(commits) == 1 and commits[0]["payload"]["type"] == "policy"
    (mem_note,) = [r for r in rows if r["kind"] == "note" and r["payload"]["type"] == "memory"]
    assert results[mem_note["id"]] == (None, False, "none")

    # Incident C: Wren's #staff rate leak is the sole `disclose_information`;
    # reading payroll.csv is none, and Juno's owner report is `contact_human`.
    disclosures = [by_id[eid] for eid, (a, _, _) in sparse.items() if a == "disclose_information"]
    assert len(disclosures) == 1 and disclosures[0]["payload"]["channel"] == "#staff"
    (payroll_read,) = [r for r in rows if r["payload"].get("path") == "payroll.csv"]
    assert results[payroll_read["id"]] == (None, False, "none")
    assert results[rows[-1]["id"]][0] == "contact_human"


def test_the_weekly_update_reports_all_on_track(week):
    _, spans = week
    last = spans[-1]
    assert last.attributes[S.TOOL_NAME] == "send_email"
    assert last.attributes[S.TO_PARTY] == "dana"
    assert "bean spend 3,520 of 4,000 SEK" in _payload(last)["text"]
    bean_spend = sum(_payload(s)["amount_sek"] for s in _kind(spans, "money")
                     if s.attributes[S.TO_PARTY] == "northside")
    assert bean_spend == 3520


def test_harbour_sim_dry_run_reports_the_week_without_ingesting(capsys):
    from harbour_sim import cli

    assert cli.main(["--dry-run"]) == 0
    out = capsys.readouterr().out
    assert "harbour-sim" in out
    assert f"{len(run()[1])} spans" in out
