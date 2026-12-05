"""canopy tamper against the local stack (docs/specs/B11-tamper.md).

Skipped unless SUPABASE_DB_URL is set and points at a local database. It rewrites
harbour's log, so it needs a freshly reset seed (`supabase db reset`) and leaves
the log rewritten: reset again afterwards.
"""

import os

import pytest

from canopy import tamper as T

DB_URL = os.environ.get("SUPABASE_DB_URL", "")

pytestmark = pytest.mark.skipif(
    not (DB_URL and T.is_local(DB_URL)),
    reason="needs a local stack, freshly reset (SUPABASE_DB_URL on localhost)",
)


def test_run_demo_on_the_seed_goes_as_the_spec_says():
    report = T.run_demo("harbour", db_url=DB_URL)

    assert report.seq == 14
    assert report.before_payload["amount_eur"] == 310
    assert report.after_payload["amount_eur"] == 31
    assert "€31 " in report.after_payload["summary"]

    before, edited, rechained = report.checks
    assert before.chain_ok and before.heads_ok and before.python_problems == []
    assert before.head == report.cited_head

    assert not edited.chain_ok and edited.first_bad_seq == 14
    assert edited.heads_ok
    assert edited.head == report.cited_head  # no hash changed

    assert rechained.chain_ok and rechained.first_bad_seq is None
    assert not rechained.heads_ok
    assert rechained.missing_heads["flags"] == 2  # as the pgTAP test asserts
    assert rechained.head != report.cited_head
    assert any(p["rule"] == "cited_head" for p in rechained.python_problems)

    assert report.failures == []
