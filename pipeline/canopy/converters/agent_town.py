"""Agent Town Economy runs -> spans. Stretch: the input-provenance case."""

from collections.abc import Iterator
from pathlib import Path

from canopy.spans import Span


def convert(run_dir: Path) -> Iterator[Span]:
    """Yield the spans of one Agent Town run, in order."""
    raise NotImplementedError("Stretch")
