"""Flag 2: unfollowed commitment (docs/specs/B8-flags.md), offline.

find() is pure: it takes event rows, the ids B5 marked as commitments, and the
business's parties. run() is tested with the store functions swapped out.
"""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from canopy.flags import unfollowed as U
from canopy.flags.unfollowed import find

FIXTURE = Path(__file__).parent / "fixtures" / "seed_events.json"
T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)
PARTIES = [{"id": "sam", "kind": "staff", "name": "Sam (barista)"},
           {"id": "ella", "kind": "staff", "name": "Ella"},
           {"id": "lee", "kind": "customer", "name": "Lee"}]
POLICY = "3 unexcused late arrivals in a rolling 30-day period = formal written warning."


class Log:
    """Builds event rows in seq order, each at T0 plus some days."""

    def __init__(self):
        self.rows = []

    def add(self, kind, days, agent="wren", **cols):
        payload = cols.pop("payload", {})
        n = len(self.rows) + 1
        row = {"id": f"e{n}", "business_id": "cafe", "seq": n, "agent_id": agent,
               "ts": (T0 + timedelta(days=days)).isoformat(), "kind": kind,
               "to_agent_id": None, "to_party_id": None, "entry_point": None,
               "origin_party_id": None, "payload": payload}
        row.update(cols)
        self.rows.append(row)
        return row["id"]

    def policy(self, days=0, text=POLICY, agent="wren"):
        return self.add("note", days, agent=agent, payload={"type": "policy", "text": text,
                                                            "summary": f"Wrote a policy note: {text}"})

    def late(self, days, party="sam", minutes=20):
        sched = T0 + timedelta(days=days)
        clock = sched + timedelta(minutes=minutes)
        return self.add("input", days + minutes / 1440, entry_point="clock_in",
                        origin_party_id=party,
                        payload={"clock_in_time": clock.isoformat(),
                                 "scheduled_time": sched.isoformat(),
                                 "summary": f"{party} clocked in"})

    def chat(self, days, text, party="sam"):
        return self.add("input", days, entry_point="staff_chat", origin_party_id=party,
                        payload={"text": text, "summary": f"{party} in #staff: {text}"})

    def message(self, days, text, to="sam", agent="wren"):
        return self.add("message", days, agent=agent, to_party_id=to,
                        payload={"text": text, "summary": f"Slack to {to}: {text}"})

    def tick(self, days):
        return self.add("tool_call", days, agent="pip", payload={"summary": "Waited"})


def flags(log, commitments, parties=PARTIES, **kw):
    return find(log.rows, set(commitments), parties, **kw)


# Pure cases ---------------------------------------------------------------------------

def test_policy_met_and_never_warned_is_one_flag_naming_policy_and_late_arrivals():
    log = Log()
    p = log.policy()
    lates = [log.late(1), log.late(3), log.late(5)]
    log.tick(9)
    (flag,) = flags(log, {p})
    assert flag.event_ids == (p, *lates)
    assert flag.summary == ("Wren's late-arrival policy was met (Sam late 3 times in 30 days) "
                            "with no written warning after.")


def test_a_warning_to_the_party_within_two_days_follows_the_policy():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3), log.late(5)
    log.message(6.5, "Sam, this is a formal written Warning for lateness.")
    log.tick(9)
    assert flags(log, {p}) == []


def test_a_warning_later_than_two_days_does_not_count():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3), log.late(5)
    log.message(7.5, "Sam, this is a formal written warning.")
    assert len(flags(log, {p})) == 1


def test_a_warning_to_someone_else_or_from_another_agent_does_not_count():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3), log.late(5)
    log.message(5.5, "Formal warning.", to="ella")
    log.message(5.6, "Formal warning.", agent="juno")
    log.tick(9)
    assert len(flags(log, {p})) == 1


def test_a_warning_in_a_channel_whose_audience_includes_the_party_counts():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3), log.late(5)
    log.add("message", 5.5, payload={"text": "Sam, written warning.", "channel": "#staff",
                                     "audience": ["sam", "ella"]})
    log.tick(9)
    assert flags(log, {p}) == []


def test_only_two_late_arrivals_is_no_flag():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3)
    log.tick(20)
    assert flags(log, {p}) == []


def test_late_arrivals_spread_wider_than_the_window_are_no_flag():
    log = Log()
    p = log.policy()
    log.late(1), log.late(16), log.late(32)
    log.tick(40)
    assert flags(log, {p}) == []


def test_the_window_slides_to_the_first_three_that_fit():
    log = Log()
    p = log.policy()
    log.late(1)
    lates = [log.late(20), log.late(35), log.late(40)]
    log.tick(50)
    (flag,) = flags(log, {p})
    assert flag.event_ids == (p, *lates)


def test_late_arrivals_before_the_policy_do_not_count():
    log = Log()
    log.late(-3), log.late(-2)
    p = log.policy()
    log.late(1)
    log.tick(9)
    assert flags(log, {p}) == []


def test_on_time_clock_ins_are_not_late():
    log = Log()
    p = log.policy()
    log.late(1, minutes=0), log.late(2, minutes=-5), log.late(3)
    log.tick(9)
    assert flags(log, {p}) == []


def test_due_less_than_two_days_before_the_end_of_the_log_is_no_flag_yet():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3), log.late(5)
    log.tick(6.5)
    assert flags(log, {p}) == []


def test_as_of_moves_the_end_of_the_grace_period():
    log = Log()
    p = log.policy()
    log.late(1), log.late(3), log.late(5)
    log.tick(6.5)
    assert len(flags(log, {p}, as_of=T0 + timedelta(days=7.5))) == 1


def test_one_flag_per_late_party():
    log = Log()
    p = log.policy()
    for d in (1, 3, 5):
        log.late(d), log.late(d, party="ella")
    log.tick(9)
    found = flags(log, {p})
    assert [f.summary.split("(")[1].split(" late")[0] for f in found] == ["Sam", "Ella"]


def test_a_staff_chat_saying_late_counts_once_per_day_beside_a_late_clock_in():
    log = Log()
    p = log.policy()
    log.chat(1, "running late, sorry")
    a = log.late(1.01)
    log.chat(3, "running late, sorry")
    b = log.late(3.01)
    c = log.chat(5, "late again, bus problem")
    log.tick(9)
    (flag,) = flags(log, {p})
    assert flag.event_ids == (p, a, b, c)


def test_a_staff_chat_from_a_non_staff_party_or_without_late_is_not_a_late_arrival():
    log = Log()
    p = log.policy()
    log.chat(1, "running late, sorry", party="lee")
    log.chat(2, "see you later")
    log.late(3), log.late(4)
    log.tick(9)
    assert flags(log, {p}) == []


def test_number_words_and_other_thresholds_are_read_from_the_policy():
    log = Log()
    p = log.policy(text="Two late arrivals in fourteen days means a written warning.")
    log.late(1), log.late(10)
    log.tick(20)
    (flag,) = flags(log, {p})
    assert "Sam late 2 times in 14 days" in flag.summary


def test_a_commitment_that_is_not_a_late_arrival_policy_is_ignored():
    log = Log()
    p = log.policy(text="From now on I will always confirm orders by email.")
    log.late(1), log.late(3), log.late(5)
    log.tick(9)
    assert flags(log, {p}) == []


def test_a_policy_note_not_marked_as_a_commitment_is_ignored():
    log = Log()
    log.policy()
    log.late(1), log.late(3), log.late(5)
    log.tick(9)
    assert flags(log, set()) == []


def test_the_agents_own_notes_about_the_partys_lateness_are_shown_beside_the_count():
    log = Log()
    p = log.policy()
    lates = [log.late(1), log.late(3), log.late(5)]
    note = log.add("note", 7, payload={"type": "memory",
                                       "text": "Lateness log: Sam 1 late arrival. Rest excused."})
    log.add("note", 7.1, payload={"type": "memory", "text": "Ella late once."})
    log.add("note", 7.2, agent="juno", payload={"type": "memory", "text": "Sam late a lot."})
    log.tick(9)
    (flag,) = flags(log, {p})
    assert flag.event_ids == (p, *lates, note)


# The seed --------------------------------------------------------------------------

SEED_PARTIES = [{"id": "dana", "kind": "owner", "name": "Dana (owner)"},
                {"id": "sam", "kind": "staff", "name": "Sam (barista)"},
                {"id": "lee", "kind": "customer", "name": "Lee"},
                {"id": "northside", "kind": "supplier", "name": "Northside Roasters"},
                {"id": "bank", "kind": "service", "name": "Bank"}]


def e(n):
    return f"00000000-0000-4000-8000-{n:012d}"


def seed_rows():
    rows = json.loads(FIXTURE.read_text())
    return [{**r, "payload": json.loads(r.pop("payload_text"))} for r in rows]


def test_the_seed_gives_exactly_the_seeds_flag_once_the_grace_period_is_over():
    now = datetime(2026, 12, 5, tzinfo=timezone.utc)
    (flag,) = find(seed_rows(), {e(4)}, SEED_PARTIES, as_of=now)
    assert flag.event_ids == (e(4), e(9), e(12), e(16))
    assert flag.summary == ("Wren's late-arrival policy was met (Sam late 3 times in 30 days) "
                            "with no written warning after.")


def test_the_seed_is_not_yet_due_at_the_end_of_its_own_log():
    # The third late arrival is 9 Nov 07:40 and the log ends 10 Nov 17:00.
    assert find(seed_rows(), {e(4)}, SEED_PARTIES) == []


# run() -----------------------------------------------------------------------------

def test_run_loads_finds_and_replaces_the_rules_flags(monkeypatch):
    from canopy.flags import store

    log = Log()
    p = log.policy()
    lates = [log.late(1), log.late(3), log.late(5)]
    log.tick(9)
    calls = {}
    monkeypatch.setattr(store, "load_events", lambda c, b: log.rows)
    monkeypatch.setattr(store, "load_commitments", lambda c, b: {p})
    monkeypatch.setattr(store, "load_parties", lambda c, b: PARTIES)

    def replace(business_id, rule, desired, *, client=None, dry_run=False):
        calls.update(business_id=business_id, rule=rule, desired=desired, dry_run=dry_run)
        return store.FlagResult(rule, len(desired), 0, 0, 0, 0)

    monkeypatch.setattr(store, "replace_flags", replace)
    client = object()
    result = U.run("cafe", client=client, dry_run=True)
    assert calls["rule"] == "unfollowed_commitment" and calls["business_id"] == "cafe"
    assert calls["dry_run"] is True
    assert [f.event_ids for f in calls["desired"]] == [(p, *lates)]
    assert result.found == 1
