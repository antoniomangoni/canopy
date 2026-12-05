"""derive_links() and canopy link against a running Supabase (docs/specs/B6-derived-links.md).

Skipped unless SUPABASE_URL and SUPABASE_SERVICE_KEY are set. The seed test
expects a freshly reset seed (`supabase db reset`); the others use a fresh
business id each run.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from typer.testing import CliRunner

from canopy import cli
from canopy import spans as S
from canopy.ingest import ingest
from canopy.links import LinkResult, derive_links
from canopy.spans import Agent, Business, Party, Span
from canopy.verify import client_from_env, verify

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")),
    reason="needs a running Supabase (SUPABASE_URL, SUPABASE_SERVICE_KEY)",
)

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)
runner = CliRunner()


@pytest.fixture
def client():
    return client_from_env(require_service_key=True)


def links_of(client, business_id, basis=None):
    q = client.table("links").select("id,from_event,to_event,kind,basis,rationale,head_hash") \
        .eq("business_id", business_id)
    if basis:
        q = q.eq("basis", basis)
    return sorted(q.execute().data, key=lambda r: r["id"])


def span(i, kind, minute, **payload):
    a = {S.AGENT_ID: "pip", S.KIND: kind, S.SUMMARY: f"{kind} {i}", S.PAYLOAD: payload}
    if kind == "input":
        a |= {S.ENTRY_POINT: "inbox", S.ORIGIN: "lee"}
    return Span(trace_id="t1", span_id=f"s{i:02d}", name=kind,
                start_time=T0 + timedelta(minutes=minute), attributes=a)


@pytest.fixture
def cafe(client):
    """A fresh business: an order input with two actions on it, and an agent
    quote with a payment on it. Returns (business, span_id -> event_id)."""
    business = Business(id=f"test-links-{uuid.uuid4().hex[:12]}", name="Test Café",
                        agents=[Agent(id="pip", name="Pip")],
                        parties=[Party(id="lee", name="Lee", kind="customer")])
    ingest(business, [span(0, "input", 0, order_id="1042"),
                      span(1, "tool_call", 1, ref="1042"),
                      span(2, "money", 2, ref="1042"),
                      span(3, "message", 30, ref="Q-1"),
                      span(4, "money", 40, ref="Q-1")], client=client)
    return business, lambda: event_ids(client, business.id)


def event_ids(client, business_id):
    rows = client.table("events").select("id,otel_span_id").eq("business_id", business_id) \
        .execute().data
    return {r["otel_span_id"]: r["id"] for r in rows}


def test_the_seed_already_agrees(client):
    judged = links_of(client, "harbour", "judged")
    before = links_of(client, "harbour", "derived")
    reviews = client.table("reviews").select("*").eq("business_id", "harbour").execute().data
    assert len(judged) == 4 and len(before) == 2, "expects a freshly reset seed"

    result = runner.invoke(cli.app, ["link", "harbour"])
    assert result.exit_code == 0, result.output
    assert "(inserted 0, updated 0, kept 2, removed 0)" in result.stdout
    assert links_of(client, "harbour", "derived") == before
    assert links_of(client, "harbour", "judged") == judged
    assert client.table("reviews").select("*").eq("business_id", "harbour").execute().data \
        == reviews
    assert verify("harbour", client=client, drift=False).ok


def test_first_run_inserts_and_pins_then_rerun_keeps(client, cafe):
    business, ids = cafe
    e = ids()
    head = client.rpc("canopy_head", {"p_business_id": business.id}).execute().data

    assert derive_links(business.id, client=client) == LinkResult(5, 3, 3, 0, 0, 0)
    first = links_of(client, business.id)
    assert {(r["from_event"], r["to_event"]) for r in first} == {
        (e["s00"], e["s01"]), (e["s00"], e["s02"]), (e["s03"], e["s04"])}
    assert all(r["basis"] == "derived" and r["kind"] == "acts_on" for r in first)
    assert all(r["head_hash"] == head for r in first)

    assert derive_links(business.id, client=client) == LinkResult(5, 3, 0, 0, 3, 0)
    assert links_of(client, business.id) == first
    assert verify(business.id, client=client, drift=False).ok


def test_reviews_survive_rebuilds_and_in_place_updates(client, cafe):
    business, ids = cafe
    derive_links(business.id, client=client)
    e = ids()
    (target,) = [r for r in links_of(client, business.id) if r["to_event"] == e["s01"]]
    original_head = target["head_hash"]
    client.rpc("review", {"p_target_kind": "link", "p_target_id": target["id"],
                          "p_decision": "dismissed", "p_reason": "false match",
                          "p_reviewer": "dana"}).execute()

    # Advance the chain head so we prove historical heads are preserved, not re-pinned.
    ingest(business, [span(5, "note", 50)], client=client)
    new_head = client.rpc("canopy_head", {"p_business_id": business.id}).execute().data
    assert new_head != original_head

    assert derive_links(business.id, client=client).kept == 3
    client.table("links").update({"rationale": "edited"}).eq("id", target["id"]).execute()
    r = derive_links(business.id, client=client)
    assert (r.updated, r.kept, r.inserted, r.removed) == (1, 2, 0, 0)

    (after,) = [x for x in links_of(client, business.id) if x["id"] == target["id"]]
    assert after["head_hash"] == original_head
    assert after["rationale"] == target["rationale"]
    (view,) = client.table("v_links").select("status,last_review") \
        .eq("link_id", target["id"]).execute().data
    assert view["status"] == "dismissed"
    assert view["last_review"]["reason"] == "false match"
    assert verify(business.id, client=client, drift=False).ok


def test_judged_links_are_untouched_and_a_late_input_rewires(client, cafe):
    business, ids = cafe
    derive_links(business.id, client=client)
    e = ids()
    head_before = client.rpc("canopy_head", {"p_business_id": business.id}).execute().data
    client.table("links").insert({
        "business_id": business.id, "from_event": e["s03"], "to_event": e["s04"],
        "kind": "acts_on", "basis": "judged", "rationale": "the quote was accepted by phone",
        "evidence": [e["s03"], e["s04"]]}).execute()
    judged = links_of(client, business.id, "judged")

    late = ingest(business, [span(5, "input", 20, ref="Q-1")], client=client)
    assert late.late == 1
    head_after = client.rpc("canopy_head", {"p_business_id": business.id}).execute().data
    assert head_after != head_before
    e = ids()
    r = derive_links(business.id, client=client)
    assert (r.inserted, r.removed, r.kept) == (2, 1, 2)
    derived_rows = links_of(client, business.id, "derived")
    derived_heads = {(x["from_event"], x["to_event"]): x["head_hash"] for x in derived_rows}
    assert derived_heads == {
        (e["s00"], e["s01"]): head_before,
        (e["s00"], e["s02"]): head_before,
        (e["s05"], e["s03"]): head_after,
        (e["s05"], e["s04"]): head_after,
    }
    assert links_of(client, business.id, "judged") == judged
    assert verify(business.id, client=client, drift=False).ok


def test_duplicate_derived_rows_keep_the_reviewed_copy(client, cafe):
    business, ids = cafe
    derive_links(business.id, client=client)
    e = ids()
    (orig,) = [r for r in links_of(client, business.id) if r["to_event"] == e["s01"]]
    (dup,) = client.table("links").insert({
        "business_id": business.id, "from_event": orig["from_event"],
        "to_event": orig["to_event"], "kind": "acts_on", "basis": "derived",
        "rationale": orig["rationale"], "evidence": []}).execute().data
    client.rpc("review", {"p_target_kind": "link", "p_target_id": dup["id"],
                          "p_decision": "dismissed", "p_reason": "keep this copy",
                          "p_reviewer": "dana"}).execute()

    r = derive_links(business.id, client=client)
    assert (r.inserted, r.updated, r.kept, r.removed) == (0, 0, 3, 1)
    remaining_ids = {x["id"] for x in links_of(client, business.id, "derived")}
    assert dup["id"] in remaining_ids and orig["id"] not in remaining_ids
    (view,) = client.table("v_links").select("status,last_review") \
        .eq("link_id", dup["id"]).execute().data
    assert view["status"] == "dismissed"
    assert view["last_review"]["reason"] == "keep this copy"
    assert verify(business.id, client=client, drift=False).ok


def test_dry_run_writes_nothing_even_with_the_anon_key(client, cafe, monkeypatch):
    business, _ = cafe
    monkeypatch.delenv("SUPABASE_SERVICE_KEY")
    if not os.environ.get("SUPABASE_ANON_KEY"):
        pytest.skip("SUPABASE_ANON_KEY not set")
    result = runner.invoke(cli.app, ["link", business.id, "--dry-run"])
    assert result.exit_code == 0, result.output
    assert "would insert 3, update 0, keep 0, remove 0; dry run" in result.stdout
    assert links_of(client, business.id) == []


def test_dry_run_with_the_service_key(client, cafe):
    business, _ = cafe
    result = runner.invoke(cli.app, ["link", business.id, "--dry-run"])
    assert result.exit_code == 0, result.output
    assert links_of(client, business.id) == []


def test_unknown_business_exits_1():
    result = runner.invoke(cli.app, ["link", f"no-such-{uuid.uuid4().hex[:8]}"])
    assert result.exit_code == 1
    assert "unknown business" in result.stderr
