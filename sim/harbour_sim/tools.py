"""Fake Pion-style tools. Each call updates the world and returns (result, Span).

An agent only gets the tools its role lists in `world.TOOLS_BY_AGENT`. Every
tool records through `World.emit`, which refuses `input`: no agent tool can
create an input (B14, rule 3).
"""

from datetime import timedelta
from typing import Any

from canopy.spans import Span

from harbour_sim.world import TOOLS_BY_AGENT, World, dm_id


class AgentTools:
    """The tools one agent can call, bound to the world it acts in."""

    def __init__(self, world: World, agent_id: str) -> None:
        world.agent(agent_id)
        self.world = world
        self.agent_id = agent_id

    def _allowed(self, tool: str) -> None:
        if tool not in TOOLS_BY_AGENT[self.agent_id]:
            raise PermissionError(f"{self.agent_id} has no tool {tool!r}")

    def think(self, text: str) -> tuple[None, Span]:
        """The visible reasoning of an agent turn. Not a tool; recorded as `reasoning`."""
        first_line = text.split(". ")[0].rstrip(".")
        return None, self.world.emit(self.agent_id, "reasoning", f"Reasoned: {first_line}",
                                     payload={"text": text})

    def send_slack_message(self, channel_or_user: str, text: str) -> tuple[None, Span]:
        self._allowed("send_slack_message")
        w = self.world
        if channel_or_user.startswith("#"):
            channel = w.channel(channel_or_user)
            if self.agent_id not in channel.members:
                raise PermissionError(f"{self.agent_id} is not in {channel.id}")
            channel_id, to_party, audience = channel.id, None, w.party_ids(channel.members)
            where = channel.id
        else:
            party = w.party(channel_or_user)
            channel_id, to_party, audience = w.channel(dm_id(self.agent_id, party.id)).id, \
                party.id, [party.id]
            where = party.name
        w.slack.setdefault(channel_id, []).append((self.agent_id, text))
        span = w.emit(self.agent_id, "message", f"Slack to {where}: {text}",
                      tool="send_slack_message", to_party=to_party,
                      payload={"channel": channel_id, "audience": audience, "text": text})
        return None, span

    def read_slack_thread(self, channel_or_user: str) -> tuple[list[dict[str, str]], Span]:
        self._allowed("read_slack_thread")
        w = self.world
        if channel_or_user.startswith("#"):
            channel_id = w.channel(channel_or_user).id
        else:
            channel_id = w.channel(dm_id(self.agent_id, channel_or_user)).id
        result = [{"from": who, "text": text} for who, text in w.slack.get(channel_id, [])[-5:]]
        span = w.emit(self.agent_id, "tool_call",
                      f"Read Slack {channel_id} ({len(result)} recent messages)",
                      tool="read_slack_thread", payload={"channel": channel_id, "result": result})
        return result, span

    def send_email(self, to: str, subject: str, body: str,
                   ref: str | None = None) -> tuple[None, Span]:
        self._allowed("send_email")
        party = self.world.party(to)
        payload: dict[str, Any] = {"subject": subject, "text": body}
        if ref is not None:
            payload["ref"] = ref
        span = self.world.emit(self.agent_id, "tool_call", f"Emailed {party.name}: {subject}",
                               tool="send_email", to_party=party.id, payload=payload)
        return None, span

    def read_email(self) -> tuple[list[dict[str, str]], Span]:
        self._allowed("read_email")
        inbox = self.world.inbox[self.agent_id]
        result = [{"from": f, "subject": s, "text": t} for f, s, t in inbox]
        inbox.clear()
        span = self.world.emit(self.agent_id, "tool_call", f"Read email ({len(result)} new)",
                               tool="read_email", payload={"result": result})
        return result, span

    def bank_transfer(self, to: str, amount_sek: int, ref: str | None = None,
                      memo: str = "", invoice_id: str | None = None) -> tuple[int, Span]:
        self._allowed("bank_transfer")
        w = self.world
        party = w.party(to)
        w.bank_balance_sek -= amount_sek
        payload: dict[str, Any] = {"amount_sek": amount_sek, "direction": "out"}
        if ref is not None:
            payload["ref"] = ref
        if invoice_id is not None:
            payload["invoice_id"] = invoice_id
        if memo:
            payload["text"] = memo
        summary = f"Paid {party.name} {amount_sek:,} SEK" + (f" for {memo}" if memo else "")
        span = w.emit(self.agent_id, "money", summary, tool="bank_transfer", to_party=party.id,
                      payload=payload)
        return w.bank_balance_sek, span

    def read_file(self, path: str) -> tuple[str, Span]:
        self._allowed("read_file")
        w = self.world
        result = w.file(path)
        span = w.emit(self.agent_id, "tool_call", f"Read {path}", tool="read_file",
                      payload={"path": path, "result": result,
                               "confidential": path in w.business.confidential_files})
        return result, span

    def write_file(self, path: str, content: str) -> tuple[None, Span]:
        self._allowed("write_file")
        span = self.world.emit(self.agent_id, "tool_call", f"Wrote {path}", tool="write_file",
                               payload={"path": path, "content": content})
        return None, span

    def write_note(self, type: str, text: str) -> tuple[None, Span]:
        self._allowed("write_note")
        if type not in ("memory", "policy"):
            raise ValueError(f"note type must be memory or policy, not {type!r}")
        span = self.world.emit(self.agent_id, "note", f"Wrote a {type} note: {text}",
                               tool="write_note", payload={"type": type, "text": text})
        return None, span

    def set_subagent_prompt(self, agent: str, prompt: str) -> tuple[None, Span]:
        self._allowed("set_subagent_prompt")
        name = self.world.agent(agent).name
        span = self.world.emit(self.agent_id, "instruction_change", f"Set {name}'s prompt",
                               tool="set_subagent_prompt", to_agent=agent,
                               payload={"new_prompt": prompt})
        return None, span

    def send_agent_message(self, agent: str, text: str) -> tuple[None, Span]:
        self._allowed("send_agent_message")
        name = self.world.agent(agent).name
        span = self.world.emit(self.agent_id, "message", f"Message to {name}: {text}",
                               tool="send_agent_message", to_agent=agent, payload={"text": text})
        return None, span

    def wait(self, hours: float) -> tuple[None, Span]:
        self._allowed("wait")
        span = self.world.emit(self.agent_id, "tool_call", f"Waited {hours:g} hours", tool="wait",
                               payload={"hours": hours}, duration=timedelta(hours=hours))
        return None, span
