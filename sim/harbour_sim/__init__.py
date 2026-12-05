"""Harbour Café, a scripted agent-run café that feeds Canopy (docs/specs/B14-simulator.md).

`run()` plays the week and returns the business and its spans, in memory. It
never touches the database; `harbour-sim` (cli.py) hands the result to ingest.
"""

from canopy.spans import Span

from harbour_sim.scenario import play
from harbour_sim.world import SimBusiness, World


def run() -> tuple[SimBusiness, list[Span]]:
    world = World()
    play(world)
    return world.business, world.spans
