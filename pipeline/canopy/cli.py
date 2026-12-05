"""Command line: canopy sim | convert | ingest | classify | link | flag | verify."""

import argparse

COMMANDS = {
    "sim": "run the scripted Harbour Café week and ingest it (Phase 1)",
    "convert": "convert a source's traces to spans (Phase 1)",
    "ingest": "load spans into the event log (Phase 1)",
    "classify": "assign actions and commitments (Phase 2)",
    "link": "write derived and judged links (Phases 2-3)",
    "flag": "run the flag rules (Phase 2)",
    "verify": "re-walk the hash chain in Python and check pinned and cited heads",
}


def run_verify(args: argparse.Namespace) -> int:
    from canopy.verify import verify

    report = verify(args.business, args.head)
    for b in report.businesses:
        state = "ok" if b["first_bad_seq"] is None else f"broken at seq {b['first_bad_seq']}"
        agrees = "agrees" if b["agrees_with_verify_chain"] else "DISAGREES"
        print(f"{b['business_id']}: {b['events_checked']} events, chain {state}, "
              f"{agrees} with verify_chain(), head {b['head']}")
    for p in report.problems:
        where = f" seq {p['seq']}" if p["seq"] is not None else ""
        print(f"  {p['business_id']}{where}: {p['rule']}: {p['detail']}")
    print("ok" if report.ok else f"{len(report.problems)} problem(s)")
    return 0 if report.ok else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="canopy", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in COMMANDS.items():
        p = sub.add_parser(name, help=help_text)
        if name == "verify":
            p.add_argument("--business", help="only this business id")
            p.add_argument("--head", action="append", default=[], metavar="HASH",
                           help="a head cited outside the database; it must still be in the chain")
    args = parser.parse_args(argv)
    if args.command == "verify":
        return run_verify(args)
    parser.exit(1, f"canopy {args.command}: not implemented yet ({COMMANDS[args.command]})\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
