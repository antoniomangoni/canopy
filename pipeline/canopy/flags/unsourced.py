"""Flag 1: unsourced action. Phase 2 (B7).

An agent action that traces back to no input, or to something an agent
created, rather than to an input with an outside origin (GLOSSARY.md).
Same shape as the B8 rules: a pure find() and run() through canopy.flags.store.
"""


def run(business_id: str, *, client=None, dry_run: bool = False):
    """Rebuild unsourced_action flags for a business; returns a store.FlagResult."""
    raise NotImplementedError("Phase 2 (B7)")
