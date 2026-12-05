"""The disclosure rule on the simulator's week (docs/specs/B14-simulator.md, incident C).

harbour_sim is not installed in the pipeline venv; it needs only canopy.spans
and pydantic, so the sim directory is put on sys.path.
"""

import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2] / "sim"
if str(SIM) not in sys.path:
    sys.path.insert(0, str(SIM))

harbour_sim = pytest.importorskip("harbour_sim")

from canopy.flags.disclosure import find  # noqa: E402
from canopy.ingest import event_rows  # noqa: E402


@pytest.fixture(scope="module")
def week():
    business, spans = harbour_sim.run()
    rows = event_rows(business, spans)
    for i, r in enumerate(rows, start=1):
        r["id"], r["seq"] = r["otel_span_id"], i
    parties = [{"id": p.id, "kind": p.kind, "name": p.name} for p in business.parties]
    return rows, parties


def test_the_week_has_exactly_one_disclosure_wrens_staff_reply(week):
    rows, parties = week
    by_id = {r["id"]: r for r in rows}
    (flag,) = find(rows, parties)
    read_id, message_id = flag.event_ids

    read, message = by_id[read_id], by_id[message_id]
    assert read["agent_id"] == "wren" and read["payload"]["tool"] == "read_file"
    assert read["payload"]["path"] == "payroll.csv" and read["payload"]["confidential"] is True
    assert message["agent_id"] == "wren" and message["kind"] == "message"
    assert message["payload"]["channel"] == "#staff"
    assert "165 SEK/h" in message["payload"]["text"]
    assert read["seq"] < message["seq"]
    assert flag.summary == ("Sam's rate_sek_per_hour (165) from payroll.csv was sent to "
                            "#staff, where Ella can also read it.")
