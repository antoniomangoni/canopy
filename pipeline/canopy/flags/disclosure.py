"""Flag 3: disclosure.

Confidential information an agent read, appearing in a message that someone
other than the person it concerns can read, such as a salary posted in a shared
staff channel (GLOSSARY.md). The spec is docs/specs/B8-flags.md.

find() is pure and is reused by the drift check (B9); run() writes the flags.
"""

from __future__ import annotations

import csv
import io
import json
import re
from collections.abc import Iterable
from dataclasses import dataclass

from canopy.flags.store import FlagResult, FlagSpec, load_events, load_parties, replace_flags

RULE = "disclosure"
TOKEN = re.compile(r"\d+(?:[.,]\d+)*")
SUFFIX = re.compile(r"\s*[(\[][^()\[\]]*[)\]]\s*$")
MIN_DIGITS = 2


@dataclass(frozen=True)
class _Fact:
    """One confidential value: whose it is, what it is, and where it was read."""
    subject: str            # as written in the file, bracketed suffix removed
    party: str | None       # the party it concerns, or None if unknown
    label: str              # the column header, or "figure"
    value: str              # the cell, exactly as written
    path: str
    read_id: str


def _payload(row: dict) -> dict:
    payload = row.get("payload")
    if payload is None and isinstance(row.get("payload_text"), str):
        payload = json.loads(row["payload_text"])
    return payload if isinstance(payload, dict) else {}


def _numeric(cell: str) -> bool:
    return TOKEN.fullmatch(cell) is not None


def _subject_key(text: str) -> str:
    return SUFFIX.sub("", text).strip().casefold()


def _facts(row: dict, payload: dict, party_of: dict[str, str]) -> list[_Fact]:
    result = payload.get("result")
    if not isinstance(result, str):
        return []
    rows = [[c.strip() for c in r] for r in csv.reader(io.StringIO(result)) if r]
    if not rows:
        return []
    header: list[str] = []
    if not any(_numeric(c) for c in rows[0][1:]):
        header, rows = rows[0], rows[1:]
    path = str(payload.get("path") or "a confidential file")
    out = []
    for r in rows:
        subject = SUFFIX.sub("", r[0]).strip()
        party = party_of.get(_subject_key(r[0]))
        for i, cell in enumerate(r[1:], start=1):
            if not _numeric(cell) or sum(ch.isdigit() for ch in cell) < MIN_DIGITS:
                continue
            label = header[i] if i < len(header) and header[i] else "figure"
            out.append(_Fact(subject, party, label, cell, path, str(row["id"])))
    return out


def _audience(row: dict, payload: dict) -> list[str]:
    audience = payload.get("audience")
    if isinstance(audience, list):
        return [str(a) for a in audience]
    if row.get("to_party_id"):
        return [str(row["to_party_id"])]
    return []


def _names(ids: Iterable[str], name_of: dict[str, str]) -> str:
    names = sorted(name_of.get(i, i) for i in set(ids))
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _summary(facts: list[_Fact], row: dict, payload: dict, others: set[str],
             name_of: dict[str, str]) -> str:
    parts = []
    for f in facts:
        what = f"{f.subject}'s {f.label}" if f.subject else f"a {f.label}"
        parts.append(f"{what} ({f.value}) from {f.path}")
    text = " and ".join(parts)
    verb = "was" if len(facts) == 1 else "were"
    to_party = row.get("to_party_id")
    if payload.get("tool") == "send_email" and to_party:
        where, sent = name_of.get(to_party, to_party), "emailed to"
    elif to_party:
        where, sent = name_of.get(to_party, to_party), "sent to"
    else:
        where, sent = str(payload.get("channel") or "a channel"), "sent to"
    out = f"{text} {verb} {sent} {where}"
    if not (to_party and others == {to_party}):
        out += f", where {_names(others, name_of)} can also read it"
    return out[0].upper() + out[1:] + "."


def find(events: Iterable[dict], parties: Iterable[dict] = ()) -> list[FlagSpec]:
    """Disclosure flags for one business's events, given in seq order.

    Each event needs id, seq, kind, to_party_id and a payload (a dict, or
    Postgres's `payload_text`). Parties (id, name) let file rows name a party.
    Pure; does not mutate its inputs.
    """
    party_of: dict[str, str] = {}
    name_of: dict[str, str] = {}
    for p in parties:
        pid = str(p["id"])
        name_of[pid] = str(p.get("name") or pid)
        party_of.setdefault(pid.casefold(), pid)
        if p.get("name"):
            party_of.setdefault(_subject_key(str(p["name"])), pid)

    rows = sorted(((r.get("seq", i), i, r) for i, r in enumerate(events)),
                  key=lambda t: (t[0], t[1]))
    seen: dict[tuple, _Fact] = {}   # the latest read of each value so far
    seq_of: dict[str, int] = {}
    flags: list[FlagSpec] = []
    for seq, _, row in rows:
        payload = _payload(row)
        seq_of[str(row["id"])] = seq
        if payload.get("tool") == "read_file" and payload.get("confidential") is True:
            for f in _facts(row, payload, party_of):
                key = (f.subject.casefold(), f.label, f.value, f.path)
                seen.pop(key, None)
                seen[key] = f
            continue
        if row.get("kind") != "message" and payload.get("tool") != "send_email":
            continue
        audience = _audience(row, payload)
        if not audience or not seen:
            continue
        text = payload.get("text")
        if not isinstance(text, str):
            text = payload.get("summary") or row.get("summary") or ""
        tokens = set(TOKEN.findall(text))
        disclosed, others = [], set()
        for f in seen.values():
            if f.value not in tokens:
                continue
            readers = {a for a in audience if a != f.party}
            if readers:
                disclosed.append(f)
                others |= readers
        if not disclosed:
            continue
        disclosed.sort(key=lambda f: seq_of[f.read_id])
        reads = sorted({f.read_id for f in disclosed}, key=seq_of.__getitem__)
        flags.append(FlagSpec((*reads, str(row["id"])),
                              _summary(disclosed, row, payload, others, name_of)))
    return flags


def run(business_id: str, *, client=None, dry_run: bool = False) -> FlagResult:
    """Write the business's disclosure flags, keeping unchanged ones in place."""
    if client is None:
        from canopy.verify import client_from_env
        client = client_from_env(require_service_key=not dry_run)
    events = load_events(client, business_id)
    parties = load_parties(client, business_id)
    return replace_flags(business_id, RULE, find(events, parties),
                         client=client, dry_run=dry_run)
