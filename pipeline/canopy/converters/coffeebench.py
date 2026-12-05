"""CoffeeBench trajectories (SakanaAI/coffeebench-trajectories) -> spans. Phase 1.

The free text in the release is obfuscated (gzip, XOR, base64) and carries a
training canary; see docs/track-2-demo-data.md, "Data-use cautions".
"""

from collections.abc import Iterator
from pathlib import Path

from canopy.spans import Business, Span


def convert(run_dir: Path) -> tuple[Business, Iterator[Span]]:
    """The business of one CoffeeBench run, and its spans in order."""
    raise NotImplementedError("Phase 1")
