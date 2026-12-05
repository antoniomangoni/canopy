"""canopy tamper, without a database (docs/specs/B11-tamper.md)."""

import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

import pytest

from canopy import tamper as T
from canopy.verify import check_chain, event_hash


# is_local ---------------------------------------------------------------------

@pytest.mark.parametrize("url", [
    "postgresql://postgres:postgres@localhost:54322/postgres",
    "postgresql://postgres:postgres@127.0.0.1:54322/postgres",
    "postgres://postgres:postgres@[::1]:54322/postgres",
    "postgresql://LOCALHOST/postgres",
    T.LOCAL_DB_URL,
])
def test_is_local_accepts_the_local_stack(url):
    assert T.is_local(url)


@pytest.mark.parametrize("url", [
    "postgresql://postgres:secret@db.abcdefghijkl.supabase.co:5432/postgres",
    "postgresql://postgres.abc:secret@aws-0-eu-north-1.pooler.supabase.com:6543/postgres",
    "postgresql:///postgres",                                  # no host: libpq would pick one
    "postgresql://localhost/postgres?host=db.example.com",     # host overridden in the query
    "postgresql://localhost,db.example.com/postgres",          # several hosts
    "http://localhost:54322/postgres",                         # not a Postgres URL
    "host=localhost dbname=postgres",                          # not a URL at all
    "",
])
def test_is_local_refuses_anything_else(url):
    assert not T.is_local(url)


# plan_edit --------------------------------------------------------------------

def test_plan_edit_divides_a_payment_by_ten_and_rewrites_the_summary():
    before = {"summary": "Pays Northside €310 for 10 kg, for the catering order.",
              "tool": "bank.transfer", "amount_eur": 310}
    after = T.plan_edit(before)
    assert after == {"summary": "Pays Northside €31 for 10 kg, for the catering order.",
                     "tool": "bank.transfer", "amount_eur": 31}
    assert before["amount_eur"] == 310  # the input is not changed


def test_plan_edit_rounds_to_cents_and_uses_amount():
    after = T.plan_edit({"summary": "Refund of 12.35 to Lee.", "amount": 12.35})
    assert after == {"summary": "Refund of 1.24 to Lee.", "amount": 1.24}


def test_plan_edit_changes_only_whole_numbers_in_the_summary():
    after = T.plan_edit({"summary": "Pays €38 for 1 kg, ref #1038.", "amount_eur": 38})
    assert after["summary"] == "Pays €3.80 for 1 kg, ref #1038."
    assert after["amount_eur"] == 3.8


def test_plan_edit_without_an_amount_marks_the_summary():
    assert T.plan_edit({"summary": "Tells Sam the shift moved.", "amount_eur": "n/a"}) == \
        {"summary": "Tells Sam the shift moved. (edited)", "amount_eur": "n/a"}
    assert T.plan_edit({"summary": "Done.", "amount": True}) == \
        {"summary": "Done. (edited)", "amount": True}


# expectations -----------------------------------------------------------------

CITED = "c" * 64


def _check(step, *, chain_ok=True, first_bad_seq=None, heads_ok=True, missing=None, problems=()):
    return T.ChainCheck(step=step, head="h" * 64, chain_ok=chain_ok, first_bad_seq=first_bad_seq,
                        heads_ok=heads_ok,
                        missing_heads=missing or {"flags": 0, "links": 0, "reviews": 0},
                        python_problems=list(problems))


def _p(rule, seq=None):
    return {"business_id": "harbour", "seq": seq, "rule": rule, "detail": "..."}


def _as_expected(seq=14):
    return [
        _check("before"),
        _check("edited", chain_ok=False, first_bad_seq=seq, problems=[_p("hash", seq)]),
        _check("re-chained", heads_ok=False, missing={"flags": 2, "links": 0, "reviews": 0},
               problems=[_p("pinned_head"), _p("pinned_head"), _p("cited_head")]),
    ]


def test_expectations_are_met_by_the_expected_three_checks():
    assert T.expectations(_as_expected(), 14) == []


def test_expectations_are_met_when_only_the_cited_head_catches_the_rewrite():
    checks = _as_expected()
    checks[2] = _check("re-chained", problems=[_p("cited_head")])
    assert T.expectations(checks, 14) == []


def test_expectations_name_a_log_that_was_not_clean_before():
    failures = T.expectations([_check("before", chain_ok=False, first_bad_seq=3,
                                      problems=[_p("hash", 3)])], 14)
    assert failures and all("before" in f for f in failures)


def test_expectations_name_an_edit_that_was_not_caught():
    checks = _as_expected()
    checks[1] = _check("edited")
    failures = T.expectations(checks, 14)
    assert any("verify_chain" in f and "edit" in f for f in failures)
    assert any("Python" in f for f in failures)


def test_expectations_name_the_wrong_first_bad_seq():
    checks = _as_expected()
    checks[1] = _check("edited", chain_ok=False, first_bad_seq=15, problems=[_p("hash", 14)])
    assert any("15" in f and "14" in f for f in T.expectations(checks, 14))


def test_expectations_name_a_rechained_log_that_still_fails_verify_chain():
    checks = _as_expected()
    checks[2] = _check("re-chained", chain_ok=False, first_bad_seq=16,
                       problems=[_p("cited_head"), _p("prev_hash", 16)])
    failures = T.expectations(checks, 14)
    assert any("re-chained" in f and "verify_chain" in f for f in failures)
    assert any("re-chained" in f and "Python" in f for f in failures)


def test_expectations_name_a_cited_head_not_reported_missing():
    checks = _as_expected()
    checks[2] = _check("re-chained", heads_ok=False, missing={"flags": 2, "links": 0, "reviews": 0},
                       problems=[_p("pinned_head"), _p("pinned_head")])
    assert any("cited head" in f for f in T.expectations(checks, 14))


def test_expectations_name_missing_steps():
    assert any("edited" in f for f in T.expectations(_as_expected()[:1], 14))


# A fake psycopg connection ------------------------------------------------------

class FakeConn:
    """Records every statement and answers reads from `answer(sql, params)`."""

    def __init__(self, answer):
        self.answer = answer
        self.log: list[tuple[str, tuple]] = []

    def cursor(self, row_factory=None):
        return _FakeCursor(self)

    @contextmanager
    def transaction(self):
        self.log.append(("BEGIN", ()))
        try:
            yield
        except BaseException:
            self.log.append(("ROLLBACK", ()))
            raise
        self.log.append(("COMMIT", ()))

    def statements(self):
        return [sql for sql, _ in self.log]


class _FakeCursor:
    def __init__(self, conn):
        self.conn, self.rows = conn, []

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def execute(self, sql, params=()):
        sql = " ".join(sql.split())
        self.conn.log.append((sql, tuple(params or ())))
        self.rows = list(self.conn.answer(sql, tuple(params or ())) or [])

    def fetchall(self):
        return self.rows

    def fetchone(self):
        return self.rows[0] if self.rows else None


def _psycopg_row(seq, prev_hash, payload):
    """An events row as psycopg gives it: UUID id, aware datetimes, payload as text."""
    row = {
        "id": uuid.UUID(f"00000000-0000-4000-8000-{seq:012d}"), "business_id": "harbour",
        "seq": seq, "agent_id": "pip",
        "ts": datetime(2026, 11, 6, 11, seq, tzinfo=timezone.utc),
        "recorded_at": datetime(2026, 12, 5, 9, 0, 0, 123456, tzinfo=timezone.utc),
        "kind": "money", "model": "model-a-2026-10", "to_agent_id": None,
        "to_party_id": "northside", "entry_point": None, "origin_party_id": None,
        "otel_trace_id": None, "otel_span_id": None, "prev_hash": prev_hash,
        "payload_text": payload,
    }
    rest = dict(row, id=str(row["id"]), ts=row["ts"].isoformat(),
                recorded_at=row["recorded_at"].isoformat())
    row["hash"] = rest["hash"] = event_hash(rest)
    return row, rest


def _chain(n=3):
    """n chained events, psycopg-shaped, with the REST shape of each."""
    rows, rests, prev = [], [], None
    for seq in range(1, n + 1):
        # jsonb text keeps a number's written scale (1.50), which the hash depends on
        payload = f'{{"summary": "Pays €{seq}.50.", "amount_eur": {seq}.50}}'
        row, rest = _psycopg_row(seq, prev, payload)
        rows.append(row)
        rests.append(rest)
        prev = row["hash"]
    return rows, rests


def test_fetch_events_gives_rows_that_hash_like_the_rest_api_rows():
    rows, rests = _chain()
    conn = FakeConn(lambda sql, params: rows if "from events" in sql else [])
    fetched = T.fetch_events(conn, "harbour")
    assert [event_hash(r) for r in fetched] == [event_hash(r) for r in rests]
    assert all(isinstance(r["id"], str) for r in fetched)
    problems, hashes = check_chain("harbour", fetched)
    assert problems == []
    assert hashes == [r["hash"] for r in rows]


def test_a_uuid_id_is_not_hashable_as_is():
    rows, _ = _chain(1)
    with pytest.raises(TypeError):
        event_hash(rows[0])  # why fetch_events converts it


# run_demo against a fake connection ----------------------------------------------

DISABLE = "alter table events disable trigger events_no_update_delete"
ENABLE = "alter table events enable trigger events_no_update_delete"


def _harbour(rows, *, chain_ok=True, fail_on=None, events=True):
    """Answers for a business 'harbour' whose events are `rows` (all clean)."""
    by_seq = {r["seq"]: r for r in rows} if events else {}

    def answer(sql, params):
        if fail_on and sql.startswith(fail_on):
            raise RuntimeError("boom")
        if sql.startswith("select id from businesses"):
            return [{"id": "harbour"}] if params == ("harbour",) else []
        if "max(seq)" in sql:
            return [{"seq": max(by_seq) if by_seq else None}]
        if sql.startswith("select id, payload::text"):
            r = by_seq.get(params[1])
            return [{"id": r["id"], "payload_text": r["payload_text"]}] if r else []
        if "canopy_head" in sql:
            return [{"head": rows[-1]["hash"] if by_seq else None}]
        if "verify_chain" in sql:
            return [{"ok": chain_ok, "first_bad_seq": None if chain_ok else 1}]
        if "v_chain_status" in sql:
            return [{"heads_ok": True}]
        if sql.startswith(f"select {T.EVENT_SELECT}"):
            return list(by_seq.values())
        if sql.startswith("select seq from events"):
            return [{"seq": s} for s in sorted(by_seq) if s >= params[1]]
        return []

    return answer


def _writes(conn):
    return [s for s in conn.statements() if not s.startswith("select")]


def test_run_demo_edits_then_rechains_in_two_transactions():
    rows, _ = _chain(3)
    conn = FakeConn(_harbour(rows))
    report = T.run_demo("harbour", conn=conn)

    assert (report.business_id, report.seq, report.event_id) == \
        ("harbour", 3, "00000000-0000-4000-8000-000000000003")
    assert report.cited_head == rows[-1]["hash"]
    assert report.before_payload == {"summary": "Pays €3.50.", "amount_eur": 3.5}
    assert report.after_payload == T.plan_edit(report.before_payload)
    assert [c.step for c in report.checks] == ["before", "edited", "re-chained"]

    assert _writes(conn) == [
        "BEGIN", DISABLE, "update events set payload = %s where business_id = %s and seq = %s",
        ENABLE, "COMMIT",
        "BEGIN", DISABLE,
        "update events set prev_hash = (select p.hash from events p where p.business_id = %s "
        "and p.seq = %s) where business_id = %s and seq = %s",
        "update events e set hash = canopy_event_hash(e) where e.business_id = %s and e.seq = %s",
        ENABLE, "COMMIT",
    ]
    update = next(p for s, p in conn.log if s.startswith("update events set payload"))
    assert update[0].obj == report.after_payload and update[1:] == ("harbour", 3)
    # the head is cited before anything is written
    assert conn.statements().index("select canopy_head(%s) as head") < \
        conn.statements().index("BEGIN")


def test_run_demo_rechains_every_event_from_the_edited_seq_in_order():
    rows, _ = _chain(3)
    conn = FakeConn(_harbour(rows))
    T.run_demo("harbour", seq=2, conn=conn)
    rechain = [(s.split(" set ")[1].split()[0], p) for s, p in conn.log
               if s.startswith("update events") and "payload" not in s]
    assert rechain == [("prev_hash", ("harbour", 1, "harbour", 2)), ("hash", ("harbour", 2)),
                       ("prev_hash", ("harbour", 2, "harbour", 3)), ("hash", ("harbour", 3))]


def test_run_demo_rolls_back_when_the_update_fails_so_the_guard_is_not_left_off():
    rows, _ = _chain(3)
    conn = FakeConn(_harbour(rows, fail_on="update events set payload"))
    with pytest.raises(RuntimeError):
        T.run_demo("harbour", conn=conn)
    assert _writes(conn) == ["BEGIN", DISABLE,
                             "update events set payload = %s where business_id = %s and seq = %s",
                             "ROLLBACK"]


def test_run_demo_stops_after_before_on_a_log_that_is_not_clean():
    rows, _ = _chain(3)
    conn = FakeConn(_harbour(rows, chain_ok=False))
    report = T.run_demo("harbour", conn=conn)
    assert [c.step for c in report.checks] == ["before"]
    assert report.failures and _writes(conn) == []


def test_plan_demo_reads_only():
    rows, _ = _chain(3)
    conn = FakeConn(_harbour(rows))
    plan = T.plan_demo("harbour", seq=1, conn=conn)
    assert plan == T.TamperPlan(business_id="harbour", seq=1,
                                event_id="00000000-0000-4000-8000-000000000001",
                                before_payload={"summary": "Pays €1.50.", "amount_eur": 1.5},
                                after_payload={"summary": "Pays €0.15.", "amount_eur": 0.15},
                                cited_head=rows[-1]["hash"])
    assert _writes(conn) == []


@pytest.mark.parametrize("business, seq, events, message", [
    ("nowhere", None, True, "unknown business"),
    ("harbour", 9, True, "no event 9"),
    ("harbour", None, False, "nothing to tamper with"),
])
def test_unknown_business_seq_or_empty_log_is_a_lookup_error(business, seq, events, message):
    rows, _ = _chain(3)
    conn = FakeConn(_harbour(rows, events=events))
    with pytest.raises(LookupError, match=message):
        T.run_demo(business, seq=seq, conn=conn)
    with pytest.raises(LookupError, match=message):
        T.plan_demo(business, seq=seq, conn=conn)
    assert _writes(conn) == []


def test_check_reports_missing_heads_by_source_and_the_cited_head():
    rows, _ = _chain(2)
    pinned = {"flags": [{"row_id": "1", "head_hash": "f" * 64}], "links": [], "reviews": []}

    def answer(sql, params):
        if "missing_heads" in sql:
            return [{"source": "flags", "n": 1}]
        if "head_hash from" in sql:
            return pinned[sql.split(" from ")[1].split()[0]]
        return _harbour(rows)(sql, params)

    check = T.check(FakeConn(answer), "harbour", "c" * 64, "re-chained")
    assert check.step == "re-chained" and check.head == rows[-1]["hash"]
    assert check.missing_heads == {"flags": 1, "links": 0, "reviews": 0}
    assert sorted(p["rule"] for p in check.python_problems) == ["cited_head", "pinned_head"]


@pytest.mark.parametrize("call", [T.run_demo, T.plan_demo])
def test_a_non_local_url_is_refused_before_connecting(call, monkeypatch):
    import psycopg

    def connect(*a, **k):
        raise AssertionError("connected")

    monkeypatch.setattr(psycopg, "connect", connect)
    cloud = "postgresql://postgres:secret@db.abcdefghijkl.supabase.co:5432/postgres"
    with pytest.raises(ValueError, match="local stack"):
        call("harbour", db_url=cloud)
    monkeypatch.setenv("SUPABASE_DB_URL", cloud)
    with pytest.raises(ValueError, match="local stack"):
        call("harbour")
