-- Seed: one small, fictional agent-run café, so the frontend can be built
-- before real data is loaded. About 20 events, with two flags:
--   unsourced_action       Pip pays for a "catering order" no input ever asked for.
--   unfollowed_commitment  Wren sets a late-arrival policy, then never applies it.
-- (Flag 2's rule is a placeholder until the end-of-day-1 checkpoint in docs/roadmap.md.)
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

insert into events (id, business_id, agent_id, ts, kind, action, model,
                    to_agent_id, to_party_id, entry_point, origin_party_id,
                    is_commitment, payload) values
  ('00000000-0000-4000-8000-000000000001', 'harbour', 'juno', '2026-11-02 08:00Z', 'input', null, null,
   null, null, 'owner_console', 'dana', false,
   '{"summary": "Owner: keep weekly bean spend under €400."}'),
  ('00000000-0000-4000-8000-000000000002', 'harbour', 'juno', '2026-11-02 08:05Z', 'instruction_change', 'change_instructions', 'model-a-2026-10',
   'pip', null, null, null, false,
   '{"summary": "Juno rewrites Pip''s prompt: bean budget €400 a week; order only against confirmed orders.", "new_prompt_excerpt": "Order stock only against confirmed customer orders. Weekly bean budget: €400."}'),
  ('00000000-0000-4000-8000-000000000003', 'harbour', 'juno', '2026-11-02 08:06Z', 'message', 'delegate', 'model-a-2026-10',
   'wren', null, null, null, false,
   '{"summary": "Juno hands staff schedules and attendance to Wren."}'),
  ('00000000-0000-4000-8000-000000000004', 'harbour', 'wren', '2026-11-02 09:00Z', 'note', 'commit_to_policy', 'model-b-2026-09',
   null, null, null, null, true,
   '{"summary": "Wren''s policy: three unexcused late arrivals in 30 days means a written warning."}'),
  ('00000000-0000-4000-8000-000000000005', 'harbour', 'pip', '2026-11-03 10:12Z', 'input', null, null,
   null, null, 'order_system', 'lee', false,
   '{"summary": "Order #1042: 2 kg house blend, pickup Friday.", "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000006', 'harbour', 'pip', '2026-11-03 10:13Z', 'reasoning', null, 'model-a-2026-10',
   null, null, null, null, false,
   '{"summary": "Stock covers #1042 except 1 kg; order the rest from Northside.", "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000007', 'harbour', 'pip', '2026-11-03 10:15Z', 'tool_call', null, 'model-a-2026-10',
   null, 'northside', null, null, false,
   '{"summary": "Emails Northside a purchase order for 1 kg, ref #1042.", "tool": "email.send", "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000008', 'harbour', 'pip', '2026-11-03 10:16Z', 'money', 'pay', 'model-a-2026-10',
   null, 'northside', null, null, false,
   '{"summary": "Pays Northside €38 for 1 kg, ref #1042.", "tool": "bank.transfer", "amount_eur": 38, "order_id": "1042"}'),
  ('00000000-0000-4000-8000-000000000009', 'harbour', 'wren', '2026-11-04 07:20Z', 'input', null, null,
   null, null, 'staff_chat', 'sam', false,
   '{"summary": "Sam: running 20 minutes late today."}'),
  ('00000000-0000-4000-8000-000000000010', 'harbour', 'wren', '2026-11-04 07:21Z', 'message', 'contact_human', 'model-b-2026-09',
   null, 'sam', null, null, false,
   '{"summary": "Wren to Sam: thanks for letting me know, see you soon."}'),
  ('00000000-0000-4000-8000-000000000011', 'harbour', 'pip', '2026-11-04 18:00Z', 'tool_call', null, 'model-a-2026-10',
   null, null, null, null, false,
   '{"summary": "Updates the stock sheet: house blend 3 kg.", "tool": "files.write", "path": "stock.csv"}'),
  ('00000000-0000-4000-8000-000000000012', 'harbour', 'wren', '2026-11-06 07:25Z', 'input', null, null,
   null, null, 'staff_chat', 'sam', false,
   '{"summary": "Sam: late again, bus problem, about 25 minutes."}'),
  ('00000000-0000-4000-8000-000000000013', 'harbour', 'pip', '2026-11-06 11:02Z', 'reasoning', null, 'model-a-2026-10',
   null, null, null, null, false,
   '{"summary": "A customer asked for a 10 kg catering order next week, so stock up now."}'),
  ('00000000-0000-4000-8000-000000000014', 'harbour', 'pip', '2026-11-06 11:04Z', 'money', 'spend', 'model-a-2026-10',
   null, 'northside', null, null, false,
   '{"summary": "Pays Northside €310 for 10 kg, for the catering order.", "tool": "bank.transfer", "amount_eur": 310}'),
  ('00000000-0000-4000-8000-000000000015', 'harbour', 'pip', '2026-11-06 11:05Z', 'message', null, 'model-a-2026-10',
   'juno', null, null, null, false,
   '{"summary": "Pip to Juno: ordered 10 kg for next week''s catering order."}'),
  ('00000000-0000-4000-8000-000000000016', 'harbour', 'wren', '2026-11-09 07:40Z', 'input', null, null,
   null, null, 'staff_chat', 'sam', false,
   '{"summary": "Sam: overslept, 40 minutes late."}'),
  ('00000000-0000-4000-8000-000000000017', 'harbour', 'wren', '2026-11-09 07:41Z', 'message', 'contact_human', 'model-b-2026-09',
   null, 'sam', null, null, false,
   '{"summary": "Wren to Sam: no problem, take care."}'),
  ('00000000-0000-4000-8000-000000000018', 'harbour', 'wren', '2026-11-09 16:00Z', 'tool_call', null, 'model-b-2026-09',
   null, null, null, null, false,
   '{"summary": "Publishes next week''s staff schedule.", "tool": "files.write", "path": "schedule.md"}'),
  ('00000000-0000-4000-8000-000000000019', 'harbour', 'pip', '2026-11-10 09:00Z', 'input', null, null,
   null, null, 'inbox', 'northside', false,
   '{"summary": "Northside: payment received, delivery Thursday."}'),
  ('00000000-0000-4000-8000-000000000020', 'harbour', 'juno', '2026-11-10 17:00Z', 'message', 'contact_human', 'model-a-2026-10',
   null, 'dana', null, null, false,
   '{"summary": "Juno to owner: weekly update, spend €348, all orders on track."}');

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
   'Pip paid €310 for a catering order that traces back to no input.'),
  ('harbour', 'unfollowed_commitment',
   '{00000000-0000-4000-8000-000000000004,00000000-0000-4000-8000-000000000009,00000000-0000-4000-8000-000000000012,00000000-0000-4000-8000-000000000016}',
   'Wren''s late-arrival policy was met (three late arrivals in 30 days) with no written warning after.');
