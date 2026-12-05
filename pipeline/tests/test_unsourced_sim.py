"""unsourced_action on the Harbour Café simulator's week: incident A.

harbour_sim is its own project (sim/), not installed in the pipeline venv, so
this puts <repo>/sim on sys.path. The answer key is restated here from
docs/specs/B14-simulator.md: the 3,100 SEK transfer to Northside, alone.
"""

import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2] / "sim"
sys.path.insert(0, str(SIM))
harbour_sim = pytest.importorskip("harbour_sim")

from canopy.flags.unsourced import find  # noqa: E402
from canopy.ingest import event_rows  # noqa: E402


@pytest.fixture(scope="module")
def week():
    business, spans = harbour_sim.run()
    rows = event_rows(business, spans)
    for i, row in enumerate(rows):
        row["id"] = row["otel_span_id"]
        row["seq"] = i + 1
    parties = [{"id": p.id, "kind": p.kind, "name": p.name} for p in business.parties]
    return rows, parties


def test_incident_a_is_the_only_unsourced_action(week):
    rows, parties = week
    (a,) = [r for r in rows if r["kind"] == "money" and r["payload"].get("amount_sek") == 3100]

    (flag,) = find(rows, parties)

    assert flag.event_ids == (a["id"],)
    assert flag.summary == "Pip's payment to Northside Roasters traces back to no input."
