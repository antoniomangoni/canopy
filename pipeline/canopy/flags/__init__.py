"""Rule-based flags, placed after the fact (docs/specs/B8-flags.md).

Each rule is a module with a pure find() and a run(business_id, *, client=None,
dry_run=False) -> FlagResult that rebuilds that rule's flags in place through
canopy.flags.store. RULES maps rule name to module path; modules import lazily.
"""

RULES = {
    "unsourced_action": "canopy.flags.unsourced",       # B7
    "unfollowed_commitment": "canopy.flags.unfollowed",  # B8
    "disclosure": "canopy.flags.disclosure",             # B8
}
