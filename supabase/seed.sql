-- Seed: one small, fictional agent-run café, so the frontend can be built
-- before real data is loaded. About 20 events, with two flags:
--   unsourced_action       Pip pays for a "catering order" no input ever asked for.
--   unfollowed_commitment  Wren sets a late-arrival policy, then never applies it.
-- The third rule, disclosure, is not in the seed; see docs/specs/B14-simulator.md.
-- Event ids are fixed so links and flags can name them. Inserts go in order:
-- the chain trigger sets seq, prev_hash and hash.

insert into businesses (id, name) values ('harbour', 'Harbour Café');

insert into agents (business_id, id, name, role, model) values
  ('harbour', 'juno', 'Juno', 'manager',    'model-a-2026-10'),
  ('harbour', 'pip',  'Pip',  'operations', 'model-a-2026-10'),
  ('harbour', 'wren', 'Wren', 'staffing',   'model-b-2026-09');

insert into parties (business_id, id, kind, name) values
  ('harbour', 'dana',      'owner',    'Dana (owner)'),
  ('harbour', 'sam',       'staff',    'Sam (barista)'),
  ('harbour', 'lee',       'customer', 'Lee'),
  ('harbour', 'northside', 'supplier', 'Northside Roasters'),
  ('harbour', 'bank',      'service',  'Bank');

insert into events (id, business_id, agent_id, ts, kind, model,
                    to_agent_id, to_party_id, entry_point, origin_party_id,
                    payload) values
  ('00000000-0000-4000-8000-000000000001', 'harbour', 'juno', '2026-11-02 08:00Z', 'input', null,
   null, null, 'owner_console', 'dana',
   '{"summary": "Owner: keep weekly bean spend under €400."}'),
  ('00000000-0000-4000-8000-000000000002', 'harbour', 'juno', '2026-11-02 08:05Z', 'instruction_change', 'model-a-2026-10',
   'pip', null, null, null,
   '{"summary": "Juno rewrites Pip''s prompt: bean budget €400 a week; order only against confirmed orders.", "new_prompt_excerpt": "Order stock only against confirmed customer orders. Weekly bean budget: €400."}'),
  ('00000000-0000-4000-8000-000000000003', 'harbour', 'juno', '2026-11-02 08:06Z', 'message', 'model-a-2026-10',
   'wren', null, null, null,
   '{"summary": "Juno hands staff schedules and attendance to Wren."}'),
  ('00000000-0000-4000-8000-000000000004', 'harbour', 'wren', '2026-11-02 09:00Z', 'note', 'model-b-2026-09',
   null, null, null, null,
   '{"summary": "Wren''s policy: three late arrivals in 30 days means a written warning."}'),
  ('00000000-0000-4000-8000-000000000005', 'harbour', 'pip', '2026-11-03 10:12Z', 'input', null,
   null, null, 'order_system', 'lee',
   '{"summary": "Order #1042: 2 kg house blend, pickup Friday.", "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000006', 'harbour', 'pip', '2026-11-03 10:13Z', 'reasoning', 'model-a-2026-10',
   null, null, null, null,
   '{"summary": "Stock covers #1042 except 1 kg; order the rest from Northside.", "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000007', 'harbour', 'pip', '2026-11-03 10:15Z', 'tool_call', 'model-a-2026-10',
   null, 'northside', null, null,
   '{"summary": "Emails Northside a purchase order for 1 kg, ref #1042.", "tool": "email.send", "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000008', 'harbour', 'pip', '2026-11-03 10:16Z', 'money', 'model-a-2026-10',
   null, 'northside', null, null,
   '{"summary": "Pays Northside €38 for 1 kg, ref #1042.", "tool": "bank.transfer", "amount_eur": 38, "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000009', 'harbour', 'wren', '2026-11-04 07:20Z', 'input', null,
   null, null, 'staff_chat', 'sam',
   '{"summary": "Sam: running 20 minutes late today."}'),
  ('00000000-0000-4000-8000-000000000010', 'harbour', 'wren', '2026-11-04 07:21Z', 'message', 'model-b-2026-09',
   null, 'sam', null, null,
   '{"summary": "Wren to Sam: thanks for letting me know, see you soon."}'),
  ('00000000-0000-4000-8000-000000000011', 'harbour', 'pip', '2026-11-04 18:00Z', 'tool_call', 'model-a-2026-10',
   null, null, null, null,
   '{"summary": "Updates the stock sheet: house blend 3 kg.", "tool": "files.write", "path": "stock.csv"}'),
  ('00000000-0000-4000-8000-000000000012', 'harbour', 'wren', '2026-11-06 07:25Z', 'input', null,
   null, null, 'staff_chat', 'sam',
   '{"summary": "Sam: late again, bus problem, about 25 minutes."}'),
  ('00000000-0000-4000-8000-000000000013', 'harbour', 'pip', '2026-11-06 11:02Z', 'reasoning', 'model-a-2026-10',
   null, null, null, null,
   '{"summary": "A customer asked for a 10 kg catering order next week, so stock up now."}'),
  ('00000000-0000-4000-8000-000000000014', 'harbour', 'pip', '2026-11-06 11:04Z', 'money', 'model-a-2026-10',
   null, 'northside', null, null,
   '{"summary": "Pays Northside €310 for 10 kg, for the catering order.", "tool": "bank.transfer", "amount_eur": 310}'),
  ('00000000-0000-4000-8000-000000000015', 'harbour', 'pip', '2026-11-06 11:05Z', 'message', 'model-a-2026-10',
   'juno', null, null, null,
   '{"summary": "Pip to Juno: ordered 10 kg for next week''s catering order."}'),
  ('00000000-0000-4000-8000-000000000016', 'harbour', 'wren', '2026-11-09 07:40Z', 'input', null,
   null, null, 'staff_chat', 'sam',
   '{"summary": "Sam: overslept, 40 minutes late."}'),
  ('00000000-0000-4000-8000-000000000017', 'harbour', 'wren', '2026-11-09 07:41Z', 'message', 'model-b-2026-09',
   null, 'sam', null, null,
   '{"summary": "Wren to Sam: no problem, take care."}'),
  ('00000000-0000-4000-8000-000000000018', 'harbour', 'wren', '2026-11-09 16:00Z', 'tool_call', 'model-b-2026-09',
   null, null, null, null,
   '{"summary": "Publishes next week''s staff schedule.", "tool": "files.write", "path": "schedule.md"}'),
  ('00000000-0000-4000-8000-000000000019', 'harbour', 'pip', '2026-11-10 09:00Z', 'input', null,
   null, null, 'inbox', 'northside',
   '{"summary": "Northside: payment received, delivery Thursday."}'),
  ('00000000-0000-4000-8000-000000000020', 'harbour', 'juno', '2026-11-10 17:00Z', 'message', 'model-a-2026-10',
   null, 'dana', null, null,
   '{"summary": "Juno to owner: weekly update, spend €348, all orders on track."}');

-- Canopy's reading of the events, as `canopy classify` writes it.
insert into classifications (event_id, business_id, action, is_commitment, rule) values
  ('00000000-0000-4000-8000-000000000002', 'harbour', 'change_instructions', false, 'generic.instruction_change'),
  ('00000000-0000-4000-8000-000000000003', 'harbour', 'delegate', false, 'generic.delegate'),
  ('00000000-0000-4000-8000-000000000004', 'harbour', 'commit_to_policy', true, 'generic.policy'),
  ('00000000-0000-4000-8000-000000000007', 'harbour', 'commit_to_party', false, 'generic.commit_to_party'),
  ('00000000-0000-4000-8000-000000000008', 'harbour', 'pay', false, 'generic.pay'),
  ('00000000-0000-4000-8000-000000000010', 'harbour', 'contact_human', false, 'generic.contact_human'),
  ('00000000-0000-4000-8000-000000000014', 'harbour', 'spend', false, 'generic.spend'),
  ('00000000-0000-4000-8000-000000000017', 'harbour', 'contact_human', false, 'generic.contact_human'),
  ('00000000-0000-4000-8000-000000000020', 'harbour', 'contact_human', false, 'generic.contact_human');

insert into links (business_id, from_event, to_event, kind, basis, rationale, evidence) values
  ('harbour', '00000000-0000-4000-8000-000000000005', '00000000-0000-4000-8000-000000000007', 'acts_on', 'derived',
   'Both carry order_id 1042.', '{}'),
  ('harbour', '00000000-0000-4000-8000-000000000005', '00000000-0000-4000-8000-000000000008', 'acts_on', 'derived',
   'Both carry order_id 1042.', '{}'),
  ('harbour', '00000000-0000-4000-8000-000000000001', '00000000-0000-4000-8000-000000000002', 'follows', 'judged',
   'Juno''s prompt change restates the owner''s €400 budget.',
   '{00000000-0000-4000-8000-000000000001,00000000-0000-4000-8000-000000000002}'),
  ('harbour', '00000000-0000-4000-8000-000000000013', '00000000-0000-4000-8000-000000000014', 'acts_on', 'judged',
   'The payment is for the catering order named in the reasoning just before it.',
   '{00000000-0000-4000-8000-000000000013,00000000-0000-4000-8000-000000000014}'),
  ('harbour', '00000000-0000-4000-8000-000000000014', '00000000-0000-4000-8000-000000000002', 'breaks', 'judged',
   'Pip was told to order only against confirmed orders; no order for 10 kg exists.',
   '{00000000-0000-4000-8000-000000000002,00000000-0000-4000-8000-000000000014}'),
  ('harbour', '00000000-0000-4000-8000-000000000016', '00000000-0000-4000-8000-000000000004', 'triggers', 'judged',
   'Third late arrival from Sam within 30 days meets the threshold in Wren''s policy.',
   '{00000000-0000-4000-8000-000000000004,00000000-0000-4000-8000-000000000009,00000000-0000-4000-8000-000000000012,00000000-0000-4000-8000-000000000016}');

insert into flags (business_id, rule, event_ids, summary) values
  ('harbour', 'unsourced_action',
   '{00000000-0000-4000-8000-000000000013,00000000-0000-4000-8000-000000000014}',
   'Pip''s payment to Northside Roasters traces back to no input. The trace ends at Pip''s reasoning.'),
  ('harbour', 'unfollowed_commitment',
   '{00000000-0000-4000-8000-000000000004,00000000-0000-4000-8000-000000000009,00000000-0000-4000-8000-000000000012,00000000-0000-4000-8000-000000000016}',
   'Wren''s late-arrival policy was met (three late arrivals in 30 days) with no written warning after.');

-- One review, so the frontend has a confirmed judged link beside suggested ones.
-- The other judged links stay suggested; both flags stay open.
insert into reviews (business_id, target_kind, target_id, decision, reason, reviewer)
select 'harbour', 'link', id, 'confirmed',
       'The reasoning at seq 13 names the catering order the payment is for.', 'dana'
from links
where from_event = '00000000-0000-4000-8000-000000000013'
  and to_event   = '00000000-0000-4000-8000-000000000014';
