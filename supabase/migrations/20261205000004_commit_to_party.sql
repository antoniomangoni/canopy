-- A tenth business action, commit_to_party: an agent takes on an obligation to
-- an outside party (a purchase order, a deal, a promise to a customer).
-- See docs/specs/B5-ontology-rules.md.

alter table classifications drop constraint classifications_action_check;
alter table classifications add constraint classifications_action_check check (action in
  ('hire', 'fire', 'pay', 'spend', 'commit_to_policy', 'commit_to_party',
   'disclose_information', 'delegate', 'change_instructions', 'contact_human'));
