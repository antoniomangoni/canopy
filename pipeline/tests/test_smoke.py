"""Smoke tests: every module imports, and the span model's values match the schema."""

import importlib
import re
from datetime import datetime, timezone
from pathlib import Path

import pytest

from canopy import spans

MODULES = [
    "canopy.cli", "canopy.spans", "canopy.ingest", "canopy.ontology", "canopy.rules",
    "canopy.rules.generic", "canopy.links", "canopy.verify",
    "canopy.converters.coffeebench", "canopy.converters.agent_town",
    "canopy.flags.unsourced",
]
MIGRATION = Path(__file__).parents[2] / "supabase/migrations/20261205000001_event_log.sql"


@pytest.mark.parametrize("name", MODULES)
def test_imports(name):
    importlib.import_module(name)


def _check_values(table: str, column: str) -> set[str]:
    sql = MIGRATION.read_text()
    sql = sql[sql.index(f"create table {table}"):]
    block = re.search(rf"\b{column}\s+text[^;]*?check \({column} in\s*\((.*?)\)\)", sql, re.S)
    assert block, f"no CHECK list for {column}"
    return set(re.findall(r"'(\w+)'", block.group(1)))


def test_kinds_match_schema():
    assert set(spans.KINDS) == _check_values("events", "kind")


def test_party_kinds_match_schema():
    assert set(spans.PARTY_KINDS) == _check_values("parties", "kind")


def _latest_actions() -> set[str]:
    """The action list from the latest migration that redefines it, else from the first."""
    for path in sorted(MIGRATION.parent.glob("*.sql"), reverse=True):
        m = re.search(r"classifications_action_check check \(action in\s*\((.*?)\)\)",
                      path.read_text(), re.S)
        if m:
            return set(re.findall(r"'(\w+)'", m.group(1)))
    return _check_values("classifications", "action")


def test_actions_match_schema():
    assert set(spans.ACTIONS) == _latest_actions()


def test_span_input():
    s = spans.Span(
        trace_id="t", span_id="s", name="order", start_time=datetime.now(timezone.utc),
        attributes={spans.KIND: "input", spans.AGENT_ID: "pip", spans.ORIGIN: "lee"},
    )
    assert s.is_input and s.agent_id == "pip"


def test_cli_lists_commands():
    from typer.testing import CliRunner

    from canopy import cli

    result = CliRunner().invoke(cli.app, ["--help"])
    assert result.exit_code == 0
    assert all(c in result.stdout for c in cli.COMMANDS)
    assert "sim" not in result.stdout.split()
