"""The Python re-walk of the hash chain, and the rendering it rests on.

tests/fixtures/seed_events.json is a snapshot of the seed's event rows taken from
the local database after `supabase db reset` (via canopy.verify.fetch_events).
Its hashes were computed by Postgres; nothing here regenerates them.

Tests marked `db` talk to a running Supabase and are skipped unless SUPABASE_URL
and SUPABASE_SERVICE_KEY are set.
"""

import copy
import json
import os
import random
from decimal import Decimal
from pathlib import Path

import pytest

from canopy.verify import (
    check_chain, check_heads, event_hash, jsonb_text, parse_jsonb, utc_text,
)

SEED = json.loads((Path(__file__).parent / "fixtures/seed_events.json").read_text())

db = pytest.mark.skipif(
    not (os.environ.get("SUPABASE_URL") and os.environ.get("SUPABASE_SERVICE_KEY")),
    reason="needs a running Supabase (SUPABASE_URL, SUPABASE_SERVICE_KEY)",
)


def rechain(rows):
    """Recompute prev_hash and hash from the first row on, as a forger with write access would."""
    prev = None
    for row in rows:
        row["prev_hash"] = prev
        row["hash"] = prev = event_hash(row)
    return rows


# Rendering

def test_object_keys_are_ordered_by_length_then_bytes():
    assert jsonb_text({"bb": 1, "a": 2, "ab": 3}) == '{"a": 2, "ab": 3, "bb": 1}'


def test_key_length_counts_bytes_not_characters():
    # "é" is two bytes in UTF-8, so it sorts after the one-byte "z".
    assert jsonb_text({"é": 1, "z": 2}) == '{"z": 2, "é": 1}'


def test_containers_use_postgres_separators():
    assert jsonb_text({"a": [1, None, True], "b": {}, "c": []}) == '{"a": [1, null, true], "b": {}, "c": []}'


def test_numbers_keep_their_written_scale_and_never_use_an_exponent():
    assert jsonb_text(Decimal("1.50")) == "1.50"
    assert jsonb_text(1e-7) == "0.0000001"
    assert jsonb_text(1e22) == "10000000000000000000000"
    assert jsonb_text(Decimal("-0.0")) == "0.0"


def test_strings_escape_as_postgres_does():
    assert jsonb_text('a"b\\c\n\x01é€') == '"a\\"b\\\\c\\n\\u0001é€"'


def test_timestamps_are_written_in_utc_with_microseconds():
    assert utc_text("2026-11-02T09:00:00+01:00") == "2026-11-02T08:00:00.000000Z"
    assert utc_text("2026-12-04T23:35:22.09683+00:00") == "2026-12-04T23:35:22.096830Z"


# The chain

def test_every_seed_hash_postgres_wrote_is_reproduced_in_python():
    problems, hashes = check_chain("harbour", SEED)
    assert problems == []
    assert hashes == [r["hash"] for r in SEED]


def test_a_changed_payload_is_reported_at_its_seq_and_the_next_link():
    rows = copy.deepcopy(SEED)
    rows[13]["payload_text"] = rows[13]["payload_text"].replace("310", "31")
    problems, _ = check_chain("harbour", rows)
    assert [(p["seq"], p["rule"]) for p in problems] == [(14, "hash")]


def test_a_dropped_event_breaks_the_numbering_and_the_link():
    rows = copy.deepcopy(SEED)
    del rows[9]
    problems, _ = check_chain("harbour", rows)
    assert {(p["seq"], p["rule"]) for p in problems} >= {(11, "seq"), (11, "prev_hash")}


def test_a_pipe_in_a_field_no_longer_collides_with_a_field_shift():
    a = dict(SEED[0], to_agent_id="a|b", to_party_id="c")
    b = dict(SEED[0], to_agent_id="a", to_party_id="b|c")
    assert event_hash(a) != event_hash(b)


def test_null_and_empty_string_hash_differently():
    assert event_hash(dict(SEED[0], model=None)) != event_hash(dict(SEED[0], model=""))


def test_a_rechained_log_passes_the_walk_but_loses_its_pinned_heads():
    head_at_flag_time = SEED[-1]["hash"]
    rows = copy.deepcopy(SEED)
    rows[13]["payload_text"] = rows[13]["payload_text"].replace("310", "31")
    problems, hashes = check_chain("harbour", rechain(rows))
    assert problems == []
    pinned = [{"source": "flags", "row_id": "f1", "head_hash": head_at_flag_time}]
    assert [p["rule"] for p in check_heads("harbour", hashes, pinned)] == ["pinned_head"]


def test_every_head_a_growing_log_has_had_stays_valid():
    _, hashes = check_chain("harbour", SEED)
    assert check_heads("harbour", hashes, [], cited=[r["hash"] for r in SEED]) == []


# Against the database

@pytest.fixture(scope="module")
def client():
    from canopy.verify import client_from_env

    return client_from_env()


def _random_value(rng: random.Random, depth: int = 0):
    leaves = [
        lambda: None, lambda: rng.random() < 0.5,
        lambda: rng.randint(-10**20, 10**20),
        lambda: rng.uniform(-1e6, 1e6) * 10 ** rng.randint(-12, 12),
        lambda: "".join(rng.choice('ab"\\\n\t\x01\x1fé€😀|/ ') for _ in range(rng.randint(0, 8))),
    ]
    if depth < 3 and rng.random() < 0.4:
        if rng.random() < 0.5:
            return [_random_value(rng, depth + 1) for _ in range(rng.randint(0, 4))]
        keys = ["".join(rng.choice("abé_") for _ in range(rng.randint(0, 5))) for _ in range(rng.randint(0, 5))]
        return {k: _random_value(rng, depth + 1) for k in keys}
    return rng.choice(leaves)()


@db
def test_random_payloads_render_as_postgres_renders_them(client):
    rng = random.Random(20261205)
    for _ in range(300):
        value = {"summary": "x", "v": _random_value(rng)}  # a payload is always an object
        pg = client.rpc("canopy_jsonb_text", {"j": value}).execute().data
        assert jsonb_text(value) == pg, value
        assert jsonb_text(parse_jsonb(pg)) == pg


@db
def test_the_local_record_verifies_and_agrees_with_verify_chain(client):
    from canopy.verify import verify

    # Chain only: other DB tests leave businesses with partly built derived tables.
    report = verify(client=client, drift=False)
    assert report.ok, report.problems
    assert all(b["agrees_with_verify_chain"] for b in report.businesses)


@db
def test_the_seed_has_no_drift(client):
    from canopy.verify import verify

    report = verify("harbour", client=client)
    assert report.ok, report.problems
    assert report.businesses[0]["drift_checked"] is True
