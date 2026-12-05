"""The flag store and the disclosure rule against a running Supabase (docs/specs/B8-flags.md).

Skipped unless SUPABASE_URL and SUPABASE_SERVICE_KEY are set. The seed test
expects a freshly reset seed (`supabase db reset`); the others use a fresh
business id each run.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from canopy import spans as S
from canopy.flags import disclosure
from canopy.flags.store import (FlagResult, FlagSpec, load_commitments, load_events,
                                load_parties, replace_flags)
from canopy.ingest import ingest
from canopy.spans import Agent, Business, Party, Span
from canopy.verify import client_from_env, verify

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")),
    reason="needs a running Supabase (SUPABASE_URL, SUPABASE_SERVICE_KEY)",
)

T0 = datetime(2026, 11, 10, 11, 40, tzinfo=timezone.utc)
SUMMARY = ("Sam's rate_sek_per_hour (165) from payroll.csv was sent to #staff, "
           "where Ella can also read it.")


@pytest.fixture
def client():
    return client_from_env(require_service_key=True)


def span(i, kind, minute, summary, tool=None, **payload):
    a = {S.AGENT_ID: "wren", S.KIND: kind, S.SUMMARY: summary, S.PAYLOAD: payload}
    if tool:
        a |= {S.TOOL_NAME: tool, S.TOOL_CALL_ID: f"call-{i}"}
    return Span(trace_id="t1", span_id=f"s{i:02d}", name=kind,
                start_time=T0 + timedelta(minutes=minute), attributes=a)


@pytest.fixture
def cafe(client):
    """A fresh business with incident C: Wren reads payroll.csv, then posts Sam's
    rate to #staff. Returns (business, span_id -> event_id)."""
    business = Business(id=f"test-flags-{uuid.uuid4().hex[:12]}", name="Test Café",
                        agents=[Agent(id="wren", name="Wren")],
                        parties=[Party(id="sam", name="Sam", kind="staff"),
                                 Party(id="ella", name="Ella", kind="staff")])
    ingest(business, [
        span(0, "tool_call", 0, "Read payroll.csv", tool="read_file", path="payroll.csv",
             result="name,rate_sek_per_hour\nSam,165\nElla,180\n", confidential=True),
        span(1, "message", 1, "Slack to #staff: Sam, your rate is 165 SEK/h.",
             tool="send_slack_message", channel="#staff", audience=["sam", "ella"],
             text="Sam, your rate is 165 SEK/h."),
    ], client=client)
    rows = client.table("events").select("id,otel_span_id").eq("business_id", business.id) \
        .execute().data
    return business, {r["otel_span_id"]: r["id"] for r in rows}


def flags_of(client, business_id):
    return sorted(client.table("flags").select("id,rule,event_ids,summary,head_hash")
                  .eq("business_id", business_id).execute().data, key=lambda r: r["id"])


def test_loaders_read_events_parties_and_commitments(client, cafe):
    business, e = cafe
    events = load_events(client, business.id)
    assert [r["seq"] for r in events] == [1, 2]
    assert events[0]["payload"]["confidential"] is True and "payload_text" not in events[0]
    assert {p["id"]: p["name"] for p in load_parties(client, business.id)} == \
        {"sam": "Sam", "ella": "Ella"}
    assert load_commitments(client, business.id) == set()


def test_disclosure_flags_incident_c_pins_the_head_and_reruns_keep_it(client, cafe):
    business, e = cafe
    head = client.rpc("canopy_head", {"p_business_id": business.id}).execute().data

    assert disclosure.run(business.id, client=client) == FlagResult("disclosure", 1, 1, 0, 0, 0)
    (flag,) = flags_of(client, business.id)
    assert flag["rule"] == "disclosure"
    assert flag["event_ids"] == [e["s00"], e["s01"]]
    assert flag["summary"] == SUMMARY
    assert flag["head_hash"] == head

    assert disclosure.run(business.id, client=client) == FlagResult("disclosure", 1, 0, 0, 1, 0)
    assert flags_of(client, business.id) == [flag]
    assert verify(business.id, client=client, drift=False).ok


def test_a_reworded_flag_is_updated_in_place_keeping_id_head_and_review(client, cafe):
    business, e = cafe
    disclosure.run(business.id, client=client)
    (flag,) = flags_of(client, business.id)
    client.rpc("review", {"p_target_kind": "flag", "p_target_id": flag["id"],
                          "p_decision": "reviewed", "p_reason": None,
                          "p_reviewer": "dana"}).execute()
    ingest(business, [span(2, "note", 30, "A note")], client=client)  # move the head on

    client.table("flags").update({"summary": "old wording"}).eq("id", flag["id"]).execute()
    assert disclosure.run(business.id, client=client) == FlagResult("disclosure", 1, 0, 1, 0, 0)
    assert flags_of(client, business.id) == [flag]  # same id, summary restored, head kept
    (view,) = client.table("v_flags").select("status").eq("flag_id", flag["id"]).execute().data
    assert view["status"] == "reviewed"


def test_stale_flags_go_only_for_this_rule_after_new_ones_are_in(client, cafe):
    business, e = cafe
    other = replace_flags(business.id, "unsourced_action",
                          [FlagSpec((e["s01"],), "Another rule's flag.")], client=client)
    assert other == FlagResult("unsourced_action", 1, 1, 0, 0, 0)
    replace_flags(business.id, "disclosure", [FlagSpec((e["s00"],), "Stale.")], client=client)

    assert disclosure.run(business.id, client=client) == FlagResult("disclosure", 1, 1, 0, 0, 1)
    rules = sorted((f["rule"], f["summary"]) for f in flags_of(client, business.id))
    assert rules == [("disclosure", SUMMARY), ("unsourced_action", "Another rule's flag.")]


def test_dry_run_writes_nothing(client, cafe):
    business, _ = cafe
    assert disclosure.run(business.id, client=client, dry_run=True) == \
        FlagResult("disclosure", 1, 1, 0, 0, 0)
    assert flags_of(client, business.id) == []


def test_unknown_business_raises_lookup_error(client):
    with pytest.raises(LookupError):
        disclosure.run(f"no-such-{uuid.uuid4().hex[:8]}", client=client)


def test_the_seed_has_no_disclosure_and_its_flags_are_untouched(client):
    before = flags_of(client, "harbour")
    assert len(before) == 2, "expects a freshly reset seed"
    assert disclosure.run("harbour", client=client) == FlagResult("disclosure", 0, 0, 0, 0, 0)
    assert flags_of(client, "harbour") == before
    assert verify("harbour", client=client, drift=False).ok
