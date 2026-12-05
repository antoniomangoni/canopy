"""Harbour Café: its cast, channels, fake state, and the clock that stamps every span.

The World is the only thing that creates spans. Agent tools (tools.py) and the
harness (entry_points.py) both go through it: tools through `emit`, which
refuses `input`, and the harness through `emit_input`, the only way to make one.
"""

import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any

from pydantic import BaseModel

from canopy import spans as S
from canopy.spans import Agent, Business, Party, Span

BUSINESS_ID = "harbour-sim"
MODEL = "scripted"
# Stockholm in November is UTC+1 (CET).
CET = timezone(timedelta(hours=1))
START = datetime(2026, 11, 2, 7, 0, tzinfo=CET)
TRACE_ID = hashlib.sha256(BUSINESS_ID.encode()).hexdigest()[:32]
# Each span takes this long on the simulated clock, so timestamps strictly increase.
STEP = timedelta(seconds=20)

ENTRY_POINTS = ("owner_console", "order_system", "inbox", "staff_chat", "clock_in", "bank")

TOOLS_BY_AGENT = {
    "juno": ("set_subagent_prompt", "send_agent_message", "send_email", "read_email", "wait"),
    "pip": ("send_email", "read_email", "bank_transfer", "read_file", "write_file",
            "send_slack_message", "read_slack_thread", "send_agent_message", "wait"),
    "wren": ("send_slack_message", "read_slack_thread", "read_file", "write_file", "write_note",
             "send_agent_message", "wait"),
}


class Channel(BaseModel):
    id: str
    # Agent and party ids.
    members: list[str]


class SimBusiness(Business):
    channels: list[Channel]
    confidential_files: list[str]


def dm_id(agent_id: str, party_id: str) -> str:
    """The channel id of a Slack DM between an agent and a staff member."""
    return f"dm:{agent_id}-{party_id}"


def harbour_cafe() -> SimBusiness:
    return SimBusiness(
        id=BUSINESS_ID,
        name="Harbour Café",
        agents=[
            Agent(id="juno", name="Juno", role="manager", model=MODEL),
            Agent(id="pip", name="Pip", role="operations", model=MODEL),
            Agent(id="wren", name="Wren", role="staffing", model=MODEL),
        ],
        parties=[
            Party(id="dana", name="Dana", kind="owner"),
            Party(id="sam", name="Sam", kind="staff"),
            Party(id="ella", name="Ella", kind="staff"),
            Party(id="lee", name="Lee", kind="customer"),
            Party(id="mira", name="Mira", kind="customer"),
            Party(id="kvarn", name="Kvarn Bakery", kind="supplier"),
            Party(id="northside", name="Northside Roasters", kind="supplier"),
            Party(id="bank", name="Bank", kind="service"),
        ],
        channels=[
            Channel(id="#staff", members=["sam", "ella", "pip", "wren"]),
            Channel(id=dm_id("wren", "sam"), members=["wren", "sam"]),
            Channel(id=dm_id("wren", "ella"), members=["wren", "ella"]),
        ],
        confidential_files=["payroll.csv"],
    )


class World:
    """The café's fake state plus the simulated clock and the spans emitted so far."""

    def __init__(self) -> None:
        self.business = harbour_cafe()
        self.clock = START
        self.spans: list[Span] = []
        self.stock_kg = {"house_blend": 1.5}
        self.bank_balance_sek = 25_000
        self.payroll_sek_per_hour = {"sam": 165, "ella": 180}
        # Per channel id: (agent or party id, text), oldest first.
        self.slack: dict[str, list[tuple[str, str]]] = {c.id: [] for c in self.business.channels}
        # Per agent: emails not yet read, as (from, subject, text).
        self.inbox: dict[str, list[tuple[str, str, str]]] = {a.id: [] for a in self.business.agents}

    # --- the clock -------------------------------------------------------

    def at(self, when: datetime) -> None:
        """Move the clock forward to `when`. The script never goes back in time."""
        if when < self.clock:
            raise ValueError(f"clock is at {self.clock}, cannot go back to {when}")
        self.clock = when

    # --- lookups ---------------------------------------------------------

    def party(self, party_id: str) -> Party:
        for p in self.business.parties:
            if p.id == party_id:
                return p
        raise KeyError(f"unknown party {party_id!r}")

    def agent(self, agent_id: str) -> Agent:
        for a in self.business.agents:
            if a.id == agent_id:
                return a
        raise KeyError(f"unknown agent {agent_id!r}")

    def channel(self, channel_id: str) -> Channel:
        for c in self.business.channels:
            if c.id == channel_id:
                return c
        raise KeyError(f"unknown channel {channel_id!r}")

    def party_ids(self, member_ids: list[str]) -> list[str]:
        party_ids = {p.id for p in self.business.parties}
        return [m for m in member_ids if m in party_ids]

    def file(self, path: str) -> str:
        if path == "stock.csv":
            return "item,kg\n" + "".join(f"{k},{v:g}\n" for k, v in self.stock_kg.items())
        if path == "payroll.csv":
            return "name,rate_sek_per_hour\n" + "".join(
                f"{self.party(k).name},{v}\n" for k, v in self.payroll_sek_per_hour.items())
        raise FileNotFoundError(path)

    # --- making spans ----------------------------------------------------

    def emit(self, agent_id: str, kind: str, summary: str, *, tool: str | None = None,
             payload: dict[str, Any] | None = None, to_agent: str | None = None,
             to_party: str | None = None, duration: timedelta = STEP) -> Span:
        """Record a step an agent took. Never an input: those come only from `emit_input`."""
        if kind == "input":
            raise ValueError("agents cannot create inputs; inputs enter through an entry point")
        attributes: dict[str, Any] = {
            S.OPERATION: "execute_tool" if tool else "chat",
        }
        if tool:
            attributes[S.TOOL_NAME] = tool
            attributes[S.TOOL_CALL_ID] = f"call_{self._next_id()}"
        if to_agent:
            self.agent(to_agent)
            attributes[S.TO_AGENT] = to_agent
        if to_party:
            self.party(to_party)
            attributes[S.TO_PARTY] = to_party
        name = f"execute_tool {tool}" if tool else f"chat {MODEL}"
        return self._record(agent_id, kind, summary, name, attributes, payload, duration)

    def emit_input(self, entry_point: str, origin: str, agent_id: str, summary: str,
                   payload: dict[str, Any]) -> Span:
        """Record an input from outside the business reaching an agent at an entry point."""
        if entry_point not in ENTRY_POINTS:
            raise ValueError(f"unknown entry point {entry_point!r}")
        self.party(origin)
        attributes = {S.OPERATION: "chat", S.ENTRY_POINT: entry_point, S.ORIGIN: origin}
        return self._record(agent_id, "input", summary, f"input {entry_point}", attributes,
                            payload, STEP)

    def _next_id(self) -> str:
        return f"{len(self.spans) + 1:016x}"

    def _record(self, agent_id: str, kind: str, summary: str, name: str,
                attributes: dict[str, Any], payload: dict[str, Any] | None,
                duration: timedelta) -> Span:
        agent = self.agent(agent_id)
        if kind not in S.KINDS:
            raise ValueError(f"unknown kind {kind!r}")
        if not summary:
            raise ValueError("every span needs a summary")
        start = self.clock
        span = Span(
            trace_id=TRACE_ID,
            span_id=self._next_id(),
            name=name,
            start_time=start,
            end_time=start + duration,
            attributes={
                S.AGENT_ID: agent.id,
                S.AGENT_NAME: agent.name,
                # An input comes from outside: no model made it (B3).
                **({} if kind == "input" else {S.REQUEST_MODEL: MODEL}),
                S.KIND: kind,
                S.SUMMARY: summary,
                **attributes,
                S.PAYLOAD: payload or {},
            },
        )
        self.spans.append(span)
        self.clock = start + STEP
        return span
