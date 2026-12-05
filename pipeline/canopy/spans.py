"""The way in: one OpenTelemetry GenAI span per recorded step.

Every converter produces these, and ingest reads only these. Standard GenAI
attributes (gen_ai.*) carry what OTel defines; Canopy's own facts that OTel
has no attribute for go under canopy.*. KINDS matches the CHECK on events and
ACTIONS the CHECK on classifications, in
supabase/migrations/20261205000001_event_log.sql.
"""

import os
import tempfile
from collections.abc import Iterable
from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError

KINDS = ("tool_call", "message", "reasoning", "note", "instruction_change", "money", "input")
ACTIONS = (
    "hire", "fire", "pay", "spend", "commit_to_policy", "commit_to_party",
    "disclose_information", "delegate", "change_instructions", "contact_human",
)
# Matches the CHECK on parties.kind.
PARTY_KINDS = ("owner", "staff", "customer", "supplier", "service")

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


# The business the spans belong to, with its cast. A source passes it to ingest
# beside its spans (docs/specs/B3-ingest.md); it lives here so a source imports
# only canopy.spans.

class Agent(BaseModel):
    id: str
    name: str
    role: str | None = None
    model: str | None = None


class Party(BaseModel):
    id: str
    name: str
    kind: Literal["owner", "staff", "customer", "supplier", "service"]


class Business(BaseModel):
    """A source may add fields (B14 adds channels and confidential files), by
    subclassing or with extra keyword arguments. Ingest ignores them."""

    model_config = ConfigDict(extra="allow")

    id: str
    name: str
    agents: list[Agent]
    parties: list[Party]


# Spans files (docs/specs/B4-cli.md): UTF-8 JSON Lines, the Business on the first
# non-blank line and one Span on each line after it. Blank lines are skipped.

class SpansFileError(ValueError):
    """A malformed spans file; the message names the file and the 1-based line."""


def write_spans(path: Path, business: Business, spans: Iterable[Span]) -> int:
    """Write the business and its spans to path; return the number of spans.

    Writes to a temporary file beside path and moves it into place, so a source
    that fails part-way leaves path as it was. Spans are written as given, not
    validated against ingest's rules."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
            f.write(business.model_dump_json() + "\n")
            n = 0
            for span in spans:
                f.write(span.model_dump_json() + "\n")
                n += 1
        umask = os.umask(0)
        os.umask(umask)
        os.chmod(tmp, 0o666 & ~umask)  # mkstemp makes it 0600; match a plain open()
        os.replace(tmp, path)
    except BaseException:
        Path(tmp).unlink(missing_ok=True)
        raise
    return n


def read_spans(path: Path) -> tuple[Business, list[Span]]:
    """Read a spans file. Raises SpansFileError if it is empty or a line is malformed."""
    path = Path(path)
    business: Business | None = None
    spans: list[Span] = []
    with open(path, encoding="utf-8") as f:
        for lineno, line in enumerate(f, start=1):
            if not line.strip():
                continue
            if business is None:
                try:
                    business = Business.model_validate_json(line)
                except ValidationError as e:
                    raise SpansFileError(f"{path}:{lineno}: invalid business: {e}") from e
            else:
                try:
                    spans.append(Span.model_validate_json(line))
                except ValidationError as e:
                    raise SpansFileError(f"{path}:{lineno}: invalid span: {e}") from e
    if business is None:
        raise SpansFileError(f"{path}: empty spans file")
    return business, spans
