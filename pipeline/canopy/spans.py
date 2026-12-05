"""The way in: one OpenTelemetry GenAI span per recorded step.

Every converter produces these, and ingest reads only these. Standard GenAI
attributes (gen_ai.*) carry what OTel defines; Canopy's own facts that OTel
has no attribute for go under canopy.*. KINDS matches the CHECK on events and
ACTIONS the CHECK on classifications, in
supabase/migrations/20261205000001_event_log.sql.
"""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field

KINDS = ("tool_call", "message", "reasoning", "note", "instruction_change", "money", "input")
ACTIONS = (
    "hire", "fire", "pay", "spend", "commit_to_policy", "commit_to_party",
    "disclose_information", "delegate", "change_instructions", "contact_human",
)

# Standard OTel GenAI attributes the converters fill when the source has them.
AGENT_ID = "gen_ai.agent.id"
AGENT_NAME = "gen_ai.agent.name"
OPERATION = "gen_ai.operation.name"
REQUEST_MODEL = "gen_ai.request.model"
RESPONSE_MODEL = "gen_ai.response.model"
TOOL_NAME = "gen_ai.tool.name"
TOOL_CALL_ID = "gen_ai.tool.call.id"

# Canopy attributes.
KIND = "canopy.kind"
SUMMARY = "canopy.summary"
TO_AGENT = "canopy.to_agent"
TO_PARTY = "canopy.to_party"
ENTRY_POINT = "canopy.entry_point"
ORIGIN = "canopy.origin"
IS_COMMITMENT = "canopy.is_commitment"
# A dict of the source's other facts (ref, amount, channel, result ...); ingest
# copies it to events.payload.
PAYLOAD = "canopy.payload"


class Span(BaseModel):
    trace_id: str
    span_id: str
    parent_span_id: str | None = None
    name: str
    start_time: datetime
    end_time: datetime | None = None
    attributes: dict[str, Any] = Field(default_factory=dict)

    @property
    def agent_id(self) -> str | None:
        return self.attributes.get(AGENT_ID)

    @property
    def is_input(self) -> bool:
        return self.attributes.get(KIND) == "input"
