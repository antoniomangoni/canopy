"""Command line: canopy convert | ingest | classify | link | flag | verify.

The specs are docs/specs/B4-cli.md and the Phase 2 command specs (e.g.
docs/specs/B6-derived-links.md). Commands import what they need when they run,
so `canopy --help` is quick and each command delegates its reads and writes to
its own module.
"""

import importlib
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
    "verify": "re-walk the hash chain in Python and check pinned and cited heads",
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
                                        help="also write LLM-judged links (Phase 3)")] = False,
) -> None:
    from canopy import links

    if judge:
        try:
            links.judge_links(business)
        except NotImplementedError:
            _fail("canopy link --judge: not implemented yet (Phase 3)")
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
) -> None:
    from canopy.verify import verify as run_verify

    try:
        report = run_verify(business, head or ())
    except RuntimeError as e:  # SUPABASE_URL or a key missing
        _fail(str(e))
    for b in report.businesses:
        state = "ok" if b["first_bad_seq"] is None else f"broken at seq {b['first_bad_seq']}"
        agrees = "agrees" if b["agrees_with_verify_chain"] else "DISAGREES"
        typer.echo(f"{b['business_id']}: {b['events_checked']} events, chain {state}, "
                   f"{agrees} with verify_chain(), head {b['head']}")
    for p in report.problems:
        where = f" seq {p['seq']}" if p["seq"] is not None else ""
        typer.echo(f"  {p['business_id']}{where}: {p['rule']}: {p['detail']}")
    typer.echo("ok" if report.ok else f"{len(report.problems)} problem(s)")
    if not report.ok:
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
