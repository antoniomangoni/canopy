"""Command line: canopy convert | ingest | classify | link | flag | verify | tamper.

The specs are docs/specs/B4-cli.md and the Phase 2 command specs (e.g.
docs/specs/B6-derived-links.md). Commands import what they need when they run,
so `canopy --help` is quick and each command delegates its reads and writes to
its own module.
"""

import importlib
import json
import os
from enum import Enum
from pathlib import Path
from typing import Annotated

import typer

from canopy.ingest import DEFAULT_BATCH_SIZE

COMMANDS = {
    "convert": "convert a source's traces to spans (Phase 1)",
    "ingest": "load a spans JSONL file into the event log (Phase 1)",
    "classify": "assign actions and commitments (Phase 2)",
    "link": "write derived and judged links (Phases 2-3)",
    "flag": "run the flag rules (Phase 2)",
    "verify": "re-walk the hash chain in Python, check pinned and cited heads, and check derived tables for drift",
    "tamper": "edit and re-chain one event on a local stack, and show what catches it",
}
PLACEHOLDERS: tuple[str, ...] = ()  # every command is built

# Each module exports convert(run_dir: Path) -> tuple[Business, Iterator[Span]].
CONVERTERS = {
    "coffeebench": "canopy.converters.coffeebench",
    "agent_town": "canopy.converters.agent_town",
}


class Source(str, Enum):
    coffeebench = "coffeebench"
    agent_town = "agent_town"


app = typer.Typer(name="canopy", help=__doc__.splitlines()[0], no_args_is_help=True, add_completion=False)

BatchSize = Annotated[int, typer.Option("--batch-size", min=1,
                                        help="events per call to ingest_events()")]


def _fail(message: str) -> None:
    typer.echo(message, err=True)
    raise typer.Exit(1)


def _ingest(business, spans, batch_size: int) -> None:
    from canopy.ingest import IngestError, ingest

    try:
        r = ingest(business, spans, batch_size=batch_size)
    except IngestError as e:
        _fail(str(e))
    except RuntimeError as e:  # SUPABASE_URL or SUPABASE_SERVICE_KEY missing
        _fail(str(e))
    typer.echo(f"{business.id}: sent {r.sent}, inserted {r.inserted}, "
               f"skipped {r.skipped}, late {r.late}")


@app.command(help=COMMANDS["convert"])
def convert(
    source: Annotated[Source, typer.Argument(help="the source the run came from")],
    run_dir: Annotated[Path, typer.Argument(exists=True, file_okay=False, dir_okay=True,
                                            readable=True, help="the run's directory")],
    output: Annotated[Path | None, typer.Option("--output", "-o", dir_okay=False,
                                                help="write the spans to this JSONL file")] = None,
    do_ingest: Annotated[bool, typer.Option("--ingest",
                                            help="load the spans into the event log")] = False,
    batch_size: BatchSize = DEFAULT_BATCH_SIZE,
) -> None:
    if output is None and not do_ingest:
        raise typer.BadParameter("pass --output/-o, --ingest, or both")
    from canopy.spans import write_spans

    module = importlib.import_module(CONVERTERS[source.value])
    try:
        business, spans = module.convert(run_dir)
    except NotImplementedError as e:
        _fail(f"canopy convert {source.value}: not implemented yet ({e})")

    if output is not None:
        if do_ingest:
            spans = list(spans)  # used twice: once for the file, once for ingest
        n = write_spans(output, business, spans)
        typer.echo(f"{source.value}: wrote {n} spans for {business.id} to {output}")
    if do_ingest:
        _ingest(business, spans, batch_size)


@app.command(help=COMMANDS["ingest"])
def ingest(
    spans_file: Annotated[Path, typer.Argument(exists=True, file_okay=True, dir_okay=False,
                                               readable=True, help="a spans JSONL file")],
    dry_run: Annotated[bool, typer.Option("--dry-run",
                                          help="check the spans; write nothing")] = False,
    batch_size: BatchSize = DEFAULT_BATCH_SIZE,
) -> None:
    from canopy.spans import SpansFileError, read_spans

    try:
        business, spans = read_spans(spans_file)
    except SpansFileError as e:
        _fail(str(e))

    if dry_run:
        from canopy.ingest import IngestError, event_rows

        try:
            rows = event_rows(business, spans)
        except IngestError as e:
            _fail(str(e))
        typer.echo(f"{business.id}: {len(rows)} spans valid (dry run, nothing written)")
        return
    _ingest(business, spans, batch_size)


@app.command(help=COMMANDS["classify"])
def classify(
    business: Annotated[str, typer.Argument(help="the business id, e.g. harbour")],
    rules: Annotated[str | None, typer.Option(
        "--rules", help="source rule set to layer ahead of generic")] = None,
    dry_run: Annotated[bool, typer.Option(
        "--dry-run", help="show what would change; write nothing")] = False,
) -> None:
    from canopy.ontology import classify_business

    try:
        r = classify_business(business, rules_source=rules, dry_run=dry_run)
    except (LookupError, ValueError) as e:
        _fail(str(e))
    except RuntimeError as e:  # SUPABASE_URL or a key missing
        _fail(str(e))
    head = f"{business}: {r.events_read} events, {r.classified} classified"
    if dry_run:
        typer.echo(f"{head} (would write {r.written}, keep {r.kept}, "
                   f"remove {r.removed}; dry run, nothing written)")
    else:
        typer.echo(f"{head} (written {r.written}, kept {r.kept}, removed {r.removed})")
    if r.by_action:
        typer.echo("  actions: " + ", ".join(f"{k}={v}" for k, v in r.by_action.items()))
    if r.by_rule:
        typer.echo("  rules: " + ", ".join(f"{k}={v}" for k, v in r.by_rule.items()))


@app.command(help=COMMANDS["link"])
def link(
    business: Annotated[str, typer.Argument(help="the business id, e.g. harbour")],
    dry_run: Annotated[bool, typer.Option("--dry-run",
                                          help="show what would change; write nothing")] = False,
    judge: Annotated[bool, typer.Option("--judge",
                                        help="then also propose links with Claude "
                                             "(docs/specs/B10-judged-links.md)")] = False,
    max_calls: Annotated[int, typer.Option("--max-calls", min=0,
                                           help="with --judge: most model calls this run "
                                                "(cached windows are free)")] = 4,
) -> None:
    from canopy import links

    try:
        r = links.derive_links(business, dry_run=dry_run)
    except (LookupError, ValueError) as e:
        _fail(str(e))
    except RuntimeError as e:  # SUPABASE_URL or a key missing
        _fail(str(e))
    head = f"{business}: {r.events_read} events, {r.derived} derived links"
    if dry_run:
        typer.echo(f"{head} (would insert {r.inserted}, update {r.updated}, keep {r.kept}, "
                   f"remove {r.removed}; dry run, nothing written)")
    else:
        typer.echo(f"{head} (inserted {r.inserted}, updated {r.updated}, kept {r.kept}, "
                   f"removed {r.removed})")
    if not judge:
        return

    try:
        j = links.judge_links(business, dry_run=dry_run, max_calls=max_calls)
    except (LookupError, ValueError) as e:
        _fail(str(e))
    except RuntimeError as e:  # Anthropic credentials (or Supabase env) missing
        _fail(str(e))
    head = f"{business}: {j.proposed} judged links proposed"
    tail = f"{j.calls} calls, {j.cached} cached"
    if j.skipped:
        tail += f", {j.skipped} windows not called (--max-calls {max_calls})"
    if j.stopped:
        tail += f", {len(j.stopped)} windows gave no answer ({', '.join(j.stopped)})"
    if dry_run:
        typer.echo(f"{head} (would insert {j.inserted}, update {j.updated}, keep {j.kept}, "
                   f"remove {j.removed}; {tail}; dry run, nothing written)")
    else:
        typer.echo(f"{head} (inserted {j.inserted}, updated {j.updated}, kept {j.kept}, "
                   f"removed {j.removed}; {tail})")


@app.command(help=COMMANDS["flag"])
def flag(
    business: Annotated[str, typer.Argument(help="the business id, e.g. harbour")],
    rule: Annotated[list[str] | None, typer.Option(
        "--rule", metavar="RULE",
        help="only this rule (repeatable): unsourced_action, unfollowed_commitment, disclosure")] = None,
    dry_run: Annotated[bool, typer.Option("--dry-run",
                                          help="show what would change; write nothing")] = False,
) -> None:
    from canopy.flags import RULES

    unknown = [r for r in rule or [] if r not in RULES]
    if unknown:
        _fail(f"unknown rule {unknown[0]!r}; choose from {', '.join(RULES)}")
    chosen = rule or list(RULES)
    ran = 0
    for name in chosen:
        try:
            module = importlib.import_module(RULES[name])
        except ModuleNotFoundError as e:
            if e.name != RULES[name]:  # a real missing dependency, not an unbuilt rule
                raise
            module = None
        try:
            if module is None:
                raise NotImplementedError(name)
            r = module.run(business, dry_run=dry_run)
        except NotImplementedError:
            typer.echo(f"{business} {name}: not implemented yet, skipped")
            continue
        except (LookupError, ValueError, RuntimeError) as e:  # RuntimeError: SUPABASE_* missing
            _fail(str(e))
        ran += 1
        verb = (("would insert", "update", "keep", "remove") if dry_run
                else ("inserted", "updated", "kept", "removed"))
        tail = "; dry run, nothing written" if dry_run else ""
        typer.echo(f"{business} {name}: {r.found} flag(s) ({verb[0]} {r.inserted}, {verb[1]} {r.updated}, "
                   f"{verb[2]} {r.kept}, {verb[3]} {r.removed}{tail})")
    if ran == 0:
        _fail(f"canopy flag: none of {', '.join(chosen)} is implemented yet")


@app.command(help=COMMANDS["verify"])
def verify(
    business: Annotated[str | None, typer.Option("--business", help="only this business id")] = None,
    head: Annotated[list[str] | None, typer.Option(
        "--head", metavar="HASH",
        help="a head cited outside the database; it must still be in the chain")] = None,
    no_drift: Annotated[bool, typer.Option(
        "--no-drift", help="skip recomputing classifications, derived links and flags")] = False,
) -> None:
    from canopy.verify import verify as run_verify

    try:
        report = run_verify(business, head or (), drift=not no_drift)
    except RuntimeError as e:  # SUPABASE_URL or a key missing
        _fail(str(e))
    for b in report.businesses:
        state = "ok" if b["first_bad_seq"] is None else f"broken at seq {b['first_bad_seq']}"
        agrees = "agrees" if b["agrees_with_verify_chain"] else "DISAGREES"
        typer.echo(f"{b['business_id']}: {b['events_checked']} events, chain {state}, "
                   f"{agrees} with verify_chain(), head {b['head']}")
        if b.get("drift_checked") and b.get("drift"):
            d = b["drift"]
            skipped = f" (skipped: {', '.join(d['skipped_rules'])})" if d["skipped_rules"] else ""
            typer.echo(f"  drift: {d['classifications']} classifications, "
                       f"{d['derived_links']} derived links, "
                       f"{sum(d['flags'].values())} flags compared{skipped}")
    for p in report.problems:
        where = f" seq {p['seq']}" if p["seq"] is not None else ""
        typer.echo(f"  {p['business_id']}{where}: {p['rule']}: {p['detail']}")
    typer.echo("ok" if report.ok else f"{len(report.problems)} problem(s)")
    if not report.ok:
        raise typer.Exit(1)


def _echo_plan(p) -> None:
    """The event a tamper run edits and the head an auditor would have noted (TamperPlan or TamperReport)."""
    typer.echo(f"{p.business_id} seq {p.seq}, event {p.event_id}")
    for key in sorted(set(p.before_payload) | set(p.after_payload)):
        old, new = p.before_payload.get(key), p.after_payload.get(key)
        if old != new:
            typer.echo(f"  {key}: {json.dumps(old, ensure_ascii=False)}")
            typer.echo(f"  {' ' * len(key)}→ {json.dumps(new, ensure_ascii=False)}")
    typer.echo(f"  cited head: {p.cited_head[:12]}  (the head an auditor noted before any change)")


def _python_findings(problems: list[dict]) -> str:
    """Python's problems by rule: "hash at seq 14", "pinned_head (2)", "cited_head"."""
    by_rule: dict[str, list[int | None]] = {}
    for p in problems:
        by_rule.setdefault(p["rule"], []).append(p["seq"])
    parts = []
    for rule, seqs in by_rule.items():
        at = sorted(s for s in seqs if s is not None)
        if at:
            parts.append(f"{rule} at seq {', '.join(map(str, at))}")
        else:
            parts.append(rule if len(seqs) == 1 else f"{rule} ({len(seqs)})")
    return "; ".join(parts)


def _echo_check(c, seq: int) -> None:
    ok = typer.style("ok", fg="green")
    typer.echo("")
    typer.secho(c.step, bold=True)
    typer.echo(f"  head          {c.head[:12] if c.head else '-'}")
    typer.echo("  verify_chain  " + (ok if c.chain_ok else typer.style(
        f"broken at seq {c.first_bad_seq}", fg="red")))
    missing = ", ".join(f"{n} {source}" for source, n in c.missing_heads.items() if n)
    if not c.heads_ok:
        heads = typer.style("false", fg="red") + (f" (missing: {missing})" if missing else "")
    elif c.step == "re-chained":
        heads = (f"true (no flag, link or review pinned a head at or after seq {seq}; "
                 "only the cited head catches this)")
    else:
        heads = "true"
    typer.echo(f"  heads_ok      {heads}")
    found = _python_findings(c.python_problems)
    typer.echo("  canopy verify " + (typer.style(found, fg="red") if found else ok))


@app.command(help=COMMANDS["tamper"])
def tamper(
    business: Annotated[str, typer.Argument(help="the business id, e.g. harbour")],
    seq: Annotated[int | None, typer.Option(
        "--seq", min=1, help="the event to edit (default: the latest money event)")] = None,
    db_url: Annotated[str | None, typer.Option(
        "--db-url", metavar="URL",
        help="a local Postgres URL (default: $SUPABASE_DB_URL, else the local stack)")] = None,
    yes: Annotated[bool, typer.Option(
        "--yes", help="actually write; without it, print the plan and write nothing")] = False,
) -> None:
    from canopy import tamper as t

    url = db_url or os.environ.get("SUPABASE_DB_URL") or t.LOCAL_DB_URL
    try:
        if not t.is_local(url):
            raise ValueError("canopy tamper only runs against a local stack")
        result = (t.run_demo if yes else t.plan_demo)(business, seq=seq, db_url=url)
    except ValueError as e:
        typer.echo(str(e), err=True)
        raise typer.Exit(2)
    except LookupError as e:
        _fail(str(e))

    _echo_plan(result)
    if not yes:
        typer.echo("dry run: nothing written; add --yes to tamper with the local stack")
        return

    for c in result.checks:
        _echo_check(c, result.seq)
        if c.step == "re-chained":
            typer.echo("  check it yourself:")
            typer.echo(f"    canopy verify --business {result.business_id} --head {result.cited_head}")
    typer.echo("")
    if result.failures:
        typer.secho(f"{len(result.failures)} failure(s): a check did not catch what it should", fg="red", bold=True)
        for f in result.failures:
            typer.echo(f"  - {f}")
    else:
        typer.secho("as expected", fg="green", bold=True)
    if any(c.step != "before" for c in result.checks):
        typer.echo("The log is now rewritten. Restore it with `supabase db reset`.")
    else:
        typer.echo("Stopped before the edit: nothing written.")
    if result.failures:
        raise typer.Exit(1)


def _placeholder(name: str) -> None:
    def command(ctx: typer.Context) -> None:
        _fail(f"canopy {name}: not implemented yet ({COMMANDS[name]})")

    app.command(name=name, help=COMMANDS[name],
                context_settings={"allow_extra_args": True, "ignore_unknown_options": True}
                )(command)


for _name in PLACEHOLDERS:
    _placeholder(_name)


def main() -> None:
    app()


if __name__ == "__main__":
    main()
