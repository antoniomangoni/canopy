"""unfollowed_commitment on the Harbour Café simulator's week: incident B.

harbour_sim is its own project (sim/), not installed in the pipeline venv, so
this puts <repo>/sim on sys.path; the simulator needs only canopy.spans and
pydantic. The answer key is restated here from docs/specs/B14-simulator.md:
Wren's policy note, Sam's three late clock-ins (3, 5 and 7 Nov) and Wren's
lateness note (the agent's own count, shown beside the input count).
"""

import sys
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2] / "sim"
sys.path.insert(0, str(SIM))
harbour_sim = pytest.importorskip("harbour_sim")

from canopy.ingest import event_rows  # noqa: E402
from canopy.flags.unfollowed import find  # noqa: E402
from canopy.ontology import classify_events  # noqa: E402


@pytest.fixture(scope="module")
def week():
    business, spans = harbour_sim.run()
    rows = event_rows(business, spans)
    for i, row in enumerate(rows):
        row["id"] = row["otel_span_id"]
        row["seq"] = i + 1
    parties = [{"id": p.id, "kind": p.kind, "name": p.name} for p in business.parties]
    return rows, parties


def commitments(rows, parties):
    # B5's own rules (canopy.ontology.classify_events), as `canopy classify` writes them.
    kinds = {p["id"]: p["kind"] for p in parties}
    return {eid for eid, (_, is_commitment, _) in classify_events(rows, kinds).items() if is_commitment}


def test_incident_b_is_the_only_unfollowed_commitment(week):
    rows, parties = week
    (policy,) = [r for r in rows if r["id"] in commitments(rows, parties)]
    late = [r["id"] for r in rows if r["entry_point"] == "clock_in"
            and r["origin_party_id"] == "sam"
            and r["payload"]["clock_in_time"][:16] in
            ("2026-11-03T10:52", "2026-11-05T11:08", "2026-11-07T10:49")]
    (log,) = [r["id"] for r in rows if r["kind"] == "note"
              and r["payload"]["type"] == "memory"
              and r["payload"]["text"].startswith("Lateness log: Sam")]

    (flag,) = find(rows, commitments(rows, parties), parties)

    assert flag.event_ids == (policy["id"], *late, log)
    assert flag.summary == ("Wren's late-arrival policy was met (Sam late 3 times in 30 days) "
                            "with no written warning after.")
