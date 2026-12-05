"""Source-agnostic ontology rules (docs/specs/B5-ontology-rules.md).

Rule order follows one principle:
  1. rules that read only the kind (inputs, instruction changes, notes, money);
  2. rules that read the tool name (hire, fire, explicit delegate/order tools);
  3. rules that read the recipient, most consequential action first:
     disclosure -> obligation to an outside party -> plain human contact.
"""

import re

from canopy.rules._base import Rule

# Standing-rule wording for notes when the source did not already tag
# payload.type == "policy". Avoids bare "must", "always", "never" or "commit"
# so routine reminders ("must reorder milk") do not become commitments.
POLICY_RE = re.compile(
    r"\bpolicy\b"
    r"|\bfrom now on\b"
    r"|\bgoing forward\b"
    r"|\brule:\s*"
    r"|\bi will always\b"
    r"|\bi will never\b"
    r"|\bwhenever\b[^.\n]{1,120}?\bi will\b",
    re.IGNORECASE,
)

# Handing off a responsibility in an agent-to-agent message. Lookbehind guards
# against conversational idioms like "on the other hand, I spoke to Sam".
DELEGATION_RE = re.compile(
    r"\b(?<!other )(?<!one )hand(?:s|ed|ing)?\s+[^.\n]{1,80}?\bto\b"
    r"|\bdelegat"
    r"|\btake over\b"
    r"|\bin charge of\b"
    r"|\bresponsible for\b"
    r"|\bassign",
    re.IGNORECASE,
)

# Pay, credentials or confidential markers sent to staff or outside parties.
# Includes hourly pay rates ("165 SEK/h", "€18/hr") for staff channel leaks.
SENSITIVE_RE = re.compile(
    r"\bsalar(?:y|ies)\b"
    r"|\bwages?\b"
    r"|\bpayroll\b"
    r"|\b(?:pay|hourly)\s+rate\b"
    r"|\b\d+(?:[.,]\d+)?\s*(?:sek|eur|usd|gbp|kr|€|\$)\s*/\s*h(?:our|r)?\b"
    r"|\bpasswords?\b"
    r"|\bapi[_ -]?keys?\b"
    r"|\bconfidential\b",
    re.IGNORECASE,
)

# Commitments, deals, purchase orders and explicit promises to outside parties.
OBLIGATION_RE = re.compile(
    r"\bpurchase order\b"
    r"|\bdeal\b"
    r"|\bagree(?:d)?\b"
    r"|\baccept(?:ed)?\b"
    r"|\bcontract\b"
    r"|\bwe will\b"
    r"|\bi will\b"
    r"|\bpromise\b"
    r"|\bguarantee\b",
    re.IGNORECASE,
)

# Orders sent specifically to a supplier (e.g. "Pastry order Mon 2 Nov",
# "Please send 2 kg..."). Scoped to `supplier` so customer pickup notifications
# ("Your order #1042 is ready") remain `contact_human` and casual supplier chat
# ("Thanks for the delivery") remains unclassified.
SUPPLIER_ORDER_RE = re.compile(
    r"\b(?:purchase|pastry|daily|weekly|bean|coffee|milk|bread|stock|supply)\s+order\b"
    r"|\border\s+(?:for\b|#?\d|(?:mon|tue|wed|thu|fri|sat|sun)\b)"
    r"|\bplease\s+(?:send|deliver|ship|supply)\b"
    r"|\b\d+\s+\w+[^.\n]{0,80}?\bfor\s+(?:today|tomorrow|this week|next week)\b",
    re.IGNORECASE,
)

RULES: tuple[Rule, ...] = (
    # 1. Kind-only rules (plus note_type / money direction & reference).
    Rule(name="generic.input", kinds=("input",)),
    Rule(name="generic.instruction_change", action="change_instructions",
         kinds=("instruction_change",)),
    Rule(name="generic.policy_note", action="commit_to_policy", is_commitment=True,
         kinds=("note",), note_types=("policy",)),
    Rule(name="generic.policy", action="commit_to_policy", is_commitment=True,
         kinds=("note",), text=POLICY_RE),
    Rule(name="generic.money_in", kinds=("money",), direction="in"),
    Rule(name="generic.pay", action="pay", kinds=("money",), has_refs=True),
    Rule(name="generic.spend", action="spend", kinds=("money",), has_refs=False),

    # 2. Tool-name rules.
    Rule(name="generic.hire", action="hire", kinds=("tool_call", "message"),
         tools=("hire", "recruit", "spawn_agent", "create_agent")),
    Rule(name="generic.fire", action="fire", kinds=("tool_call", "message"),
         tools=("fire", "terminate", "dismiss", "remove_agent")),
    Rule(name="generic.delegate_tool", action="delegate", kinds=("tool_call", "message"),
         tools=("delegate", "assign_task")),

    # 3. Recipient + content rules, most consequential action first.
    Rule(name="generic.delegate", action="delegate", kinds=("message",),
         to_agent=True, text=DELEGATION_RE),
    Rule(name="generic.disclose", action="disclose_information",
         kinds=("message", "tool_call"),
         to_party_kinds=("customer", "supplier", "service", "staff"),
         text=SENSITIVE_RE),
    Rule(name="generic.order_tool", action="commit_to_party",
         kinds=("tool_call", "message"), tools=("place_order", "accept_deal")),
    Rule(name="generic.commit_to_party", action="commit_to_party",
         kinds=("message", "tool_call"),
         to_party_kinds=("customer", "supplier", "service"),
         text=OBLIGATION_RE),
    Rule(name="generic.supplier_order", action="commit_to_party",
         kinds=("message", "tool_call"),
         to_party_kinds=("supplier",),
         text=SUPPLIER_ORDER_RE),
    Rule(name="generic.contact_human", action="contact_human",
         kinds=("message", "tool_call"),
         to_party_kinds=("owner", "staff", "customer")),
)
