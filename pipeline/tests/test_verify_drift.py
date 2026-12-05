"""B9 drift check (docs/specs/B9-drift-check.md), with no database.

The stored rows are built by running the same pure functions the writers use
on the Harbour Café simulator's week (the path test_unfollowed_sim.py takes),
then edited by hand to look like drift.
"""

import dataclasses
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import pytest

SIM = Path(__file__).resolve().parents[2] / "sim"
sys.path.insert(0, str(SIM))
harbour_sim = pytest.importorskip("harbour_sim")

from canopy import verify as verify_mod  # noqa: E402
from canopy.flags import RULES  # noqa: E402
from canopy.flags import disclosure, unfollowed, unsourced  # noqa: E402
from canopy.ingest import event_rows  # noqa: E402
from canopy.links import derive_links_for_events  # noqa: E402
from canopy.ontology import classify_events  # noqa: E402
from canopy.verify import Stored, check_drift, event_hash  # noqa: E402

AS_OF = datetime(2026, 12, 5, tzinfo=timezone.utc)


@pytest.fixture(scope="module")
def week():
    business, spans = harbour_sim.run()
    rows = event_rows(business, spans)
    for i, row in enumerate(rows):
        row["id"] = row["otel_span_id"]
        row["seq"] = i + 1
    parties = [{"id": p.id, "kind": p.kind, "name": p.name} for p in business.parties]
    return business.id, rows, parties


def build_stored(rows, parties, link_status=None) -> Stored:
    """What classify, link and flag would have written. `link_status` is v_links;
    by default every derived link, unreviewed (so confirmed)."""
    kinds = {p["id"]: p["kind"] for p in parties}
    sparse = {e: r for e, r in classify_events(rows, kinds).items() if r[0] is not None or r[1]}
    commitments = {e for e, r in sparse.items() if r[1]}
    links = derive_links_for_events(rows)
    if link_status is None:
        link_status = [{"from_event": l.from_event, "to_event": l.to_event, "kind": l.kind,
                        "basis": "derived", "status": "confirmed"} for l in links]
    flags = [("disclosure", f) for f in disclosure.find(rows, parties)]
    flags += [("unsourced_action", f) for f in unsourced.find(rows, parties, link_status)]
    flags += [("unfollowed_commitment", f)
              for f in unfollowed.find(rows, commitments, parties, as_of=AS_OF)]
    return Stored(
        classifications=[{"event_id": e, "action": a, "is_commitment": c, "rule": r}
                         for e, (a, c, r) in sparse.items()],
        derived_links=[{"id": f"l{i}", "from_event": l.from_event, "to_event": l.to_event,
                        "kind": l.kind, "rationale": l.rationale} for i, l in enumerate(links)],
        flags=[{"id": f"f{i}", "rule": rule, "event_ids": list(f.event_ids), "summary": f.summary}
               for i, (rule, f) in enumerate(flags)],
        link_status=link_status,
    )


@pytest.fixture
def stored(week):
    _, rows, parties = week
    return build_stored(rows, parties)


def drift(week, stored, **kw):
    b, rows, parties = week
    return check_drift(b, rows, parties, stored, as_of=AS_OF, **kw)


def rules_of(problems):
    return [p["rule"] for p in problems]


def test_an_unchanged_store_reports_nothing(week, stored):
    problems, summary = drift(week, stored)
    assert problems == []
    assert summary["classifications"] == len(stored.classifications) > 0
    assert summary["derived_links"] == len(stored.derived_links) > 0
    assert summary["flags"] == {"unfollowed_commitment": 1, "disclosure": 1, "unsourced_action": 1}
    assert summary["skipped_rules"] == []


def test_payload_text_rows_give_the_same_answer(week, stored):
    b, rows, parties = week
    as_text = [{**{k: v for k, v in r.items() if k != "payload"},
                "payload_text": json.dumps(r["payload"])} for r in rows]
    assert check_drift(b, as_text, parties, stored, as_of=AS_OF)[0] == []


def test_a_changed_classification_is_reported_once(week, stored):
    _, rows, _ = week
    (policy,) = [c for c in stored.classifications if c["is_commitment"]]
    policy["is_commitment"] = False
    problems, _ = drift(week, stored)
    seq = next(r["seq"] for r in rows if r["id"] == policy["event_id"])
    assert rules_of(problems) == ["drift_classification"]
    assert problems[0]["seq"] == seq
    assert problems[0]["detail"].startswith("stored ")


def test_missing_and_unexpected_classifications(week, stored):
    gone = stored.classifications.pop(0)
    _, rows, _ = week
    extra = next(r["id"] for r in rows
                 if r["id"] not in {c["event_id"] for c in stored.classifications}
                 and r["id"] != gone["event_id"])
    stored.classifications.append({"event_id": extra, "action": "pay",
                                   "is_commitment": False, "rule": "made.up"})
    problems, _ = drift(week, stored)
    details = sorted(p["detail"].split(":")[0] for p in problems)
    assert rules_of(problems) == ["drift_classification"] * 2
    assert details == ["missing", "unexpected"]


def test_a_deleted_and_a_bogus_derived_link(week, stored):
    _, rows, _ = week
    stored.derived_links.pop(0)
    stored.derived_links.append({"id": "bogus", "from_event": rows[0]["id"],
                                 "to_event": rows[1]["id"], "kind": "acts_on"})
    problems, _ = drift(week, stored)
    assert rules_of(problems) == ["drift_link", "drift_link"]
    assert [p["detail"].split(":")[0] for p in problems] == ["missing", "unexpected"]
    assert problems[1]["seq"] == 2
    assert problems[1]["detail"] == "unexpected: acts_on from seq 1 to seq 2"


def test_a_deleted_and_an_added_flag(week, stored):
    _, rows, _ = week
    stored.flags = [f for f in stored.flags if f["rule"] != "disclosure"]
    stored.flags.append({"id": "x", "rule": "disclosure",
                         "event_ids": [rows[2]["id"], rows[0]["id"]], "summary": "made up"})
    problems, _ = drift(week, stored)
    assert rules_of(problems) == ["drift_flag", "drift_flag"]
    assert problems[0]["detail"].startswith("disclosure: missing flag on seq ")
    assert problems[1]["detail"] == "disclosure: unexpected flag on seq 1, 3"


def test_wording_is_not_compared(week, stored):
    for f in stored.flags:
        f["summary"] = "reworded"
    for link in stored.derived_links:
        link["rationale"] = "reworded"
    assert drift(week, stored)[0] == []


def test_hand_written_flags_of_unknown_rules_are_not_compared(week, stored):
    stored.flags.append({"id": "h", "rule": "hand_written", "event_ids": ["nope"]})
    assert drift(week, stored)[0] == []


def test_unimplemented_and_missing_rules_are_skipped(week, stored, monkeypatch):
    import types

    stub = types.ModuleType("canopy_test_stub_rule")

    def find(events):
        raise NotImplementedError

    stub.find = find
    monkeypatch.setitem(sys.modules, "canopy_test_stub_rule", stub)
    rules = {**RULES, "stub": "canopy_test_stub_rule", "ghost": "canopy.flags.no_such_rule"}
    stored.flags.append({"id": "s", "rule": "stub", "event_ids": ["a"]})
    stored.flags.append({"id": "g", "rule": "ghost", "event_ids": ["b"]})
    problems, summary = drift(week, stored, rules=rules)
    assert problems == []
    assert summary["skipped_rules"] == ["stub", "ghost"]
    assert set(summary["flags"]) == {"unfollowed_commitment", "disclosure", "unsourced_action"}


def test_a_malformed_payload_is_a_drift_error(week, stored):
    b, rows, parties = week
    bad = [dict(r) for r in rows]
    bad[0] = {k: v for k, v in bad[0].items() if k != "payload"}
    bad[0]["payload_text"] = "{not json"
    problems, _ = check_drift(b, bad, parties, stored, as_of=AS_OF)
    errors = [p for p in problems if p["rule"] == "drift_error"]
    assert errors and errors[0]["detail"].startswith("classifications: ")


# verify() with a fake client ---------------------------------------------------------

class FakeQuery:
    def __init__(self, client, table):
        self.client, self.table, self.filters, self.bounds = client, table, {}, None

    def select(self, *_):
        return self

    def eq(self, column, value):
        self.filters[column] = value
        return self

    def order(self, *_):
        return self

    def range(self, a, b):
        self.bounds = (a, b)
        return self

    def execute(self):
        self.client.read.append(self.table)
        rows = [r for r in self.client.tables.get(self.table, [])
                if all(r.get(k, v) == v for k, v in self.filters.items())]
        if self.bounds:
            rows = rows[self.bounds[0]:self.bounds[1] + 1]
        return dataclasses.make_dataclass("R", ["data"])(rows)


class FakeClient:
    def __init__(self, tables):
        self.tables, self.read = tables, []

    def table(self, name):
        return FakeQuery(self, name)

    def rpc(self, name, params):  # verify_chain: agrees with a clean walk
        self.tables["rpc"] = [{"ok": True, "first_bad_seq": None,
                               "events_checked": len(self.tables["events"])}]
        return FakeQuery(self, "rpc")


def chained(b, rows):
    """The sim rows as the database would hold them: chained, payload as text."""
    out, prev = [], None
    for r in rows:
        r = {**r, "business_id": b, "prev_hash": prev,
             "recorded_at": r.get("recorded_at") or r["ts"]}
        r["hash"] = event_hash(r)
        prev = r["hash"]
        text = json.dumps(r.pop("payload"))
        out.append({**r, "payload_text": text})
    return out


@pytest.fixture
def fake(week, stored):
    b, rows, parties = week
    tables = {
        "events": chained(b, rows),
        "parties": parties,
        "classifications": stored.classifications,
        "links": [{**l, "basis": "derived"} for l in stored.derived_links],
        "flags": stored.flags,
        "reviews": [],
        "v_links": stored.link_status,
    }
    for t in ("links", "flags"):
        for r in tables[t]:
            r.setdefault("head_hash", None)
    return b, FakeClient(tables)


def test_verify_without_drift_reads_no_derived_tables(fake):
    b, client = fake
    report = verify_mod.verify(b, client=client, drift=False)
    assert report.businesses[0]["drift_checked"] is False
    assert "parties" not in client.read and "classifications" not in client.read


def test_verify_with_drift_checks_the_derived_tables(fake, monkeypatch):
    b, client = fake
    real = verify_mod.check_drift
    monkeypatch.setattr(verify_mod, "check_drift",
                        lambda *a, **k: real(*a, as_of=AS_OF, **k))
    report = verify_mod.verify(b, client=client)
    assert {"parties", "classifications"} <= set(client.read)
    assert report.businesses[0]["drift_checked"] is True
    assert not [p for p in report.problems if p["rule"].startswith("drift")], report.problems
    client.tables["classifications"].pop()
    report = verify_mod.verify(b, client=client)
    assert "drift_classification" in rules_of(report.problems)


def test_a_confirmed_judged_link_counts_as_canopy_flag_counted_it(week):
    """Confirming a judged link that sources incident A's payment removes its
    unsourced_action flag on the next `canopy flag`; verify must agree, not
    report the flag as missing."""
    _, rows, parties = week
    (pay,) = [r for r in rows if r["kind"] == "money" and r["payload"].get("amount_sek") == 3100]
    source = next(r for r in rows if r["kind"] == "input" and r.get("origin_party_id")
                  and r["seq"] < pay["seq"])
    derived = build_stored(rows, parties).link_status
    judged = {"from_event": source["id"], "to_event": pay["id"], "kind": "acts_on",
              "basis": "judged", "status": "confirmed"}
    stored = build_stored(rows, parties, link_status=[*derived, judged])
    assert not [f for f in stored.flags if f["rule"] == "unsourced_action"]
    assert drift(week, stored)[0] == []
