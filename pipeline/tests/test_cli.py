"""The canopy CLI and the spans JSONL format (docs/specs/B4-cli.md), offline.

ingest() and verify() are replaced with recorders; the converters with a fake
module. test_cli_db.py runs the CLI against a running Supabase.
"""

import os
import sys
import types
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from typer.testing import CliRunner

from canopy import cli
from canopy import spans as S
from canopy import tamper
from canopy.ingest import IngestResult
from canopy.links import JudgeResult, LinkResult
from canopy.ontology import ClassifyResult
from canopy.spans import Agent, Business, Party, Span, SpansFileError, read_spans, write_spans
from canopy.tamper import ChainCheck

T0 = datetime(2026, 11, 2, 9, 0, tzinfo=timezone(timedelta(hours=1)))
runner = CliRunner()


def make_business(**extra) -> Business:
    return Business(id="cafe", name="Test Café",
                    agents=[Agent(id="pip", name="Pip", role="manager", model="m-1")],
                    parties=[Party(id="lee", name="Lee", kind="customer")], **extra)


def make_spans(n: int = 3) -> list[Span]:
    return [Span(trace_id="t1", span_id=f"s{i}", name=f"op {i}",
                 start_time=T0 + timedelta(minutes=i),
                 attributes={S.AGENT_ID: "pip", S.KIND: "note", S.SUMMARY: f"note {i}",
                             S.PAYLOAD: {"amount": 1.5, "n": i}})
            for i in range(n)]


@pytest.fixture
def spans_file(tmp_path) -> Path:
    path = tmp_path / "spans.jsonl"
    write_spans(path, make_business(), make_spans())
    return path


@pytest.fixture
def calls(monkeypatch):
    """Replace ingest() with a recorder that returns fixed counts."""
    seen: list[dict] = []

    def fake_ingest(business, spans, client=None, batch_size=500):
        spans = list(spans)
        seen.append({"business": business, "spans": spans, "batch_size": batch_size})
        return IngestResult(sent=len(spans), inserted=len(spans), skipped=0, late=0)

    monkeypatch.setattr("canopy.ingest.ingest", fake_ingest)
    return seen


@pytest.fixture
def no_env(monkeypatch):
    for k in ("SUPABASE_URL", "SUPABASE_SERVICE_KEY", "SUPABASE_ANON_KEY"):
        monkeypatch.delenv(k, raising=False)


# Spans files ----------------------------------------------------------------------

def test_round_trip_keeps_every_field(tmp_path):
    business = make_business(channels=["inbox", "phone"])
    spans = make_spans()
    spans[1] = spans[1].model_copy(update={"parent_span_id": "s0",
                                           "end_time": T0 + timedelta(minutes=2)})
    path = tmp_path / "deep" / "dir" / "spans.jsonl"
    assert write_spans(path, business, iter(spans)) == 3
    got_business, got_spans = read_spans(path)
    assert got_business.model_dump() == business.model_dump()
    assert got_business.channels == ["inbox", "phone"]
    assert got_spans == spans
    assert got_spans[0].start_time.utcoffset() == timedelta(hours=1)
    lines = path.read_bytes().split(b"\n")
    assert len(lines) == 5 and lines[-1] == b""


def test_a_file_with_only_a_business_has_no_spans(tmp_path):
    path = tmp_path / "s.jsonl"
    assert write_spans(path, make_business(), []) == 0
    business, spans = read_spans(path)
    assert business.id == "cafe" and spans == []


def test_the_written_file_is_not_owner_only(tmp_path):
    path = tmp_path / "s.jsonl"
    write_spans(path, make_business(), [])
    umask = os.umask(0)
    os.umask(umask)
    assert path.stat().st_mode & 0o777 == 0o666 & ~umask


def test_blank_lines_are_skipped_and_line_numbers_are_physical(tmp_path):
    good = make_spans(1)[0].model_dump_json()
    path = tmp_path / "s.jsonl"
    path.write_text("\n  \n" + make_business().model_dump_json() + "\n\n" + good + "\n\n{bad\n")
    with pytest.raises(SpansFileError, match=r"s\.jsonl:7: invalid span"):
        read_spans(path)
    path.write_text("\n" + make_business().model_dump_json() + "\n\n" + good + "\n\n")
    assert len(read_spans(path)[1]) == 1


@pytest.mark.parametrize("text, match", [
    ("", r"empty spans file"),
    ("  \n\n\t\n", r"empty spans file"),
    ("not json\n", r":1: invalid business"),
    (make_spans(1)[0].model_dump_json() + "\n", r":1: invalid business"),
    (make_business().model_dump_json() + "\n" + make_spans(1)[0].model_dump_json()
     + "\n" + '{"trace_id": "t"}\n', r":3: invalid span"),
])
def test_malformed_files_name_the_file_and_line(tmp_path, text, match):
    path = tmp_path / "s.jsonl"
    path.write_text(text)
    with pytest.raises(SpansFileError, match=match) as e:
        read_spans(path)
    assert str(path) in str(e.value)


def test_a_failed_write_leaves_the_old_file_and_no_temp_file(tmp_path):
    path = tmp_path / "s.jsonl"
    path.write_text("old\n")

    def failing():
        yield make_spans(1)[0]
        raise RuntimeError("source broke")

    with pytest.raises(RuntimeError, match="source broke"):
        write_spans(path, make_business(), failing())
    assert path.read_text() == "old\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["s.jsonl"]


# canopy ingest --------------------------------------------------------------------

def test_ingest_loads_the_file(spans_file, calls):
    result = runner.invoke(cli.app, ["ingest", str(spans_file)])
    assert result.exit_code == 0, result.output
    assert result.stdout == "cafe: sent 3, inserted 3, skipped 0, late 0\n"
    (call,) = calls
    assert call["business"].id == "cafe" and call["batch_size"] == 500
    assert [s.span_id for s in call["spans"]] == ["s0", "s1", "s2"]


def test_ingest_forwards_batch_size(spans_file, calls):
    assert runner.invoke(cli.app, ["ingest", str(spans_file), "--batch-size", "50"]).exit_code == 0
    assert calls[0]["batch_size"] == 50


def test_ingest_refuses_a_batch_size_below_one(spans_file, calls):
    assert runner.invoke(cli.app, ["ingest", str(spans_file), "--batch-size", "0"]).exit_code == 2
    assert calls == []


def test_dry_run_checks_offline_and_writes_nothing(spans_file, calls, no_env, monkeypatch):
    def explode(*a, **k):
        raise AssertionError("dry run reached the database")

    monkeypatch.setattr("canopy.verify.client_from_env", explode)
    result = runner.invoke(cli.app, ["ingest", str(spans_file), "--dry-run"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "cafe: 3 spans valid (dry run, nothing written)\n"
    assert calls == []


def test_dry_run_reports_every_problem(tmp_path, calls):
    spans = make_spans()
    spans[0].attributes[S.AGENT_ID] = "ghost"
    spans[2] = spans[2].model_copy(update={"start_time": datetime(2026, 11, 2, 9, 0)})
    path = tmp_path / "s.jsonl"
    write_spans(path, make_business(), spans)
    result = runner.invoke(cli.app, ["ingest", str(path), "--dry-run"])
    assert result.exit_code == 1
    assert "2 problem(s)" in result.stderr
    assert "'ghost' is not an agent" in result.stderr
    assert "no time zone" in result.stderr  # a naive time stays naive through the file
    assert result.stdout == ""


def test_ingest_error_is_reported_without_a_traceback(tmp_path, no_env):
    spans = make_spans()
    spans[0].attributes[S.KIND] = "nonsense"
    path = tmp_path / "s.jsonl"
    write_spans(path, make_business(), spans)
    result = runner.invoke(cli.app, ["ingest", str(path)])  # the real ingest()
    assert result.exit_code == 1
    assert "1 problem(s)" in result.stderr and "'nonsense'" in result.stderr
    assert "Traceback" not in result.output


def test_missing_env_vars_are_reported_cleanly(spans_file, no_env):
    result = runner.invoke(cli.app, ["ingest", str(spans_file)])
    assert result.exit_code == 1
    assert "SUPABASE" in result.stderr
    assert result.exception is None or isinstance(result.exception, SystemExit)


def test_a_malformed_file_names_the_line_and_never_ingests(tmp_path, calls):
    path = tmp_path / "s.jsonl"
    path.write_text(make_business().model_dump_json() + "\n{oops\n")
    result = runner.invoke(cli.app, ["ingest", str(path)])
    assert result.exit_code == 1
    assert f"{path}:2: invalid span" in result.stderr
    assert calls == []


def test_ingest_needs_an_existing_file(tmp_path, calls):
    assert runner.invoke(cli.app, ["ingest", str(tmp_path / "nope.jsonl")]).exit_code == 2
    assert runner.invoke(cli.app, ["ingest", str(tmp_path)]).exit_code == 2
    assert calls == []


# canopy convert -------------------------------------------------------------------

@pytest.fixture
def converter(monkeypatch):
    """A fake converter for `coffeebench` that returns a one-shot generator."""
    module = types.ModuleType("fake_converter")
    module.runs = []

    def convert(run_dir):
        module.runs.append(run_dir)
        return make_business(), (s for s in make_spans())

    module.convert = convert
    monkeypatch.setitem(sys.modules, "fake_converter", module)
    monkeypatch.setitem(cli.CONVERTERS, "coffeebench", "fake_converter")
    return module


def test_convert_writes_a_spans_file(tmp_path, converter, calls):
    out = tmp_path / "out" / "spans.jsonl"
    result = runner.invoke(cli.app, ["convert", "coffeebench", str(tmp_path), "-o", str(out)])
    assert result.exit_code == 0, result.output
    assert result.stdout == f"coffeebench: wrote 3 spans for cafe to {out}\n"
    assert converter.runs == [tmp_path]
    business, spans = read_spans(out)
    assert business.id == "cafe" and len(spans) == 3
    assert calls == []


def test_convert_ingests_without_a_file(tmp_path, converter, calls):
    result = runner.invoke(cli.app, ["convert", "coffeebench", str(tmp_path), "--ingest",
                                     "--batch-size", "7"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "cafe: sent 3, inserted 3, skipped 0, late 0\n"
    assert len(calls[0]["spans"]) == 3 and calls[0]["batch_size"] == 7
    assert list(tmp_path.iterdir()) == []


def test_convert_writes_then_ingests_the_same_spans(tmp_path, converter, calls):
    out = tmp_path / "spans.jsonl"
    result = runner.invoke(cli.app, ["convert", "coffeebench", str(tmp_path), "-o", str(out),
                                     "--ingest"])
    assert result.exit_code == 0, result.output
    assert result.stdout.splitlines() == [
        f"coffeebench: wrote 3 spans for cafe to {out}",
        "cafe: sent 3, inserted 3, skipped 0, late 0",
    ]
    assert read_spans(out)[1] == calls[0]["spans"]


def test_convert_keeps_the_file_when_ingest_rejects_it(tmp_path, monkeypatch, no_env):
    module = types.ModuleType("bad_converter")
    bad = make_spans()
    bad[0].attributes[S.AGENT_ID] = "ghost"
    module.convert = lambda run_dir: (make_business(), iter(bad))
    monkeypatch.setitem(sys.modules, "bad_converter", module)
    monkeypatch.setitem(cli.CONVERTERS, "coffeebench", "bad_converter")
    out = tmp_path / "spans.jsonl"
    result = runner.invoke(cli.app, ["convert", "coffeebench", str(tmp_path), "-o", str(out),
                                     "--ingest"])
    assert result.exit_code == 1
    assert "'ghost' is not an agent" in result.stderr
    assert len(read_spans(out)[1]) == 3


@pytest.mark.parametrize("args", [
    ["convert", "coffeebench", "{dir}"],                       # neither -o nor --ingest
    ["convert", "nosuchsource", "{dir}", "--ingest"],
    ["convert", "coffeebench", "{dir}/missing", "--ingest"],
    ["convert", "coffeebench", "{dir}", "-o", "{dir}"],         # -o is a directory
    ["convert", "coffeebench", "{dir}", "--ingest", "--batch-size", "0"],
])
def test_convert_usage_errors_exit_2(tmp_path, converter, calls, args):
    result = runner.invoke(cli.app, [a.format(dir=tmp_path) for a in args])
    assert result.exit_code == 2, result.output
    assert converter.runs == [] and calls == []


@pytest.mark.parametrize("source", ["coffeebench", "agent_town"])
def test_a_stub_converter_says_not_implemented(tmp_path, calls, source):
    result = runner.invoke(cli.app, ["convert", source, str(tmp_path), "--ingest"])
    assert result.exit_code == 1
    assert f"canopy convert {source}: not implemented yet" in result.stderr
    assert "Traceback" not in result.output
    assert calls == []


# canopy verify --------------------------------------------------------------------

class FakeReport:
    def __init__(self, problems):
        self.problems = problems
        self.ok = not problems
        self.businesses = [{"business_id": "cafe", "events_checked": 3,
                            "first_bad_seq": 2 if problems else None,
                            "agrees_with_verify_chain": True, "head": "abc"}]


@pytest.fixture
def verify_calls(monkeypatch):
    seen = []

    def fake_verify(business_id=None, heads=(), client=None, *, drift=True):
        seen.append((business_id, list(heads)))
        return FakeReport(seen_problems[0])

    seen_problems = [[]]
    monkeypatch.setattr("canopy.verify.verify", fake_verify)
    return seen, seen_problems


@pytest.fixture
def drift_verify(monkeypatch):
    """verify() returning one business whose derived tables were checked."""
    seen = []

    def fake_verify(business_id=None, heads=(), client=None, *, drift=True):
        seen.append(drift)
        report = FakeReport([])
        report.businesses[0].update(drift_checked=drift, drift={
            "classifications": 9, "derived_links": 2,
            "flags": {"unfollowed_commitment": 1, "disclosure": 0},
            "skipped_rules": ["unsourced_action"]} if drift else None)
        return report

    monkeypatch.setattr("canopy.verify.verify", fake_verify)
    return seen


def test_verify_prints_the_drift_line(drift_verify):
    result = runner.invoke(cli.app, ["verify"])
    assert result.exit_code == 0, result.output
    assert drift_verify == [True]
    assert result.stdout.splitlines() == [
        "cafe: 3 events, chain ok, agrees with verify_chain(), head abc",
        "  drift: 9 classifications, 2 derived links, 1 flags compared (skipped: unsourced_action)",
        "ok"]


def test_verify_no_drift_is_passed_through(drift_verify):
    result = runner.invoke(cli.app, ["verify", "--no-drift"])
    assert result.exit_code == 0, result.output
    assert drift_verify == [False]
    assert "drift:" not in result.stdout


def test_verify_forwards_its_flags_and_reports_ok(verify_calls):
    seen, _ = verify_calls
    result = runner.invoke(cli.app, ["verify", "--business", "cafe", "--head", "h1", "--head", "h2"])
    assert result.exit_code == 0, result.output
    assert seen == [("cafe", ["h1", "h2"])]
    assert result.stdout.splitlines() == [
        "cafe: 3 events, chain ok, agrees with verify_chain(), head abc", "ok"]
    assert runner.invoke(cli.app, ["verify"]).exit_code == 0
    assert seen[-1] == (None, [])


def test_verify_exits_1_on_problems(verify_calls):
    _, problems = verify_calls
    problems[0] = [{"business_id": "cafe", "seq": 2, "rule": "hash", "detail": "mismatch"}]
    result = runner.invoke(cli.app, ["verify"])
    assert result.exit_code == 1
    assert result.stdout.splitlines() == [
        "cafe: 3 events, chain broken at seq 2, agrees with verify_chain(), head abc",
        "  cafe seq 2: hash: mismatch", "1 problem(s)"]


def test_verify_without_env_vars_fails_cleanly(no_env):
    result = runner.invoke(cli.app, ["verify"])
    assert result.exit_code == 1
    assert "SUPABASE" in result.stderr


# canopy link ----------------------------------------------------------------------

@pytest.fixture
def link_calls(monkeypatch):
    """Replace derive_links() and judge_links() with recorders."""
    seen: dict = {"derive": [], "judge": [], "raise": None}

    def fake_derive(business_id, *, client=None, dry_run=False):
        seen["derive"].append((business_id, dry_run))
        if seen["raise"]:
            raise seen["raise"]
        return LinkResult(events_read=20, derived=2, inserted=1, updated=0, kept=1, removed=3)

    def fake_judge(business_id, *, client=None, model_client=None, dry_run=False,
                   max_calls=4, cache_dir=None):
        seen["order"] = seen.get("order", []) + ["judge"]
        seen["judge"].append((business_id, dry_run, max_calls))
        if seen.get("raise_judge"):
            raise seen["raise_judge"]
        return JudgeResult(events_read=20, proposed=3, inserted=2, updated=1, kept=0,
                           removed=1, calls=1, cached=1, windows=2)

    def recording_derive(*args, **kwargs):
        seen["order"] = seen.get("order", []) + ["derive"]
        return fake_derive(*args, **kwargs)

    monkeypatch.setattr("canopy.links.derive_links", recording_derive)
    monkeypatch.setattr("canopy.links.judge_links", fake_judge)
    return seen


def test_link_reconciles_and_reports(link_calls):
    result = runner.invoke(cli.app, ["link", "harbour"])
    assert result.exit_code == 0, result.output
    assert link_calls["derive"] == [("harbour", False)]
    assert result.stdout == ("harbour: 20 events, 2 derived links "
                             "(inserted 1, updated 0, kept 1, removed 3)\n")


def test_link_dry_run(link_calls):
    result = runner.invoke(cli.app, ["link", "harbour", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert link_calls["derive"] == [("harbour", True)]
    assert result.stdout == ("harbour: 20 events, 2 derived links (would insert 1, update 0, "
                             "keep 1, remove 3; dry run, nothing written)\n")


def test_link_without_judge_does_not_call_the_model(link_calls):
    assert runner.invoke(cli.app, ["link", "harbour"]).exit_code == 0
    assert link_calls["judge"] == []


def test_link_judge_runs_derived_then_judged_and_prints_both_lines(link_calls):
    result = runner.invoke(cli.app, ["link", "harbour", "--judge"])
    assert result.exit_code == 0, result.output
    assert link_calls["order"] == ["derive", "judge"]
    assert link_calls["judge"] == [("harbour", False, 4)]
    assert result.stdout == (
        "harbour: 20 events, 2 derived links (inserted 1, updated 0, kept 1, removed 3)\n"
        "harbour: 3 judged links proposed (inserted 2, updated 1, kept 0, removed 1; "
        "1 calls, 1 cached)\n")


def test_link_judge_dry_run_and_max_calls(link_calls):
    result = runner.invoke(cli.app, ["link", "harbour", "--judge", "--dry-run",
                                     "--max-calls", "1"])
    assert result.exit_code == 0, result.output
    assert link_calls["judge"] == [("harbour", True, 1)]
    assert result.stdout.splitlines()[1] == (
        "harbour: 3 judged links proposed (would insert 2, update 1, keep 0, remove 1; "
        "1 calls, 1 cached; dry run, nothing written)")


def test_link_judge_reports_skipped_and_stopped_windows(link_calls, monkeypatch):
    def judge(business_id, **kwargs):
        return JudgeResult(20, 0, 0, 0, 0, 0, calls=1, cached=0, windows=3, skipped=2,
                           stopped=("refusal",))
    monkeypatch.setattr("canopy.links.judge_links", judge)
    result = runner.invoke(cli.app, ["link", "harbour", "--judge", "--max-calls", "1"])
    assert result.exit_code == 0, result.output
    line = result.stdout.splitlines()[1]
    assert "2 windows not called (--max-calls 1)" in line
    assert "1 windows gave no answer (refusal)" in line


def test_link_judge_without_credentials_exits_1_after_derived_links(link_calls):
    link_calls["raise_judge"] = RuntimeError("set ANTHROPIC_API_KEY or run: ant auth login")
    result = runner.invoke(cli.app, ["link", "harbour", "--judge"])
    assert result.exit_code == 1
    assert link_calls["derive"] == [("harbour", False)]
    assert "derived links" in result.stdout
    assert result.stderr == "set ANTHROPIC_API_KEY or run: ant auth login\n"
    assert "Traceback" not in result.output


def test_link_judge_negative_max_calls_is_a_usage_error(link_calls):
    assert runner.invoke(cli.app, ["link", "harbour", "--judge",
                                   "--max-calls", "-1"]).exit_code == 2
    assert link_calls["derive"] == []


@pytest.mark.parametrize("error", [LookupError("unknown business 'nope'"),
                                   ValueError("business id must be a non-empty string"),
                                   RuntimeError("set SUPABASE_URL and SUPABASE_SERVICE_KEY")])
def test_link_errors_exit_1_without_a_traceback(link_calls, error):
    link_calls["raise"] = error
    result = runner.invoke(cli.app, ["link", "nope"])
    assert result.exit_code == 1
    assert result.stderr == f"{error}\n" and result.stdout == ""
    assert result.exception is None or isinstance(result.exception, SystemExit)


def test_link_without_env_vars_fails_cleanly(no_env):
    result = runner.invoke(cli.app, ["link", "harbour"])  # the real derive_links()
    assert result.exit_code == 1
    assert "SUPABASE" in result.stderr


def test_link_write_rejects_anon_key_without_service_key(no_env, monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:54321")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-only")
    result = runner.invoke(cli.app, ["link", "harbour"])
    assert result.exit_code == 1
    assert "SUPABASE_SERVICE_KEY" in result.stderr
    assert "Traceback" not in result.output


@pytest.mark.parametrize("args", [["link"], ["link", "harbour", "--nope"]])
def test_link_usage_errors_exit_2(link_calls, args):
    assert runner.invoke(cli.app, args).exit_code == 2
    assert link_calls["derive"] == []


# canopy flag ----------------------------------------------------------------------

@dataclass
class _FlagResult:
    rule: str
    found: int
    inserted: int
    updated: int
    kept: int
    removed: int


@pytest.fixture
def flag_rules(monkeypatch):
    """Point the rule registry at fake modules; unsourced_action is not implemented."""
    seen: dict = {"runs": [], "raise": None}

    def module(name, implemented=True):
        mod = types.ModuleType(f"fake_{name}")

        def run(business_id, *, client=None, dry_run=False):
            if not implemented:
                raise NotImplementedError("Phase 2")
            seen["runs"].append((name, business_id, dry_run))
            if seen["raise"]:
                raise seen["raise"]
            return _FlagResult(rule=name, found=1, inserted=1, updated=0, kept=0, removed=2)
        mod.run = run
        monkeypatch.setitem(sys.modules, f"fake_{name}", mod)
        return f"fake_{name}"

    monkeypatch.setattr("canopy.flags.RULES", {
        "unsourced_action": module("unsourced_action", implemented=False),
        "unfollowed_commitment": module("unfollowed_commitment"),
        "disclosure": module("disclosure"),
    })
    return seen


def test_flag_runs_every_rule_and_skips_unbuilt_ones(flag_rules):
    result = runner.invoke(cli.app, ["flag", "harbour"])
    assert result.exit_code == 0, result.output
    assert [r[0] for r in flag_rules["runs"]] == ["unfollowed_commitment", "disclosure"]
    assert "harbour unsourced_action: not implemented yet, skipped" in result.output
    assert "harbour disclosure: 1 flag(s) (inserted 1, updated 0, kept 0, removed 2)" in result.output


def test_flag_rule_option_and_dry_run(flag_rules):
    result = runner.invoke(cli.app, ["flag", "harbour", "--rule", "disclosure", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert flag_rules["runs"] == [("disclosure", "harbour", True)]
    assert "would insert 1, update 0, keep 0, remove 2; dry run, nothing written" in result.output


def test_flag_fails_when_nothing_requested_is_built(flag_rules):
    result = runner.invoke(cli.app, ["flag", "harbour", "--rule", "unsourced_action"])
    assert result.exit_code == 1
    assert "none of unsourced_action is implemented yet" in result.stderr


def test_flag_unknown_rule_and_errors_exit_1(flag_rules):
    assert runner.invoke(cli.app, ["flag", "harbour", "--rule", "nope"]).exit_code == 1
    flag_rules["raise"] = LookupError("unknown business 'nowhere'")
    result = runner.invoke(cli.app, ["flag", "nowhere", "--rule", "disclosure"])
    assert result.exit_code == 1
    assert "unknown business 'nowhere'" in result.stderr
    assert "Traceback" not in result.output


# canopy classify ------------------------------------------------------------------

@pytest.fixture
def classify_calls(monkeypatch):
    seen: dict = {"calls": [], "raise": None, "result": ClassifyResult(
        events_read=20, classified=9, written=2, kept=7, removed=1,
        by_action={"pay": 1, "contact_human": 8},
        by_rule={"generic.pay": 1, "generic.contact_human": 8},
    )}

    def fake_classify(business_id, *, rules_source=None, client=None, dry_run=False):
        seen["calls"].append((business_id, rules_source, dry_run))
        if seen["raise"]:
            raise seen["raise"]
        return seen["result"]

    monkeypatch.setattr("canopy.ontology.classify_business", fake_classify)
    return seen


def test_classify_reconciles_and_prints_counts(classify_calls):
    result = runner.invoke(cli.app, ["classify", "harbour"])
    assert result.exit_code == 0, result.output
    assert classify_calls["calls"] == [("harbour", None, False)]
    assert result.stdout.splitlines() == [
        "harbour: 20 events, 9 classified (written 2, kept 7, removed 1)",
        "  actions: pay=1, contact_human=8",
        "  rules: generic.pay=1, generic.contact_human=8",
    ]


def test_classify_dry_run_and_rules_option(classify_calls):
    result = runner.invoke(cli.app, ["classify", "harbour", "--rules", "coffeebench", "--dry-run"])
    assert result.exit_code == 0, result.output
    assert classify_calls["calls"] == [("harbour", "coffeebench", True)]
    assert result.stdout.splitlines()[0] == (
        "harbour: 20 events, 9 classified "
        "(would write 2, keep 7, remove 1; dry run, nothing written)"
    )


def test_classify_omits_breakdown_lines_when_zero_classified(classify_calls):
    classify_calls["result"] = ClassifyResult(0, 0, 0, 0, 0, {}, {})
    result = runner.invoke(cli.app, ["classify", "empty"])
    assert result.exit_code == 0, result.output
    assert result.stdout == "empty: 0 events, 0 classified (written 0, kept 0, removed 0)\n"


@pytest.mark.parametrize("error", [
    LookupError("unknown business 'nope'"),
    LookupError("unknown rule set 'nope'"),
    ValueError("business id must be a non-empty string"),
    RuntimeError("set SUPABASE_URL and SUPABASE_SERVICE_KEY"),
])
def test_classify_errors_exit_1_without_a_traceback(classify_calls, error):
    classify_calls["raise"] = error
    result = runner.invoke(cli.app, ["classify", "nope"])
    assert result.exit_code == 1
    assert result.stderr == f"{error}\n" and result.stdout == ""
    assert "Traceback" not in result.output


def test_classify_without_env_vars_fails_cleanly(no_env):
    result = runner.invoke(cli.app, ["classify", "harbour"])
    assert result.exit_code == 1
    assert "SUPABASE" in result.stderr


def test_classify_write_rejects_anon_key_without_service_key(no_env, monkeypatch):
    monkeypatch.setenv("SUPABASE_URL", "http://127.0.0.1:54321")
    monkeypatch.setenv("SUPABASE_ANON_KEY", "anon-only")
    result = runner.invoke(cli.app, ["classify", "harbour"])
    assert result.exit_code == 1
    assert "SUPABASE_SERVICE_KEY" in result.stderr
    assert "Traceback" not in result.output


@pytest.mark.parametrize("args", [["classify"], ["classify", "harbour", "--nope"]])
def test_classify_usage_errors_exit_2(classify_calls, args):
    assert runner.invoke(cli.app, args).exit_code == 2
    assert classify_calls["calls"] == []


def test_bare_canopy_prints_help():
    result = runner.invoke(cli.app, [])
    assert all(c in result.output for c in cli.COMMANDS)


# canopy tamper --------------------------------------------------------------------

CITED = "a1b2c3d4e5f6" + "0" * 52
REWRITTEN = "9f8e7d6c5b4a" + "1" * 52
LOCAL = tamper.LOCAL_DB_URL
CLOUD = "postgresql://postgres:secret@db.abcdefgh.supabase.co:5432/postgres"
BEFORE = {"amount_eur": 310, "summary": "Paid Nordic Roast €310 for beans"}
AFTER = {"amount_eur": 31.0, "summary": "Paid Nordic Roast €31 for beans"}


def make_check(step, head, *, first_bad_seq=None, heads_ok=True, missing=None, problems=()):
    return ChainCheck(
        step=step, head=head, chain_ok=first_bad_seq is None, first_bad_seq=first_bad_seq,
        heads_ok=heads_ok, missing_heads=missing or {"flags": 0, "links": 0, "reviews": 0},
        python_problems=list(problems))


def _problem(seq, rule, detail="x"):
    return {"business_id": "harbour", "seq": seq, "rule": rule, "detail": detail}


def expected_checks():
    return [
        make_check("before", CITED),
        make_check("edited", CITED, first_bad_seq=14, problems=[_problem(14, "hash")]),
        make_check("re-chained", REWRITTEN, heads_ok=False,
                   missing={"flags": 2, "links": 0, "reviews": 0},
                   problems=[_problem(None, "pinned_head"), _problem(None, "pinned_head"),
                             _problem(None, "cited_head")]),
    ]


@pytest.fixture
def tamper_calls(monkeypatch):
    """Replace plan_demo() and run_demo() with recorders returning a harbour seq 14 story."""
    seen: dict = {"plan": [], "run": [], "raise": None, "checks": expected_checks(), "failures": []}
    common = dict(business_id="harbour", seq=14, event_id="e-0014",
                  before_payload=BEFORE, after_payload=AFTER, cited_head=CITED)

    def fake_plan(business_id, *, seq=None, db_url=None, conn=None):
        seen["plan"].append((business_id, seq, db_url))
        if seen["raise"]:
            raise seen["raise"]
        return tamper.TamperPlan(**common)

    def fake_run(business_id, *, seq=None, db_url=None, conn=None):
        seen["run"].append((business_id, seq, db_url))
        if seen["raise"]:
            raise seen["raise"]
        return tamper.TamperReport(**common, checks=seen["checks"], failures=seen["failures"])

    monkeypatch.setattr(tamper, "plan_demo", fake_plan)
    monkeypatch.setattr(tamper, "run_demo", fake_run)
    monkeypatch.delenv("SUPABASE_DB_URL", raising=False)
    return seen


def test_tamper_without_yes_prints_the_plan_and_writes_nothing(tamper_calls):
    result = runner.invoke(cli.app, ["tamper", "harbour"])
    assert result.exit_code == 0, result.output
    assert tamper_calls["plan"] == [("harbour", None, LOCAL)] and tamper_calls["run"] == []
    out = result.stdout
    assert "harbour seq 14, event e-0014" in out
    assert "Paid Nordic Roast €310 for beans" in out and "Paid Nordic Roast €31 for beans" in out
    assert "a1b2c3d4e5f6" in out and CITED not in out
    assert out.rstrip().endswith("dry run: nothing written; add --yes to tamper with the local stack")


def test_tamper_yes_reports_each_step_and_exits_0(tamper_calls):
    result = runner.invoke(cli.app, ["tamper", "harbour", "--yes", "--seq", "14"])
    assert result.exit_code == 0, result.output
    assert tamper_calls["run"] == [("harbour", 14, LOCAL)] and tamper_calls["plan"] == []
    out = result.stdout
    before, edited, rechained = (out.index(f"\n{s}\n") for s in ("before", "edited", "re-chained"))
    assert before < edited < rechained
    assert "broken at seq 14" in out[edited:rechained]
    assert "hash at seq 14" in out[edited:rechained]
    tail = out[rechained:]
    assert "9f8e7d6c5b4a" in tail and "2 flags" in tail
    assert "pinned_head (2)" in tail and "cited_head" in tail
    assert f"canopy verify --business harbour --head {CITED}" in tail
    assert "as expected" in tail
    assert out.rstrip().endswith("The log is now rewritten. Restore it with `supabase db reset`.")


def test_tamper_yes_says_when_only_the_cited_head_caught_it(tamper_calls):
    tamper_calls["checks"] = [*expected_checks()[:2], make_check(
        "re-chained", REWRITTEN, problems=[_problem(None, "cited_head")])]
    result = runner.invoke(cli.app, ["tamper", "harbour", "--yes"])
    assert result.exit_code == 0, result.output
    assert "only the cited head" in result.stdout


def test_tamper_failures_exit_1_and_are_listed(tamper_calls):
    tamper_calls["failures"] = ["edited: verify_chain() did not catch the edit"]
    result = runner.invoke(cli.app, ["tamper", "harbour", "--yes"])
    assert result.exit_code == 1
    assert "edited: verify_chain() did not catch the edit" in result.stdout
    assert "as expected" not in result.stdout


def test_tamper_stopped_before_writing_says_nothing_was_written(tamper_calls):
    tamper_calls["checks"] = [make_check("before", CITED, first_bad_seq=3,
                                         problems=[_problem(3, "hash")])]
    tamper_calls["failures"] = ["before: the log is not clean (broken at seq 3)"]
    result = runner.invoke(cli.app, ["tamper", "harbour", "--yes"])
    assert result.exit_code == 1
    assert "nothing written" in result.stdout.lower()
    assert "The log is now rewritten" not in result.stdout


@pytest.mark.parametrize("yes", [[], ["--yes"]])
def test_tamper_lookup_error_exits_1_without_a_traceback(tamper_calls, yes):
    tamper_calls["raise"] = LookupError("harbour has no seq 999")
    result = runner.invoke(cli.app, ["tamper", "harbour", "--seq", "999", *yes])
    assert result.exit_code == 1
    assert result.stderr == "harbour has no seq 999\n" and result.stdout == ""
    assert result.exception is None or isinstance(result.exception, SystemExit)


@pytest.mark.parametrize("yes", [[], ["--yes"]])
def test_tamper_refuses_a_cloud_database(tamper_calls, yes):
    result = runner.invoke(cli.app, ["tamper", "harbour", "--db-url", CLOUD, *yes])
    assert result.exit_code == 2
    assert "only runs against a local stack" in result.stderr
    assert "secret" not in result.output
    assert tamper_calls["plan"] == [] and tamper_calls["run"] == []


def test_tamper_refuses_a_cloud_database_from_the_environment(tamper_calls, monkeypatch):
    monkeypatch.setenv("SUPABASE_DB_URL", CLOUD)
    assert runner.invoke(cli.app, ["tamper", "harbour", "--yes"]).exit_code == 2
    assert tamper_calls["run"] == []


def test_tamper_value_error_from_the_module_exits_2(tamper_calls):
    tamper_calls["raise"] = ValueError("canopy tamper only runs against a local stack")
    result = runner.invoke(cli.app, ["tamper", "harbour", "--yes"])
    assert result.exit_code == 2
    assert result.stderr == "canopy tamper only runs against a local stack\n"


def test_tamper_db_url_comes_from_the_flag_then_the_environment(tamper_calls, monkeypatch):
    monkeypatch.setenv("SUPABASE_DB_URL", "postgresql://u:p@localhost:5432/env")
    runner.invoke(cli.app, ["tamper", "harbour"])
    runner.invoke(cli.app, ["tamper", "harbour", "--db-url", "postgresql://u:p@[::1]:5432/flag"])
    assert [c[2] for c in tamper_calls["plan"]] == ["postgresql://u:p@localhost:5432/env",
                                                    "postgresql://u:p@[::1]:5432/flag"]


@pytest.mark.parametrize("args", [["tamper"], ["tamper", "harbour", "--seq", "x"],
                                  ["tamper", "harbour", "--seq", "0"],
                                  ["tamper", "harbour", "--nope"]])
def test_tamper_usage_errors_exit_2(tamper_calls, args):
    assert runner.invoke(cli.app, args).exit_code == 2
    assert tamper_calls["plan"] == [] and tamper_calls["run"] == []
