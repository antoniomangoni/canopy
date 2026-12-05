"""Agent Town Economy runs -> spans. Stretch: the input-provenance case."""

from collections.abc import Iterator
from pathlib import Path

from canopy.spans import Business, Span


def convert(run_dir: Path) -> tuple[Business, Iterator[Span]]:
    """The business of one Agent Town run, and its spans in order."""
    raise NotImplementedError("Stretch")
