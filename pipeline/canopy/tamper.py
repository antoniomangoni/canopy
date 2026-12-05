"""The tamper demo: edit one recorded event behind the database's back, then
re-chain the log the way a careful forger would, and report after each step
which check catches it (docs/specs/B11-tamper.md).

Only ever against a local stack: the URL's host must be localhost, 127.0.0.1
or ::1, checked before any connection is made. Writes go straight to `events`
over Postgres as the table owner, because disabling the append-only guard needs
it. Each write is one transaction, so a failure rolls back and the guard is
never left off. `supabase db reset` restores the seed.
"""

from __future__ import annotations

import copy
import json
import os
import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
from urllib.parse import parse_qs, urlsplit
from uuid import UUID

from .verify import EVENT_COLUMNS, check_chain, check_heads

LOCAL_DB_URL = "postgresql://postgres:postgres@127.0.0.1:54322/postgres"
LOCAL_HOSTS = {"localhost", "127.0.0.1", "::1"}
REFUSED = "canopy tamper only runs against a local stack"


def is_local(db_url: str) -> bool:
    """True if the Postgres URL can only reach this machine: its one host is
    localhost, 127.0.0.1 or ::1, and its query names no other host."""
    try:
        parts = urlsplit(db_url)
        host = parts.hostname
    except ValueError:
        return False
    if parts.scheme not in ("postgres", "postgresql") or host not in LOCAL_HOSTS:
        return False
    query = parse_qs(parts.query)
    overrides = [h for key in ("host", "hostaddr") for v in query.get(key, []) for h in v.split(",")]
    return all(h.strip().lower() in LOCAL_HOSTS for h in overrides)


# The edit ---------------------------------------------------------------------

AMOUNT_KEYS = ("amount_eur", "amount")
CENT = Decimal("0.01")


def _is_number(v) -> bool:
    return isinstance(v, (int, float, Decimal)) and not isinstance(v, bool)


NUMBER = re.compile(r"(?<![\d.])\d+(?:\.\d+)?(?![\d]|\.\d)")


def plan_edit(payload: dict) -> dict:
    """The tampered payload. A numeric amount_eur (else amount) is divided by 10,
    rounded to cents, and the same number in the summary changes with it (€310
    becomes €31). Without one, " (edited)" is appended to the summary."""
    after = copy.deepcopy(payload)
    key = next((k for k in AMOUNT_KEYS if _is_number(payload.get(k))), None)
    if key is None:
        after["summary"] = f"{payload.get('summary', '')} (edited)"
        return after

    old = Decimal(repr(payload[key])) if isinstance(payload[key], float) else Decimal(payload[key])
    new = (old / 10).quantize(CENT, rounding=ROUND_HALF_UP)
    whole = new == new.to_integral_value()
    after[key] = int(new) if whole else float(new)

    summary = payload.get("summary")
    if isinstance(summary, str):
        # the same number however it is written (310, 310.00), and no other
        new_text = format(new.normalize() if whole else new, "f")
        after["summary"] = NUMBER.sub(
            lambda m: new_text if Decimal(m.group()) == old else m.group(), summary)
    return after


# The checks -------------------------------------------------------------------

CHAIN_RULES = {"seq", "prev_hash", "hash"}


@dataclass(frozen=True)
class ChainCheck:
    step: str                      # "before", "edited", "re-chained"
    head: str | None               # the business's head after this step
    chain_ok: bool                 # verify_chain()
    first_bad_seq: int | None
    heads_ok: bool                 # v_chain_status.heads_ok
    missing_heads: dict[str, int]  # missing_heads() counted by source: flags, links, reviews
    python_problems: list[dict]    # check_chain + check_heads with the cited head


def expectations(checks: list[ChainCheck], seq: int) -> list[str]:
    """What did not go as the demo expects, one line each; empty when it all did.

    before: verify_chain() ok, heads_ok, Python finds nothing. edited: verify_chain()
    fails first at `seq`, heads_ok still true, Python finds a chain problem at
    `seq`. re-chained: verify_chain() and Python's walk ok, and Python reports the
    cited head missing. Whether heads_ok is false after the re-chain depends on
    whether anything pinned a head at or after `seq`, so it is not an expectation.
    """
    by_step = {c.step: c for c in checks}

    before = by_step.get("before")
    if before is None:
        return ["before: the log was not checked"]
    failures = _not_clean(before)
    if failures:
        return failures

    edited = by_step.get("edited")
    if edited is None:
        return ["edited: the edit step did not run"]
    if edited.chain_ok:
        failures.append("edited: verify_chain() did not catch the edit")
    elif edited.first_bad_seq != seq:
        failures.append(f"edited: verify_chain() reports seq {edited.first_bad_seq}, "
                        f"not the edited seq {seq}")
    if not edited.heads_ok:
        failures.append("edited: heads_ok is false, but no hash changed "
                        f"({_counts(edited.missing_heads)})")
    if not any(p["rule"] in CHAIN_RULES and p["seq"] == seq for p in edited.python_problems):
        failures.append(f"edited: Python reports no chain problem at seq {seq}")

    rechained = by_step.get("re-chained")
    if rechained is None:
        return failures + ["re-chained: the re-chain step did not run"]
    if not rechained.chain_ok:
        failures.append(f"re-chained: verify_chain() still fails at seq {rechained.first_bad_seq}")
    chain = [p for p in rechained.python_problems if p["rule"] in CHAIN_RULES]
    if chain:
        failures.append("re-chained: Python's chain walk still finds problems: " + _rules(chain))
    if not any(p["rule"] == "cited_head" for p in rechained.python_problems):
        failures.append("re-chained: Python did not report the cited head missing")
    return failures


def _not_clean(before: ChainCheck) -> list[str]:
    failures: list[str] = []
    if not before.chain_ok:
        failures.append(f"before: the log is already broken (verify_chain() fails at seq "
                        f"{before.first_bad_seq})")
    if not before.heads_ok:
        failures.append("before: the log has already lost pinned heads "
                        f"({_counts(before.missing_heads)})")
    if before.python_problems:
        failures.append("before: Python finds problems: " + _rules(before.python_problems))
    return failures


def _counts(missing: dict[str, int]) -> str:
    return ", ".join(f"{n} {source}" for source, n in missing.items() if n) or "none"


def _rules(problems: list[dict]) -> str:
    return ", ".join(f"{p['rule']} at seq {p['seq']}" if p["seq"] is not None else p["rule"]
                     for p in problems)


# Reading over Postgres --------------------------------------------------------

# verify.EVENT_COLUMNS, written for PostgREST, as plain SQL: payload comes back as
# Postgres's own text for it, so numbers keep their written scale for the hash.
EVENT_SELECT = ", ".join(
    "payload::text as payload_text" if c.startswith("payload_text") else c
    for c in EVENT_COLUMNS.split(",")
)
PINNED_SOURCES = ("flags", "links", "reviews")


def _rows(conn, sql: str, params: tuple = ()) -> list[dict]:
    from psycopg.rows import dict_row

    with conn.cursor(row_factory=dict_row) as cur:
        cur.execute(sql, params)
        return cur.fetchall()


def _run(conn, sql: str, params: tuple = ()) -> None:
    with conn.cursor() as cur:
        cur.execute(sql, params)


def _one(conn, sql: str, params: tuple = ()) -> dict | None:
    rows = _rows(conn, sql, params)
    return rows[0] if rows else None


def _rest_shape(row: dict) -> dict:
    """A psycopg row in the shape verify.fetch_events gives: ids as text. ts and
    recorded_at stay datetimes, which verify.utc_text takes as they are."""
    return {k: str(v) if isinstance(v, UUID) else v for k, v in row.items()}


def fetch_events(conn, business_id: str) -> list[dict]:
    """The business's events in seq order, ready for verify.check_chain."""
    rows = _rows(conn, f"select {EVENT_SELECT} from events where business_id = %s order by seq",
                 (business_id,))
    return [_rest_shape(r) for r in rows]


def fetch_pinned(conn, business_id: str) -> list[dict]:
    """Heads pinned by flags, links and reviews, as verify.fetch_pinned gives them."""
    pinned = []
    for table in PINNED_SOURCES:
        rows = _rows(conn, f"select id::text as row_id, head_hash from {table} "
                           "where business_id = %s order by id", (business_id,))
        pinned += [{"source": table, "row_id": r["row_id"], "head_hash": r["head_hash"]}
                   for r in rows]
    return pinned


# The demo ---------------------------------------------------------------------

GUARD = "events_no_update_delete"


@dataclass(frozen=True)
class TamperPlan:                  # what --yes would do; reading only
    business_id: str
    seq: int
    event_id: str
    before_payload: dict
    after_payload: dict
    cited_head: str


@dataclass(frozen=True)
class TamperReport:
    business_id: str
    seq: int
    event_id: str
    before_payload: dict
    after_payload: dict
    cited_head: str                # the head before any change, as an auditor would have noted it
    checks: list[ChainCheck]       # before, edited, re-chained
    failures: list[str]            # expectations not met; empty when the demo went as it should


def pick_seq(conn, business_id: str) -> int:
    """The business's latest money event, else its last event."""
    _require_business(conn, business_id)
    row = _one(conn, "select coalesce(max(seq) filter (where kind = 'money'), max(seq)) as seq "
                     "from events where business_id = %s", (business_id,))
    if row is None or row["seq"] is None:
        raise LookupError(f"{business_id}: nothing to tamper with")
    return int(row["seq"])


def check(conn, business_id: str, cited_head: str | None, step: str) -> ChainCheck:
    """The database's checks and Python's, as they stand now."""
    head = _one(conn, "select canopy_head(%s) as head", (business_id,))
    chain = _one(conn, "select ok, first_bad_seq from verify_chain(%s)", (business_id,)) \
        or {"ok": True, "first_bad_seq": None}
    status = _one(conn, "select heads_ok from v_chain_status where business_id = %s",
                  (business_id,))
    missing = dict.fromkeys(PINNED_SOURCES, 0)
    for r in _rows(conn, "select source, count(*) as n from missing_heads(%s) group by source",
                   (business_id,)):
        missing[r["source"]] = int(r["n"])

    problems, hashes = check_chain(business_id, fetch_events(conn, business_id))
    problems += check_heads(business_id, hashes, fetch_pinned(conn, business_id),
                            [cited_head] if cited_head else [])
    return ChainCheck(
        step=step,
        head=head["head"] if head else None,
        chain_ok=bool(chain["ok"]),
        first_bad_seq=None if chain["first_bad_seq"] is None else int(chain["first_bad_seq"]),
        heads_ok=bool(status["heads_ok"]) if status else True,
        missing_heads=missing,
        python_problems=problems,
    )


def plan_demo(business_id: str, *, seq: int | None = None, db_url: str | None = None,
              conn=None) -> TamperPlan:
    """What run_demo would do. Reads only."""
    with _connection(db_url, conn) as c:
        return _plan(c, business_id, seq)


def run_demo(business_id: str, *, seq: int | None = None, db_url: str | None = None,
             conn=None) -> TamperReport:
    """Check, edit one event's payload, check, re-chain from it to the end, check.
    Stops after the first check, writing nothing, if the log is not clean then.

    A connection passed in must be in autocommit mode, so each step commits on
    its own (in a transaction already open, psycopg would only make savepoints).
    """
    with _connection(db_url, conn) as c:
        plan = _plan(c, business_id, seq)
        checks = [check(c, business_id, plan.cited_head, "before")]
        failures = _not_clean(checks[0])
        if not failures:
            _edit(c, business_id, plan.seq, plan.after_payload)
            checks.append(check(c, business_id, plan.cited_head, "edited"))
            _rechain(c, business_id, plan.seq)
            checks.append(check(c, business_id, plan.cited_head, "re-chained"))
            failures = expectations(checks, plan.seq)
        return TamperReport(
            business_id=plan.business_id, seq=plan.seq, event_id=plan.event_id,
            before_payload=plan.before_payload, after_payload=plan.after_payload,
            cited_head=plan.cited_head, checks=checks, failures=failures,
        )


def _require_business(conn, business_id: str) -> None:
    if _one(conn, "select id from businesses where id = %s", (business_id,)) is None:
        raise LookupError(f"unknown business: {business_id}")


def _plan(conn, business_id: str, seq: int | None) -> TamperPlan:
    if seq is None:
        seq = pick_seq(conn, business_id)
    else:
        _require_business(conn, business_id)
    event = _one(conn, "select id, payload::text as payload_text from events "
                       "where business_id = %s and seq = %s", (business_id, seq))
    if event is None:
        raise LookupError(f"{business_id}: no event {seq}")
    before = json.loads(event["payload_text"])
    head = _one(conn, "select canopy_head(%s) as head", (business_id,))
    return TamperPlan(business_id=business_id, seq=seq, event_id=str(event["id"]),
                      before_payload=before, after_payload=plan_edit(before),
                      cited_head=head["head"])


def _edit(conn, business_id: str, seq: int, payload: dict) -> None:
    """Set one event's payload behind the guard; hash and prev_hash stay as they were.
    ALTER TABLE is transactional, so a failure rolls the guard back on too."""
    from psycopg.types.json import Jsonb

    with conn.transaction():
        _run(conn, f"alter table events disable trigger {GUARD}")
        _run(conn, "update events set payload = %s where business_id = %s and seq = %s",
             (Jsonb(payload), business_id, seq))
        _run(conn, f"alter table events enable trigger {GUARD}")


def _rechain(conn, business_id: str, seq: int) -> None:
    """Recompute prev_hash and hash for every event from `seq` to the end, in order,
    with canopy_event_hash(), as a careful forger would."""
    with conn.transaction():
        _run(conn, f"alter table events disable trigger {GUARD}")
        for r in _rows(conn, "select seq from events where business_id = %s and seq >= %s "
                             "order by seq", (business_id, seq)):
            s = r["seq"]
            _run(conn, "update events set prev_hash = (select p.hash from events p "
                       "where p.business_id = %s and p.seq = %s) "
                       "where business_id = %s and seq = %s", (business_id, s - 1, business_id, s))
            _run(conn, "update events e set hash = canopy_event_hash(e) "
                       "where e.business_id = %s and e.seq = %s", (business_id, s))
        _run(conn, f"alter table events enable trigger {GUARD}")


class _connection:
    """The connection given, or a new autocommit one to a local database, closed after.
    The URL is checked before any connection is attempted."""

    def __init__(self, db_url: str | None, conn):
        url = db_url or os.environ.get("SUPABASE_DB_URL") or LOCAL_DB_URL
        if (conn is None or db_url) and not is_local(url):
            raise ValueError(REFUSED)
        self.url, self.given, self.conn = url, conn, conn

    def __enter__(self):
        if self.conn is None:
            import psycopg

            self.conn = psycopg.connect(self.url, autocommit=True)
        return self.conn

    def __exit__(self, *exc):
        if self.given is None:
            self.conn.close()
        return False
