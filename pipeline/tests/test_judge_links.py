"""Judged links (docs/specs/B10-judged-links.md), offline.

The model is a fake that records its calls and returns canned answers; the
database is the fake Supabase client of test_links.py; the cache is tmp_path.
Nothing here touches the network.
"""

import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from canopy import links as L
from canopy.links import JudgeResult, judge_links
from test_links import FakeClient

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone.utc)


def ev(seq, kind, text="", agent="pip", party=None, **payload):
    return {"id": f"e{seq}", "business_id": "cafe", "seq": seq, "kind": kind,
            "agent_id": agent, "to_party_id": party,
            "ts": (T0 + timedelta(minutes=seq)).isoformat(),
            "payload": {"summary": text, **payload} if text else payload}


# 1 input, 2 reasoning, 3 money (asked in chat), 4 input with order, 5 tool_call on order
EVENTS = [
    ev(1, "input", "Customer: can I get a 10 kg catering order next week?"),
    ev(2, "reasoning", "Stock up for the catering order."),
    ev(3, "money", "Pays Northside €310 for 10 kg.", party="northside", tool="bank.transfer"),
    ev(4, "input", "Order #1042: 2 kg house blend.", order_id="1042"),
    ev(5, "tool_call", "Emails Northside a PO, ref #1042.", party="northside", order_id="1042"),
]
GOOD = {"from_seq": 1, "to_seq": 3, "kind": "acts_on",
        "rationale": "Pip paid for 10 kg because a customer asked for a catering order.",
        "evidence_seqs": [1]}


def resp(answer=None, stop_reason="end_turn", text=None):
    body = text if text is not None else json.dumps(answer)
    return SimpleNamespace(stop_reason=stop_reason,
                           content=[SimpleNamespace(type="text", text=body)])


class FakeModel:
    """Records every create() call; returns the canned responses in turn."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.calls = []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kwargs):
        self.calls.append(kwargs)
        r = self.responses[min(len(self.calls), len(self.responses)) - 1]
        if isinstance(r, Exception):
            raise r
        return r


def links_answer(*items):
    return resp({"links": list(items)})


def run(tmp_path, model, events=EVENTS, existing=(), reviewed=(), **kw):
    client = FakeClient(events, existing, reviewed)
    result = judge_links("cafe", client=client, model_client=model,
                         cache_dir=tmp_path / "cache", **kw)
    return result, client


def inserted_rows(client):
    return [row for t, ops in client.writes() for n, a in ops if n == "insert" for row in a[0]]


def jrow(id, frm, to, rationale=GOOD["rationale"], evidence=("e1", "e3"), kind="acts_on",
         created="2026-11-02T10:00:00+00:00"):
    return {"id": id, "from_event": frm, "to_event": to, "kind": kind,
            "rationale": rationale, "evidence": list(evidence), "created_at": created}


# What is stored and what is asked ------------------------------------------------------

def test_stores_a_judged_link_with_the_models_rationale_and_evidence(tmp_path):
    model = FakeModel(links_answer(GOOD))
    result, client = run(tmp_path, model)
    assert result == JudgeResult(events_read=5, proposed=1, inserted=1, updated=0, kept=0,
                                 removed=0, calls=1, cached=0, windows=1)
    assert inserted_rows(client) == [{
        "business_id": "cafe", "from_event": "e1", "to_event": "e3", "kind": "acts_on",
        "basis": "judged", "rationale": GOOD["rationale"], "evidence": ["e1", "e3"]}]


def test_the_request_carries_model_schema_effort_fallback_and_derived_pairs(tmp_path):
    model = FakeModel(links_answer())
    run(tmp_path, model)
    (call,) = model.calls
    assert call["model"] == "claude-opus-5-5"
    assert call["max_tokens"] == 16000
    assert call["betas"] == ["server-side-fallback-2026-07-01"]
    assert call["fallbacks"] == "default"
    assert call["output_config"]["effort"] == "medium"
    fmt = call["output_config"]["format"]
    assert fmt["type"] == "json_schema" and fmt["schema"] == L.JUDGE_SCHEMA
    assert call["system"] == L.JUDGE_SYSTEM
    assert not {"thinking", "temperature", "tool_choice"} & call.keys()
    ((msg),) = call["messages"]
    assert msg["role"] == "user"
    user = msg["content"]
    assert "#4→#5" in user                                   # the derived pair, to exclude
    assert "#2 " not in user                                 # reasoning is not shown
    assert "#3 2026-11-02T09:03Z money pip→northside: [bank.transfer] Pays" in user


def test_schema_is_strict_on_every_object():
    s = L.JUDGE_SCHEMA
    item = s["properties"]["links"]["items"]
    for obj in (s, item):
        assert obj["additionalProperties"] is False
        assert set(obj["required"]) == set(obj["properties"])
    assert item["properties"]["kind"]["enum"] == ["acts_on", "follows", "triggers", "breaks"]


def test_model_can_be_overridden_by_env(tmp_path, monkeypatch):
    monkeypatch.setenv("CANOPY_JUDGE_MODEL", "claude-other")
    model = FakeModel(links_answer())
    run(tmp_path, model)
    assert model.calls[0]["model"] == "claude-other"


def test_long_text_is_cut_to_280_characters():
    line = L._render(ev(9, "message", "x" * 500))
    assert len(line.text.split(": ", 1)[1]) == 280


# Validation ------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [
    {**GOOD, "from_seq": 99},                     # seq not in the window
    {**GOOD, "evidence_seqs": [1, 77]},           # evidence seq not in the window
    {**GOOD, "from_seq": 3, "to_seq": 1},         # from >= to
    {**GOOD, "from_seq": 3, "to_seq": 3},
    {**GOOD, "from_seq": 1, "to_seq": 4},         # to is an input
    {**GOOD, "evidence_seqs": []},                # empty evidence
    {**GOOD, "from_seq": 4, "to_seq": 5},         # already derived-linked
    {**GOOD, "kind": "caused"},                   # not a kind
    {**GOOD, "rationale": " "},                   # blank rationale
    {k: v for k, v in GOOD.items() if k != "kind"},
])
def test_validation_drops_bad_shapes(tmp_path, bad):
    result, client = run(tmp_path, FakeModel(links_answer(bad, GOOD)))
    assert (result.proposed, result.dropped) == (1, 1)
    assert [(r["from_event"], r["to_event"]) for r in inserted_rows(client)] == [("e1", "e3")]


def test_reasoning_seq_is_not_in_the_window(tmp_path):
    result, _ = run(tmp_path, FakeModel(links_answer({**GOOD, "to_seq": 2})))
    assert (result.proposed, result.dropped) == (0, 1)


def test_duplicates_across_windows_keep_the_first(tmp_path, monkeypatch):
    monkeypatch.setattr(L, "WINDOW_SIZE", 4)
    monkeypatch.setattr(L, "WINDOW_OVERLAP", 2)
    monkeypatch.setattr(L, "windows_for", lambda lines: [lines[:3], lines[1:]])
    second = {**GOOD, "rationale": "Another reading."}
    model = FakeModel(links_answer(GOOD), links_answer(second))
    result, client = run(tmp_path, model)
    assert result.calls == 2 and result.proposed == 1
    assert inserted_rows(client)[0]["rationale"] == GOOD["rationale"]


# Windows, cache and the call bound -------------------------------------------------

def test_windows_of_120_overlap_by_20():
    assert L.windows_for([]) == []
    assert [len(w) for w in L.windows_for(list(range(120)))] == [120]
    wins = L.windows_for(list(range(150)))
    assert [(w[0], w[-1]) for w in wins] == [(0, 119), (100, 149)]
    wins = L.windows_for(list(range(300)))
    assert [(w[0], w[-1]) for w in wins] == [(0, 119), (100, 219), (200, 299)]


def many_events(n):
    return [ev(i, "tool_call" if i % 2 else "input", f"event {i}") for i in range(1, n + 1)]


def test_a_rerun_with_the_same_events_makes_zero_calls(tmp_path):
    events = many_events(150)
    first = FakeModel(links_answer(GOOD))
    r1, _ = run(tmp_path, first, events=events)
    assert (r1.windows, r1.calls, r1.cached) == (2, 2, 0)
    second = FakeModel(AssertionError("must not be called"))
    r2, _ = run(tmp_path, second, events=events)
    assert second.calls == []
    assert (r2.calls, r2.cached, r2.windows) == (0, 2, 2)
    assert r2.proposed == r1.proposed


def test_a_new_event_only_changes_its_window(tmp_path):
    events = many_events(150)
    run(tmp_path, FakeModel(links_answer()), events=events)
    r, _ = run(tmp_path, FakeModel(links_answer()), events=events + many_events(151)[-1:])
    assert (r.calls, r.cached) == (1, 1)


def test_max_calls_bounds_uncached_windows(tmp_path):
    model = FakeModel(links_answer())
    r, _ = run(tmp_path, model, events=many_events(150), max_calls=1)
    assert len(model.calls) == 1
    assert (r.calls, r.cached, r.skipped, r.windows) == (1, 0, 1, 2)


def test_no_events_makes_no_calls_and_creates_no_client(tmp_path, monkeypatch):
    import anthropic
    monkeypatch.setattr(anthropic, "Anthropic", lambda: pytest.fail("client created"))
    client = FakeClient([])
    r = judge_links("cafe", client=client, cache_dir=tmp_path)
    assert (r.windows, r.calls) == (0, 0)


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_refusal_or_max_tokens_yields_no_links_and_no_exception(tmp_path, stop):
    model = FakeModel(resp(text="", stop_reason=stop))
    r, client = run(tmp_path, model)
    assert (r.proposed, r.calls, r.stopped) == (0, 1, (stop,))
    assert inserted_rows(client) == []
    assert not list((tmp_path / "cache").glob("*.json"))     # not cached; retried next run


def test_cache_dir_from_env(tmp_path, monkeypatch):
    monkeypatch.setenv("CANOPY_JUDGE_CACHE", str(tmp_path / "env-cache"))
    judge_links("cafe", client=FakeClient(EVENTS), model_client=FakeModel(links_answer()))
    assert len(list((tmp_path / "env-cache").glob("*.json"))) == 1


# Credentials ---------------------------------------------------------------------

def test_missing_credentials_raise_runtime_error_with_the_message(tmp_path):
    no_auth = TypeError('"Could not resolve authentication method. Expected one of api_key"')
    with pytest.raises(RuntimeError, match="set ANTHROPIC_API_KEY or run: ant auth login"):
        run(tmp_path, FakeModel(no_auth))


def test_authentication_error_raises_runtime_error(tmp_path):
    import anthropic
    import httpx
    request = httpx.Request("POST", "https://api.anthropic.com/v1/messages")
    err = anthropic.AuthenticationError("invalid x-api-key",
                                        response=httpx.Response(401, request=request), body=None)
    with pytest.raises(RuntimeError, match="ant auth login"):
        run(tmp_path, FakeModel(err))


def test_default_client_is_created_lazily(tmp_path, monkeypatch):
    import anthropic
    made = []

    def make():
        made.append(1)
        return FakeModel(links_answer())

    monkeypatch.setattr(anthropic, "Anthropic", make)
    client = FakeClient(EVENTS)
    judge_links("cafe", client=client, cache_dir=tmp_path)
    judge_links("cafe", client=client, cache_dir=tmp_path)     # all cached
    assert made == [1]


# Reconcile --------------------------------------------------------------------------

def test_unchanged_link_is_kept(tmp_path):
    r, client = run(tmp_path, FakeModel(links_answer(GOOD)), existing=[jrow("1", "e1", "e3")])
    assert (r.inserted, r.updated, r.kept, r.removed) == (0, 0, 1, 0)
    assert client.writes() == []


def test_changed_rationale_or_evidence_is_updated(tmp_path):
    existing = [jrow("1", "e1", "e3", rationale="old")]
    r, client = run(tmp_path, FakeModel(links_answer(GOOD)), existing=existing)
    assert (r.inserted, r.updated, r.kept, r.removed) == (0, 1, 0, 0)
    ((_, ops),) = client.writes()
    assert ("update", ({"rationale": GOOD["rationale"], "evidence": ["e1", "e3"]},)) in ops
    assert ("eq", ("basis", "judged")) in ops and ("eq", ("id", "1")) in ops

    r, _ = run(tmp_path, FakeModel(links_answer(GOOD)),
               existing=[jrow("1", "e1", "e3", evidence=["e1"])])
    assert r.updated == 1


def test_stale_unreviewed_link_is_removed_and_reviewed_one_kept(tmp_path):
    existing = [jrow("1", "e1", "e5"), jrow("2", "e3", "e5")]
    r, client = run(tmp_path, FakeModel(links_answer(GOOD)), existing=existing, reviewed={"2"})
    assert (r.inserted, r.updated, r.kept, r.removed) == (1, 0, 1, 1)
    verbs = [next(n for n, _ in ops if n in ("insert", "update", "delete"))
             for _, ops in client.writes()]
    assert verbs == ["insert", "delete"]                       # inserts before deletes
    (delete_ops,) = [ops for _, ops in client.writes() if ops[0][0] == "delete"]
    assert ("in_", ("id", ["1"])) in delete_ops
    assert ("eq", ("basis", "judged")) in delete_ops


def test_existing_rows_are_read_with_basis_judged(tmp_path):
    _, client = run(tmp_path, FakeModel(links_answer()))
    (ops,) = [ops for t, ops in client.calls if t == "links" and ops[0][0] == "select"]
    assert ("eq", ("basis", "judged")) in ops


def test_dry_run_calls_the_model_but_writes_nothing(tmp_path):
    model = FakeModel(links_answer(GOOD))
    r, client = run(tmp_path, model, existing=[jrow("9", "e3", "e5")], dry_run=True)
    assert (r.inserted, r.removed, r.calls) == (1, 1, 1)
    assert client.writes() == []
    assert len(list((tmp_path / "cache").glob("*.json"))) == 1


def test_unknown_or_blank_business(tmp_path):
    with pytest.raises(LookupError):
        judge_links("cafe", client=FakeClient(business_exists=False),
                    model_client=FakeModel(), cache_dir=tmp_path)
    with pytest.raises(ValueError):
        judge_links(" ", client=FakeClient(), model_client=FakeModel(), cache_dir=tmp_path)


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
def test_a_partial_run_deletes_nothing(tmp_path, stop):
    r, client = run(tmp_path, FakeModel(resp(text="", stop_reason=stop)),
                    existing=[jrow("1", "e1", "e5")])
    assert (r.removed, r.kept) == (0, 1)
    assert not [ops for _, ops in client.writes() if ops[0][0] == "delete"]
