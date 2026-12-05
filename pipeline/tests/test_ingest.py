"""event_rows() and ingest()'s checks, without a database (docs/specs/B3-ingest.md)."""

import copy
import random
from datetime import datetime, timedelta, timezone

import pytest

from canopy import spans as S
from canopy.ingest import IngestError, IngestResult, event_rows, ingest
from canopy.spans import Agent, Business, Party, Span

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)

BUSINESS = Business(
    id="cafe", name="Café",
    agents=[Agent(id="pip", name="Pip", role="manager", model="m-1"),
            Agent(id="juno", name="Juno", role="barista")],
    parties=[Party(id="dana", name="Dana", kind="owner"),
             Party(id="lee", name="Lee", kind="customer"),
             Party(id="beans", name="Beans Ltd", kind="supplier")],
)


def span(n: int, **attrs) -> Span:
    """A valid reasoning span by pip at T0 + n minutes; attrs override, and ... removes one."""
    a = {S.AGENT_ID: "pip", S.KIND: "reasoning", S.SUMMARY: f"step {n}"}
    a.update(attrs)
    a = {k: v for k, v in a.items() if v is not ...}
    fields = {k: a.pop(k) for k in ("trace_id", "span_id", "parent_span_id", "start_time") if k in a}
    return Span(trace_id=fields.get("trace_id", "t1"), span_id=fields.get("span_id", f"s{n}"),
                parent_span_id=fields.get("parent_span_id"), name=f"op {n}",
                start_time=fields.get("start_time", T0 + timedelta(minutes=n)), attributes=a)


def input_span(n: int, **attrs) -> Span:
    return span(n, **{S.KIND: "input", S.ENTRY_POINT: "inbox", S.ORIGIN: "lee", **attrs})


def problems(*spans, business=BUSINESS) -> list[str]:
    with pytest.raises(IngestError) as e:
        event_rows(business, spans)
    return e.value.problems


def one_problem(*spans, business=BUSINESS) -> str:
    found = problems(*spans, business=business)
    assert len(found) == 1, found
    return found[0]


# Mapping

def test_every_column_is_mapped():
    [row] = event_rows(BUSINESS, [span(
        1, **{S.KIND: "message", S.REQUEST_MODEL: "m-1", S.TO_PARTY: "lee",
              S.PAYLOAD: {"text": "Your order is ready", "ref": "o-1"}})])
    assert row == {
        "business_id": "cafe", "agent_id": "pip", "ts": "2026-11-02T09:01:00+00:00",
        "kind": "message", "model": "m-1", "to_agent_id": None, "to_party_id": "lee",
        "entry_point": None, "origin_party_id": None, "otel_trace_id": "t1", "otel_span_id": "s1",
        "payload": {"text": "Your order is ready", "ref": "o-1", "summary": "step 1"},
    }


def test_an_input_maps_its_entry_point_and_origin():
    [row] = event_rows(BUSINESS, [input_span(1)])
    assert (row["kind"], row["entry_point"], row["origin_party_id"], row["model"]) == \
        ("input", "inbox", "lee", None)


def test_to_agent_is_mapped():
    [row] = event_rows(BUSINESS, [span(1, **{S.KIND: "message", S.TO_AGENT: "juno"})])
    assert (row["to_agent_id"], row["to_party_id"]) == ("juno", None)


def test_ts_is_utc_iso():
    plus_one = timezone(timedelta(hours=1))
    [row] = event_rows(BUSINESS, [span(1, start_time=datetime(2026, 11, 2, 10, 0, tzinfo=plus_one))])
    assert row["ts"] == "2026-11-02T09:00:00+00:00"


def test_model_prefers_the_response_model_and_does_not_copy_the_request_model():
    [row] = event_rows(BUSINESS, [span(1, **{S.REQUEST_MODEL: "asked", S.RESPONSE_MODEL: "got"})])
    assert row["model"] == "got"
    assert "attributes" not in row["payload"]


def test_tool_call_id_parent_and_unmapped_attributes_land_in_the_payload():
    [row] = event_rows(BUSINESS, [span(
        1, parent_span_id="s0",
        **{S.KIND: "tool_call", S.TOOL_NAME: "read_file", S.TOOL_CALL_ID: "c1",
           S.OPERATION: "execute_tool", S.IS_COMMITMENT: True})])
    assert row["payload"] == {
        "summary": "step 1", "tool": "read_file", "tool_call_id": "c1", "parent_span_id": "s0",
        "attributes": {S.OPERATION: "execute_tool", S.IS_COMMITMENT: True},
    }


def test_explicit_none_attributes_are_unset():
    [row] = event_rows(BUSINESS, [span(
        1, **{S.TOOL_NAME: None, S.TO_AGENT: None, S.ENTRY_POINT: None, S.PAYLOAD: None,
              S.REQUEST_MODEL: None})])
    assert row["payload"] == {"summary": "step 1"}
    assert row["to_agent_id"] is None and row["model"] is None


def test_business_keeps_extra_fields():
    b = Business(id="x", name="X", agents=[], parties=[], channels=["#floor"])
    assert b.channels == ["#floor"]

    class SimBusiness(Business):
        confidential_files: list[str] = []

    assert SimBusiness(id="x", name="X", agents=[], parties=[],
                       confidential_files=["pay.csv"]).confidential_files == ["pay.csv"]


def test_the_source_payload_is_not_mutated():
    source = {"text": "hi", "nested": {"a": 1}}
    s = span(1, **{S.PAYLOAD: source, S.TOOL_NAME: "x"})
    before = copy.deepcopy(s.attributes)
    event_rows(BUSINESS, [s])
    assert s.attributes == before and source == {"text": "hi", "nested": {"a": 1}}


def test_no_row_carries_database_set_columns():
    rows = event_rows(BUSINESS, [span(1), input_span(2)])
    for row in rows:
        assert not {"seq", "recorded_at", "prev_hash", "hash", "id"} & row.keys()


# Validation

@pytest.mark.parametrize("make, rule", [
    (lambda: span(1, **{S.AGENT_ID: "ghost"}), "agent"),
    (lambda: span(1, **{S.AGENT_ID: ...}), "agent"),
    (lambda: span(1, **{S.TO_AGENT: "ghost"}), "to_agent"),
    (lambda: span(1, **{S.TO_PARTY: "ghost"}), "to_party"),
    (lambda: span(1, **{S.TO_AGENT: "juno", S.TO_PARTY: "lee"}), "recipient"),
    (lambda: input_span(1, **{S.ORIGIN: "ghost"}), "origin"),
    (lambda: span(1, **{S.SUMMARY: ...}), "summary"),
    (lambda: span(1, **{S.SUMMARY: ""}), "summary"),
    (lambda: span(1, **{S.SUMMARY: "  "}), "summary"),
    (lambda: span(1, **{S.SUMMARY: 3}), "summary"),
    (lambda: input_span(1, **{S.ENTRY_POINT: ...}), "entry_point"),
    (lambda: input_span(1, **{S.ORIGIN: ...}), "origin"),
    (lambda: span(1, **{S.ENTRY_POINT: "inbox"}), "entry_point"),
    (lambda: span(1, **{S.ORIGIN: "lee"}), "origin"),
    (lambda: input_span(1, **{S.REQUEST_MODEL: "m-1"}), "model"),
    (lambda: span(1, **{S.KIND: "gossip"}), "kind"),
    (lambda: span(1, start_time=datetime(2026, 11, 2, 9)), "ts"),
    (lambda: span(1, trace_id=""), "trace_id"),
    (lambda: span(1, trace_id="  "), "trace_id"),
    (lambda: span(1, span_id=""), "span_id"),
    (lambda: span(1, **{S.PAYLOAD: ["not", "a", "dict"]}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"summary": "mine"}}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"attributes": {}}}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"amount": float("nan")}}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"amount": float("inf")}}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"when": T0}}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"text": "a\x00b"}}), "payload"),
    (lambda: span(1, **{S.SUMMARY: "a\x00b"}), "payload"),
    (lambda: span(1, **{S.PAYLOAD: {"m": {1: "x"}}}), "payload"),
    (lambda: span(1, **{S.TOOL_NAME: ""}), "tool"),
    (lambda: span(1, parent_span_id=""), "parent_span_id"),
])
def test_one_problem_each(make, rule):
    found = one_problem(make())
    assert f": {rule}: " in found, found


def test_the_same_trace_and_span_id_twice_is_refused():
    found = one_problem(span(1), span(2, span_id="s1"))
    assert ": duplicate: " in found


@pytest.mark.parametrize("business, rule", [
    (Business(id="cafe", name="Café", agents=[Agent(id="pip", name="P"), Agent(id="pip", name="Q")],
              parties=[]), "agent id"),
    (Business(id="cafe", name="Café", agents=[Agent(id="pip", name="P")],
              parties=[Party(id="d", name="D", kind="owner"), Party(id="d", name="E", kind="staff")]),
     "party id"),
    (Business(id=" ", name="Café", agents=[Agent(id="pip", name="P")], parties=[]), "id"),
    (Business(id="cafe", name="", agents=[Agent(id="pip", name="P")], parties=[]), "name"),
    (Business(id="cafe", name="Café", agents=[Agent(id="pip", name="")], parties=[]), "agent 'pip' name"),
    (Business(id="cafe", name="Café", agents=[Agent(id="", name="X"), Agent(id="pip", name="P")],
              parties=[]), "agent id"),
    (Business(id="cafe", name="Café", agents=[Agent(id="pip", name="P")],
              parties=[Party(id="d", name=" ", kind="owner")]), "party 'd' name"),
    (Business(id="cafe", name="Ca\x00fé", agents=[Agent(id="pip", name="P")], parties=[]), "NUL"),
])
def test_business_problems(business, rule):
    found = problems(business=business)
    assert len(found) == 1 and f": {rule}" in found[0], found


def test_every_problem_is_reported_at_once():
    found = problems(span(1, **{S.AGENT_ID: "ghost"}), span(2, **{S.KIND: "gossip"}),
                     span(3, **{S.SUMMARY: ""}))
    assert len(found) == 3
    with pytest.raises(IngestError) as e:
        event_rows(BUSINESS, [span(1, **{S.AGENT_ID: "ghost"}), span(2, **{S.KIND: "gossip"}),
                              span(3, **{S.SUMMARY: ""})])
    assert all(p in str(e.value) for p in found)
    assert isinstance(e.value, ValueError)


@pytest.mark.parametrize("size", [0, -1])
def test_batch_size_below_one_is_refused_before_any_write(size):
    class Exploding:
        def __getattr__(self, name):
            raise AssertionError("wrote to the database")

    with pytest.raises(ValueError, match="batch_size"):
        ingest(BUSINESS, [span(1)], client=Exploding(), batch_size=size)


def test_a_validation_failure_writes_nothing():
    class Exploding:
        def __getattr__(self, name):
            raise AssertionError("wrote to the database")

    with pytest.raises(IngestError):
        ingest(BUSINESS, [span(1, **{S.KIND: "gossip"})], client=Exploding())


# Order

def test_rows_are_sorted_by_ts():
    given = [span(n) for n in range(12)]
    random.Random(7).shuffle(given)
    assert [r["otel_span_id"] for r in event_rows(BUSINESS, given)] == [f"s{n}" for n in range(12)]


def test_mixed_offsets_sort_by_instant_not_text():
    plus_two = timezone(timedelta(hours=2))
    # 10:30+02:00 is 08:30Z, earlier than 09:00Z, though "10:30" sorts after "09:00" as text.
    early = span(1, start_time=datetime(2026, 11, 2, 10, 30, tzinfo=plus_two))
    late = span(2, start_time=T0)
    assert [r["otel_span_id"] for r in event_rows(BUSINESS, [late, early])] == ["s1", "s2"]


def test_equal_times_keep_their_given_order():
    given = [span(n, start_time=T0) for n in (3, 1, 2)]
    assert [r["otel_span_id"] for r in event_rows(BUSINESS, given)] == ["s3", "s1", "s2"]


def test_a_generator_is_read_once():
    assert len(event_rows(BUSINESS, (span(n) for n in range(3)))) == 3


def test_no_spans_gives_no_rows():
    assert event_rows(BUSINESS, []) == []


def test_the_same_input_gives_the_same_rows():
    given = [span(1), input_span(2), span(3, **{S.TOOL_NAME: "x", "custom": [1, 2]})]
    assert event_rows(BUSINESS, given) == event_rows(BUSINESS, given)


# ingest() against a fake client

class FakeClient:
    """Records calls; ingest_events reports every row as inserted."""

    def __init__(self):
        self.calls: list[tuple] = []

    def table(self, name):
        return _Call(self, ("table", name))

    def rpc(self, name, params):
        self.calls.append(("rpc", name, params))
        return _Result([{"inserted": len(params["p_events"]), "late": 0}])


class _Call:
    def __init__(self, client, head):
        self.client, self.head = client, head

    def upsert(self, rows, on_conflict):
        self.client.calls.append((*self.head, "upsert", rows, on_conflict))
        return _Result([])


class _Result:
    def __init__(self, data):
        self.data = data

    def execute(self):
        return self


def test_ingest_upserts_the_cast_then_sends_batches_in_order():
    fake = FakeClient()
    given = [span(n) for n in range(7)]
    random.Random(1).shuffle(given)
    result = ingest(BUSINESS, given, client=fake, batch_size=3)
    assert result == IngestResult(sent=7, inserted=7, skipped=0, late=0)
    assert [c[1] for c in fake.calls[:3]] == ["businesses", "agents", "parties"]
    assert fake.calls[0][3:] == ({"id": "cafe", "name": "Café"}, "id")
    assert fake.calls[1][4] == "business_id,id"
    batches = [c[2]["p_events"] for c in fake.calls[3:]]
    assert [len(b) for b in batches] == [3, 3, 1]
    assert [r["otel_span_id"] for b in batches for r in b] == [f"s{n}" for n in range(7)]
    assert all(c[2]["p_business_id"] == "cafe" for c in fake.calls[3:])


def test_ingest_with_no_spans_still_upserts_the_cast():
    fake = FakeClient()
    assert ingest(BUSINESS, [], client=fake) == IngestResult(0, 0, 0, 0)
    assert [c[1] for c in fake.calls] == ["businesses", "agents", "parties"]


def test_ingest_skips_empty_agent_and_party_lists():
    fake = FakeClient()
    ingest(Business(id="b", name="B", agents=[], parties=[]), [], client=fake)
    assert [c[1] for c in fake.calls] == ["businesses"]
