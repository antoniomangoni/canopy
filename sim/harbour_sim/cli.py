"""harbour-sim: play the scripted week and load it into Canopy, as a real harness would.

This is the only module of the simulator that imports more of Canopy than its
span model: it hands the week to `canopy.ingest`, which writes the event log.
"""

import argparse
from collections import Counter

from canopy.spans import KIND

from harbour_sim import run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="harbour-sim", description=__doc__)
    parser.add_argument("--dry-run", action="store_true",
                        help="play the week and report it, without ingesting")
    args = parser.parse_args(argv)

    business, spans = run()
    kinds = Counter(s.attributes[KIND] for s in spans)
    print(f"{business.id}: {len(spans)} spans, "
          + ", ".join(f"{k} {n}" for k, n in sorted(kinds.items())))
    if args.dry_run:
        return 0

    from canopy.ingest import ingest

    try:
        result = ingest(business, spans)
    except RuntimeError as e:  # SUPABASE_URL or SUPABASE_SERVICE_KEY missing
        print(e)
        return 1
    print(f"{business.id}: sent {result.sent}, inserted {result.inserted}, "
          f"skipped {result.skipped}, late {result.late}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
