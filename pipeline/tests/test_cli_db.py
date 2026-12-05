"""canopy ingest and canopy verify against a running Supabase (docs/specs/B4-cli.md).

Skipped unless SUPABASE_URL and SUPABASE_SERVICE_KEY are set. Each run uses a
fresh business id; `supabase db reset` clears them.
"""

import os
import uuid
from datetime import datetime, timedelta, timezone

import pytest
from typer.testing import CliRunner

from canopy import cli
from canopy import spans as S
from canopy.spans import Agent, Business, Party, Span, write_spans

pytestmark = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")),
    reason="needs a running Supabase (SUPABASE_URL, SUPABASE_SERVICE_KEY)",
)

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)


def test_ingest_twice_then_verify(tmp_path):
    business = Business(id=f"test-cli-{uuid.uuid4().hex[:12]}", name="Test Café",
                        agents=[Agent(id="pip", name="Pip")],
                        parties=[Party(id="lee", name="Lee", kind="customer")])
    spans = [Span(trace_id="t1", span_id=f"s{i}", name="note", start_time=T0 + timedelta(minutes=i),
                  attributes={S.AGENT_ID: "pip", S.KIND: "note", S.SUMMARY: f"note {i}"})
             for i in range(4)]
    path = tmp_path / "spans.jsonl"
    write_spans(path, business, spans)
    runner = CliRunner()

    first = runner.invoke(cli.app, ["ingest", str(path)])
    assert first.exit_code == 0, first.output
    assert first.stdout == f"{business.id}: sent 4, inserted 4, skipped 0, late 0\n"

    second = runner.invoke(cli.app, ["ingest", str(path), "--batch-size", "2"])
    assert second.exit_code == 0, second.output
    assert second.stdout == f"{business.id}: sent 4, inserted 0, skipped 4, late 0\n"

    checked = runner.invoke(cli.app, ["verify", "--business", business.id])
    assert checked.exit_code == 0, checked.output
    assert checked.stdout.startswith(f"{business.id}: 4 events, chain ok")
