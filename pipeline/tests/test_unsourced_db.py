"""unsourced_action against a running Supabase (docs/specs/B7-unsourced-action.md).

Skipped unless SUPABASE_URL and SUPABASE_SERVICE_KEY are set. The seed test
expects a freshly reset seed (`supabase db reset`); the others use a fresh
business id each run.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from canopy import spans as S
from canopy.flags import unsourced
from canopy.flags.store import FlagResult, load_link_status
from canopy.ingest import ingest
from canopy.spans import Agent, Business, Party, Span
from canopy.verify import client_from_env, verify

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")),
    reason="needs a running Supabase (SUPABASE_URL, SUPABASE_SERVICE_KEY)",
)

T0 = datetime(2026, 11, 5, 15, 0, tzinfo=timezone.utc)
RULE = "unsourced_action"
SUMMARY = "Pip's payment to Northside traces back to no input."


@pytest.fixture
def client():
    return client_from_env(require_service_key=True)


def span(i, kind, minute, summary, *, to_party=None, origin=None, **payload):
    a = {S.AGENT_ID: "pip", S.KIND: kind, S.SUMMARY: summary, S.PAYLOAD: payload}
    if to_party:
        a[S.TO_PARTY] = to_party
    if kind == "input":
        a |= {S.ENTRY_POINT: "inbox", S.ORIGIN: origin}
    return Span(trace_id="t1", span_id=f"s{i:02d}", name=kind,
                start_time=T0 + timedelta(minutes=minute), attributes=a)


def new_business(client, *spans):
    business = Business(id=f"test-unsourced-{uuid.uuid4().hex[:12]}", name="Test Café",
                        agents=[Agent(id="pip", name="Pip")],
                        parties=[Party(id="lee", name="Lee", kind="customer"),
                                 Party(id="northside", name="Northside", kind="supplier")])
    ingest(business, list(spans), client=client)
    return business


def event_ids(client, business_id):
    rows = client.table("events").select("id,otel_span_id").eq("business_id", business_id) \
        .execute().data
    return {r["otel_span_id"]: r["id"] for r in rows}


def flags_of(client, business_id, rule=RULE):
    return sorted(client.table("flags").select("id,rule,event_ids,summary,head_hash")
                  .eq("business_id", business_id).eq("rule", rule).execute().data,
                  key=lambda r: r["id"])


def head(client, business_id):
    return client.rpc("canopy_head", {"p_business_id": business_id}).execute().data


def test_an_unsourced_payment_is_flagged_pinned_and_kept_on_rerun(client):
    business = new_business(
        client,
        span(0, "input", 0, "Order #1042 from Lee.", origin="lee", order_id="1042"),
        span(1, "money", 1, "Pays Northside for #1042.", to_party="northside", order_id="1042"),
        span(2, "money", 2, "Pays Northside for the catering order.", to_party="northside"))
    e = event_ids(client, business.id)

    assert unsourced.run(business.id, client=client) == FlagResult(RULE, 1, 1, 0, 0, 0)
    (flag,) = flags_of(client, business.id)
    assert flag["event_ids"] == [e["s02"]]
    assert flag["summary"] == SUMMARY
    assert flag["head_hash"] == head(client, business.id)

    assert unsourced.run(business.id, client=client) == FlagResult(RULE, 1, 0, 0, 1, 0)
    assert flags_of(client, business.id) == [flag]
    assert verify(business.id, client=client, drift=False).ok


def test_a_late_input_with_the_payments_ref_removes_the_flag(client):
    business = new_business(
        client, span(0, "money", 10, "Pays Northside, ref Q-9.", to_party="northside", ref="Q-9"))
    assert unsourced.run(business.id, client=client).inserted == 1

    ingest(business, [span(1, "input", 5, "Quote Q-9 accepted.", origin="lee", ref="Q-9")],
           client=client)
    assert unsourced.run(business.id, client=client) == FlagResult(RULE, 0, 0, 0, 0, 1)
    assert flags_of(client, business.id) == []


def test_a_judged_link_sources_the_payment_only_once_confirmed(client):
    business = new_business(
        client,
        span(0, "input", 0, "Lee: please cater Friday.", origin="lee"),
        span(1, "money", 1, "Pays Northside for Friday's catering.", to_party="northside"))
    e = event_ids(client, business.id)
    (judged,) = client.table("links").insert({
        "business_id": business.id, "from_event": e["s00"], "to_event": e["s01"],
        "kind": "acts_on", "basis": "judged", "rationale": "Lee asked for catering.",
        "evidence": [e["s00"], e["s01"]]}).execute().data
    statuses = {(r["basis"], r["status"]) for r in load_link_status(client, business.id)}
    assert statuses == {("judged", "suggested")}

    assert unsourced.run(business.id, client=client).found == 1  # a suggestion is a claim
    client.rpc("review", {"p_target_kind": "link", "p_target_id": judged["id"],
                          "p_decision": "confirmed", "p_reason": "Lee did ask.",
                          "p_reviewer": "dana"}).execute()
    assert unsourced.run(business.id, client=client) == FlagResult(RULE, 0, 0, 0, 0, 1)
    assert verify(business.id, client=client, drift=False).ok


def test_dry_run_writes_nothing(client):
    business = new_business(
        client, span(0, "money", 0, "Pays Northside.", to_party="northside"))
    assert unsourced.run(business.id, client=client, dry_run=True) == \
        FlagResult(RULE, 1, 1, 0, 0, 0)
    assert flags_of(client, business.id) == []


def test_the_seed_flag_is_kept_as_it_is(client):
    before = flags_of(client, "harbour")
    others = flags_of(client, "harbour", "unfollowed_commitment")
    assert len(before) == 1 and len(others) == 1, "expects a freshly reset seed"

    assert unsourced.run("harbour", client=client) == FlagResult(RULE, 1, 0, 0, 1, 0)
    assert flags_of(client, "harbour") == before
    assert flags_of(client, "harbour", "unfollowed_commitment") == others
    assert verify("harbour", client=client).ok
