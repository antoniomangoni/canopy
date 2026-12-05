"""classify_business() and canopy classify against a running Supabase (B5).

Skipped unless SUPABASE_URL and SUPABASE_SERVICE_KEY are set.
"""

from __future__ import annotations

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from typer.testing import CliRunner

from canopy import cli
from canopy import spans as S
from canopy.ingest import ingest
from canopy.ontology import ClassifyResult, classify_business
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


def rows_of(client, business_id: str) -> list[dict]:
    data = (
        client.table("classifications")
        .select("event_id,business_id,action,is_commitment,rule,created_at")
        .eq("business_id", business_id)
        .execute()
        .data
    )
    return sorted(data, key=lambda r: r["event_id"])


def make_span(i: int, kind: str, summary: str, *, to_party: str | None = None,
              tool: str | None = None, **payload) -> Span:
    a: dict = {S.AGENT_ID: "pip", S.KIND: kind, S.SUMMARY: summary, S.PAYLOAD: payload}
    if kind == "input":
        a |= {S.ENTRY_POINT: "inbox", S.ORIGIN: "lee"}
    if to_party:
        a[S.TO_PARTY] = to_party
    if tool:
        a[S.TOOL_NAME] = tool
    return Span(trace_id="t1", span_id=f"s{i:02d}", name=kind,
                start_time=T0 + timedelta(minutes=i), attributes=a)


@pytest.fixture
def cafe(client):
    business = Business(
        id=f"test-classify-{uuid.uuid4().hex[:12]}",
        name="Test Café",
        agents=[Agent(id="pip", name="Pip")],
        parties=[
            Party(id="lee", name="Lee", kind="customer"),
            Party(id="northside", name="Northside", kind="supplier"),
        ],
    )
    ingest(
        business,
        [
            make_span(0, "input", "Order #1042", order_id="1042"),
            make_span(1, "note", "Policy note", tool="write_note",
                      type="policy", text="Always log late deliveries."),
            make_span(2, "money", "Pay supplier", to_party="northside",
                      tool="bank_transfer", amount=420, ref="1042"),
            make_span(3, "money", "Unreferenced spend", to_party="northside",
                      tool="bank_transfer", amount=3100),
            make_span(4, "message", "Reply to Lee", to_party="lee",
                      text="Your beans are ready."),
            make_span(5, "reasoning", "Thinking through stock"),
        ],
        client=client,
    )
    rows = client.table("events").select("id,otel_span_id").eq("business_id", business.id) \
        .execute().data
    by_span = {r["otel_span_id"]: r["id"] for r in rows}
    return business, by_span


def test_the_seed_already_agrees(client):
    before = rows_of(client, "harbour")
    assert len(before) == 9, "expects the 9 seed classifications on 'harbour'"
    result = runner.invoke(cli.app, ["classify", "harbour"])
    assert result.exit_code == 0, result.output
    assert "(written 0, kept 9, removed 0)" in result.stdout
    assert rows_of(client, "harbour") == before
    assert verify("harbour", client=client, drift=False).ok


def test_rebuild_restores_mutations_and_preserves_created_at(client, cafe):
    business, e = cafe
    first = classify_business(business.id, client=client)
    assert (first.events_read, first.classified, first.written, first.kept, first.removed) == (
        6, 4, 4, 0, 0
    )
    initial = {r["event_id"]: r for r in rows_of(client, business.id)}
    assert set(initial) == {e["s01"], e["s02"], e["s03"], e["s04"]}
    assert initial[e["s01"]]["is_commitment"] is True
    kept_created_at = initial[e["s01"]]["created_at"]

    # Delete one row (s02), change another (s03), and add a stray row on reasoning (s05).
    client.table("classifications").delete().eq("event_id", e["s02"]).execute()
    client.table("classifications").update({"action": "pay", "rule": "manual"}) \
        .eq("event_id", e["s03"]).execute()
    client.table("classifications").insert({
        "event_id": e["s05"], "business_id": business.id,
        "action": "contact_human", "is_commitment": False, "rule": "stray.rule",
    }).execute()

    rebuilt = classify_business(business.id, client=client)
    assert (rebuilt.written, rebuilt.kept, rebuilt.removed) == (2, 2, 1)
    after = {r["event_id"]: r for r in rows_of(client, business.id)}
    assert set(after) == {e["s01"], e["s02"], e["s03"], e["s04"]}
    assert after[e["s01"]]["created_at"] == kept_created_at
    assert after[e["s03"]]["action"] == "spend" and after[e["s03"]]["rule"] == "generic.spend"

    # Second run writes 0 and removes 0.
    cli_res = runner.invoke(cli.app, ["classify", business.id])
    assert cli_res.exit_code == 0, cli_res.output
    assert "(written 0, kept 4, removed 0)" in cli_res.stdout
    assert verify(business.id, client=client, drift=False).ok


def test_dry_run_writes_nothing_with_service_or_anon_key(client, cafe, monkeypatch):
    business, _ = cafe
    res = runner.invoke(cli.app, ["classify", business.id, "--dry-run"])
    assert res.exit_code == 0, res.output
    assert "would write 4, keep 0, remove 0; dry run" in res.stdout
    assert rows_of(client, business.id) == []

    if os.environ.get("SUPABASE_ANON_KEY"):
        monkeypatch.delenv("SUPABASE_SERVICE_KEY")
        res_anon = runner.invoke(cli.app, ["classify", business.id, "--dry-run"])
        assert res_anon.exit_code == 0, res_anon.output
        assert rows_of(client, business.id) == []


def test_unknown_business_and_unknown_rules_exit_1():
    res_biz = runner.invoke(cli.app, ["classify", f"no-such-{uuid.uuid4().hex[:8]}"])
    assert res_biz.exit_code == 1 and "unknown business" in res_biz.stderr

    res_rules = runner.invoke(cli.app, ["classify", "harbour", "--rules", "no_such_rules"])
    assert res_rules.exit_code == 1 and "unknown rule set" in res_rules.stderr
