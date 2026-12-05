"""ingest() against a running Supabase (docs/specs/B3-ingest.md).

Skipped unless SUPABASE_URL and SUPABASE_SERVICE_KEY are set. Events cannot be
deleted, so each test uses a fresh business id; `supabase db reset` clears them.
"""

import os
import random
import uuid
from datetime import datetime, timedelta, timezone

import pytest

from canopy import spans as S
from canopy.ingest import IngestError, IngestResult, ingest
from canopy.spans import Agent, Business, Party, Span
from canopy.verify import client_from_env, verify

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")),
    reason="needs a running Supabase (SUPABASE_URL, SUPABASE_SERVICE_KEY)",
)

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)


@pytest.fixture
def client():
    return client_from_env(require_service_key=True)


@pytest.fixture
def business():
    return Business(
        id=f"test-ingest-{uuid.uuid4().hex[:12]}", name="Test Café",
        agents=[Agent(id="pip", name="Pip", role="manager", model="m-1"),
                Agent(id="juno", name="Juno", role="barista")],
        parties=[Party(id="dana", name="Dana", kind="owner"),
                 Party(id="lee", name="Lee", kind="customer")],
    )


def make_spans(n: int = 10) -> list[Span]:
    out = []
    for i in range(n):
        a = {S.AGENT_ID: "pip", S.KIND: "reasoning", S.SUMMARY: f"step {i}",
             S.PAYLOAD: {"text": f"thinking {i}", "amount": 1.5}}
        if i == 0:
            a = {S.AGENT_ID: "pip", S.KIND: "input", S.ENTRY_POINT: "inbox", S.ORIGIN: "lee",
                 S.SUMMARY: "an order"}
        elif i % 3 == 0:
            a = {S.AGENT_ID: "pip", S.KIND: "message", S.TO_AGENT: "juno",
                 S.RESPONSE_MODEL: "m-1", S.SUMMARY: f"tell juno {i}", "extra.attr": i}
        out.append(Span(trace_id="t1", span_id=f"s{i:02d}", name=f"op {i}",
                        start_time=T0 + timedelta(minutes=i), attributes=a))
    random.Random(3).shuffle(out)
    return out


def events(client, business_id):
    return (client.table("events").select("seq,ts,otel_span_id,payload")
            .eq("business_id", business_id).order("seq").execute().data)


def test_a_first_run_loads_everything_in_ts_order(client, business):
    result = ingest(business, make_spans(), client=client)
    assert result == IngestResult(sent=10, inserted=10, skipped=0, late=0)
    rows = events(client, business.id)
    assert [r["seq"] for r in rows] == list(range(1, 11))
    assert [r["otel_span_id"] for r in rows] == [f"s{i:02d}" for i in range(10)]
    assert rows[3]["payload"]["attributes"] == {"extra.attr": 3}
    assert client.table("businesses").select("name").eq("id", business.id).execute().data == \
        [{"name": "Test Café"}]
    assert len(client.table("agents").select("id").eq("business_id", business.id).execute().data) == 2
    assert len(client.table("parties").select("id").eq("business_id", business.id).execute().data) == 2
    assert verify(business.id, client=client, drift=False).ok


def test_a_second_run_adds_nothing(client, business):
    ingest(business, make_spans(), client=client)
    assert ingest(business, make_spans(), client=client) == \
        IngestResult(sent=10, inserted=0, skipped=10, late=0)
    assert len(events(client, business.id)) == 10
    assert verify(business.id, client=client, drift=False).ok


def test_small_batches_give_the_same_result_and_order(client, business):
    assert ingest(business, make_spans(), client=client, batch_size=3) == \
        IngestResult(sent=10, inserted=10, skipped=0, late=0)
    assert [r["otel_span_id"] for r in events(client, business.id)] == \
        [f"s{i:02d}" for i in range(10)]
    assert verify(business.id, client=client, drift=False).ok


def test_a_span_older_than_the_log_is_appended_and_counted_late(client, business):
    ingest(business, make_spans(), client=client)
    old = Span(trace_id="t2", span_id="old", name="late", start_time=T0 - timedelta(days=1),
               attributes={S.AGENT_ID: "juno", S.KIND: "note", S.SUMMARY: "remembered late"})
    assert ingest(business, [old], client=client) == IngestResult(1, 1, 0, 1)
    rows = events(client, business.id)
    assert (rows[-1]["seq"], rows[-1]["otel_span_id"]) == (11, "old")
    assert verify(business.id, client=client, drift=False).ok


def test_no_spans_still_upserts_the_cast(client, business):
    assert ingest(business, [], client=client) == IngestResult(0, 0, 0, 0)
    assert len(client.table("agents").select("id").eq("business_id", business.id).execute().data) == 2
    assert len(client.table("parties").select("id").eq("business_id", business.id).execute().data) == 2


def test_a_run_that_fails_validation_writes_nothing(client, business):
    bad = make_spans()
    bad.append(Span(trace_id="t1", span_id="bad", name="x", start_time=T0,
                    attributes={S.AGENT_ID: "ghost", S.KIND: "note", S.SUMMARY: "x"}))
    with pytest.raises(IngestError):
        ingest(business, bad, client=client)
    assert client.table("businesses").select("id").eq("id", business.id).execute().data == []
    assert events(client, business.id) == []


def test_the_anon_key_cannot_call_ingest_events(business):
    from supabase import create_client

    anon_key = os.environ.get("SUPABASE_ANON_KEY")
    if not anon_key:
        pytest.skip("needs SUPABASE_ANON_KEY")
    anon = create_client(os.environ["SUPABASE_URL"], anon_key)
    with pytest.raises(Exception):
        anon.rpc("ingest_events", {"p_business_id": "harbour", "p_events": []}).execute()
