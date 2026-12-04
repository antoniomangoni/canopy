"""Command line: canopy convert | ingest | classify | link | flag | verify."""

import argparse

COMMANDS = {
    "convert": "convert a source's traces to spans (Phase 1)",
    "ingest": "load spans into the event log (Phase 1)",
    "classify": "assign actions and commitments (Phase 2)",
    "link": "write derived and judged links (Phases 2-3)",
    "flag": "run the flag rules (Phase 2)",
    "verify": "check the hash chain (Phase 3)",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="canopy", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    for name, help_text in COMMANDS.items():
        sub.add_parser(name, help=help_text)
    args = parser.parse_args(argv)
    parser.exit(1, f"canopy {args.command}: not implemented yet ({COMMANDS[args.command]})\n")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
