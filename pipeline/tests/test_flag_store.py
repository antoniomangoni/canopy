"""The flag store shared by every flag rule (docs/specs/B8-flags.md).

plan_flags() is pure; replace_flags() runs against a fake client.
"""

import pytest

from canopy.flags.store import FlagResult, FlagSpec, plan_flags, replace_flags

A = FlagSpec(("e1", "e2"), "Sam's rate (165) from payroll.csv was sent to #staff.")
B = FlagSpec(("e3",), "Another flag.")


def row(id, spec, created="2026-11-02T10:00:00+00:00"):
    return {"id": id, "event_ids": list(spec.event_ids), "summary": spec.summary,
            "created_at": created}


# plan_flags ---------------------------------------------------------------------------

def test_first_run_inserts_every_flag():
    assert plan_flags([A, B], []) == ([A, B], [], [], [])


def test_unchanged_flags_are_kept_by_id():
    assert plan_flags([A, B], [row("1", A), row("2", B)]) == ([], [], ["1", "2"], [])


def test_a_flag_no_longer_wanted_is_deleted():
    assert plan_flags([A], [row("1", A), row("2", B)]) == ([], [], ["1"], ["2"])


def test_a_changed_summary_is_updated_in_place():
    reworded = FlagSpec(A.event_ids, "Reworded.")
    assert plan_flags([reworded], [row("1", A)]) == ([], [("1", reworded)], [], [])


def test_changed_events_replace_the_flag():
    moved = FlagSpec(("e1", "e9"), A.summary)
    assert plan_flags([moved], [row("1", A)]) == ([moved], [], [], ["1"])


def test_event_order_is_part_of_the_key():
    swapped = FlagSpec(("e2", "e1"), A.summary)
    assert plan_flags([swapped], [row("1", A)]) == ([swapped], [], [], ["1"])


def test_duplicates_of_a_kept_flag_are_deleted_keeping_the_oldest():
    rows = [row("b", A, "2026-11-02T10:00:00+00:00"), row("a", A, "2026-11-02T12:00:00+02:00"),
            row("c", A, "2026-11-02T11:00:00+00:00")]
    # 12:00+02:00 is 10:00 UTC, tied with "b"; the id breaks the tie.
    assert plan_flags([A], rows) == ([], [], ["a"], ["b", "c"])


def test_a_reviewed_duplicate_is_kept_over_an_older_one():
    rows = [row("old", A, "2026-11-01T10:00:00+00:00"), row("rev", A)]
    assert plan_flags([A], rows, reviewed={"rev"}) == ([], [], ["rev"], ["old"])


def test_duplicates_with_differing_summaries_keep_one_and_update_it():
    rows = [row("a", FlagSpec(A.event_ids, "Old wording.")), row("b", A)]
    assert plan_flags([A], rows, reviewed={"a"}) == ([], [("a", A)], [], ["b"])


def test_repeated_desired_flags_count_once():
    assert plan_flags([A, A], []) == ([A], [], [], [])


def test_two_desired_flags_on_the_same_events_keep_the_first():
    assert plan_flags([A, FlagSpec(A.event_ids, "Second.")], []) == ([A], [], [], [])


def test_uuid_like_ids_compare_as_strings():
    rows = [{"id": 7, "event_ids": ["e1", "e2"], "summary": A.summary}]
    assert plan_flags([A], rows) == ([], [], ["7"], [])


# replace_flags against a fake client ----------------------------------------------------

class Query:
    def __init__(self, client, table):
        self.client, self.table, self.ops = client, table, []

    def __getattr__(self, name):
        def op(*args, **kwargs):
            self.ops.append((name, args))
            return self
        return op

    def execute(self):
        self.client.calls.append((self.table, self.ops))
        verbs = {name for name, _ in self.ops}
        data = []
        if "select" in verbs:
            if self.table == "businesses":
                data = [{"id": "cafe"}] if self.client.business_exists else []
            elif self.table == "flags":
                data = self._page(self.client.flags)
            elif self.table == "reviews":
                (ids,) = [a[1] for n, a in self.ops if n == "in_"]
                data = self._page([{"target_id": i} for i in ids if i in self.client.reviewed])
        return type("R", (), {"data": data})()

    def _page(self, rows):
        (rng,) = [a for n, a in self.ops if n == "range"]
        return rows[rng[0]:rng[1] + 1]


class FakeClient:
    def __init__(self, flags=(), reviewed=(), business_exists=True):
        self.flags, self.reviewed = list(flags), set(reviewed)
        self.business_exists = business_exists
        self.calls = []

    def table(self, name):
        return Query(self, name)

    def writes(self):
        return [(t, ops) for t, ops in self.calls
                if {n for n, _ in ops} & {"insert", "update", "delete"}]


def test_insert_comes_before_delete_and_both_are_scoped_to_the_rule():
    client = FakeClient([row("1", A), row("2", B)])
    new = FlagSpec(("e5",), "New.")
    result = replace_flags("cafe", "disclosure", [A, new], client=client)
    assert result == FlagResult(rule="disclosure", found=2, inserted=1, updated=0, kept=1,
                                removed=1)

    (select,) = [ops for t, ops in client.calls if t == "flags" and ops[0][0] == "select"]
    assert ("eq", ("rule", "disclosure")) in select and ("eq", ("business_id", "cafe")) in select

    (ins_table, ins_ops), (del_table, del_ops) = client.writes()
    assert ins_table == del_table == "flags"
    (inserted,) = [a[0] for n, a in ins_ops if n == "insert"]
    assert inserted == [{"business_id": "cafe", "rule": "disclosure",
                         "event_ids": ["e5"], "summary": "New."}]
    assert ("in_", ("id", ["2"])) in del_ops
    assert ("eq", ("rule", "disclosure")) in del_ops and ("eq", ("business_id", "cafe")) in del_ops


def test_rerun_writes_nothing():
    client = FakeClient([row("1", A)])
    assert replace_flags("cafe", "disclosure", [A], client=client) == \
        FlagResult("disclosure", 1, 0, 0, 1, 0)
    assert client.writes() == []


def test_duplicates_keep_the_reviewed_flag():
    client = FakeClient([row("old", A, "2026-11-01T10:00:00+00:00"), row("rev", A)],
                        reviewed={"rev"})
    assert replace_flags("cafe", "disclosure", [A], client=client) == \
        FlagResult("disclosure", 1, 0, 0, 1, 1)
    ((_, ops),) = client.writes()
    assert ("in_", ("id", ["old"])) in ops


def test_a_reworded_flag_is_updated_in_place_scoped_to_the_rule():
    reworded = FlagSpec(A.event_ids, "Reworded.")
    client = FakeClient([row("1", A)])
    assert replace_flags("cafe", "disclosure", [reworded], client=client) == \
        FlagResult("disclosure", 1, 0, 1, 0, 0)
    ((table, ops),) = client.writes()
    assert table == "flags"
    assert ("update", ({"summary": "Reworded."},)) in ops
    assert ("eq", ("id", "1")) in ops and ("eq", ("rule", "disclosure")) in ops
    assert ("eq", ("business_id", "cafe")) in ops


def test_dry_run_writes_nothing_but_reports_the_plan():
    client = FakeClient([row("2", B)])
    assert replace_flags("cafe", "disclosure", [A], client=client, dry_run=True) == \
        FlagResult("disclosure", 1, 1, 0, 0, 1)
    assert client.writes() == []


def test_unknown_business_raises_lookup_error():
    with pytest.raises(LookupError):
        replace_flags("cafe", "disclosure", [], client=FakeClient(business_exists=False))


@pytest.mark.parametrize("business, rule", [("", "disclosure"), ("cafe", " ")])
def test_blank_business_or_rule_raises_value_error(business, rule):
    with pytest.raises(ValueError):
        replace_flags(business, rule, [], client=FakeClient())


def test_client_from_env_needs_the_service_key_only_for_writes(monkeypatch):
    asked: list[bool] = []

    def fake_client_from_env(require_service_key=False):
        asked.append(require_service_key)
        return FakeClient()

    monkeypatch.setattr("canopy.verify.client_from_env", fake_client_from_env)
    replace_flags("cafe", "disclosure", [])
    replace_flags("cafe", "disclosure", [], dry_run=True)
    assert asked == [True, False]
