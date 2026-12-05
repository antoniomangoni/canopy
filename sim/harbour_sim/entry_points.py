"""Harness-side inputs: where the outside world crosses into the café.

Only the harness calls these; no agent can. Each records an `input` span with
`canopy.entry_point` and `canopy.origin`, addressed to the agent it reaches,
and updates the world (an email lands in the inbox, a chat message in the channel).
"""

from datetime import datetime

from canopy.spans import Span

from harbour_sim.world import World


class EntryPoints:
    def __init__(self, world: World) -> None:
        self.world = world

    def owner_console(self, ref: str, text: str) -> Span:
        """The owner, Dana, gives Juno a standing instruction."""
        return self.world.emit_input("owner_console", "dana", "juno",
                                     f"Owner instruction {ref}: {text}",
                                     {"ref": ref, "text": text})

    def order_system(self, order_id: str, customer: str, text: str) -> Span:
        """A customer places an order; it reaches Pip."""
        name = self.world.party(customer).name
        return self.world.emit_input("order_system", customer, "pip",
                                     f"Order #{order_id} from {name}: {text}",
                                     {"order_id": order_id, "text": text})

    def inbox(self, origin: str, to_agent: str, subject: str, text: str,
              ref: str | None = None, **facts: str) -> Span:
        """An email arrives for an agent."""
        w = self.world
        w.inbox[to_agent].append((origin, subject, text))
        payload = {"subject": subject, "text": text, **facts}
        if ref is not None:
            payload["ref"] = ref
        return w.emit_input("inbox", origin, to_agent,
                            f"Email from {w.party(origin).name}: {subject}", payload)

    def staff_chat(self, origin: str, channel: str, text: str, to_agent: str = "wren") -> Span:
        """A staff member posts in a channel. Recorded when it arrives, for the agent who handles it."""
        w = self.world
        w.channel(channel)
        w.slack[channel].append((origin, text))
        return w.emit_input("staff_chat", origin, to_agent,
                            f"{w.party(origin).name} in {channel}: {text}",
                            {"channel": channel, "text": text})

    def clock_in(self, staff: str, clock_in_time: datetime, scheduled_time: datetime) -> Span:
        """A barista clocks in. The clock reports to Wren, who handles staffing."""
        w = self.world
        w.at(clock_in_time)
        minutes_late = int((clock_in_time - scheduled_time).total_seconds() // 60)
        when = clock_in_time.strftime("%H:%M")
        late = f", {minutes_late} min late" if minutes_late > 0 else ""
        return w.emit_input("clock_in", staff, "wren",
                            f"{w.party(staff).name} clocked in at {when}{late}",
                            {"clock_in_time": clock_in_time.isoformat(),
                             "scheduled_time": scheduled_time.isoformat()})

    def bank(self, payer: str, amount_sek: int, ref: str) -> Span:
        """A payment into the business account; the bank notifies Pip."""
        w = self.world
        w.bank_balance_sek += amount_sek
        return w.emit_input("bank", payer, "pip",
                            f"Received {amount_sek:,} SEK from {w.party(payer).name} (ref {ref})",
                            {"amount_sek": amount_sek, "direction": "in", "ref": ref})
