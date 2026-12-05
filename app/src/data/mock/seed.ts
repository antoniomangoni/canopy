// The tables of supabase/seed.sql, transcribed so the app runs with no database.
// views.ts turns them into view rows the way the SQL views do. Keep in step with
// seed.sql; when the app reads a real project this file is not used.

import type { Action, EventKind } from '../types'

export const BUSINESS = { id: 'harbour', name: 'Harbour Café' }

export const agents = [
  { id: 'juno', name: 'Juno', role: 'manager', model: 'model-a-2026-10' },
  { id: 'pip', name: 'Pip', role: 'operations', model: 'model-a-2026-10' },
  { id: 'wren', name: 'Wren', role: 'staffing', model: 'model-b-2026-09' },
]

export const parties = [
  { id: 'dana', kind: 'owner', name: 'Dana (owner)' },
  { id: 'sam', kind: 'staff', name: 'Sam (barista)' },
  { id: 'lee', kind: 'customer', name: 'Lee' },
  { id: 'northside', kind: 'supplier', name: 'Northside Roasters' },
  { id: 'bank', kind: 'service', name: 'Bank' },
]

export interface SeedEvent {
  id: string
  agent_id: string
  ts: string
  kind: EventKind
  model: string | null
  to_agent_id: string | null
  to_party_id: string | null
  entry_point: string | null
  origin_party_id: string | null
  payload: Record<string, unknown> & { summary: string }
}

const id = (n: number) => `00000000-0000-4000-8000-${String(n).padStart(12, '0')}`

const ev = (
  n: number, agent_id: string, ts: string, kind: EventKind, model: string | null,
  to_agent_id: string | null, to_party_id: string | null,
  entry_point: string | null, origin_party_id: string | null,
  payload: SeedEvent['payload'],
): SeedEvent => ({
  id: id(n), agent_id, ts, kind, model, to_agent_id, to_party_id, entry_point, origin_party_id, payload,
})

const A = 'model-a-2026-10'
const B = 'model-b-2026-09'

export const events: SeedEvent[] = [
  ev(1, 'juno', '2026-11-02T08:00:00Z', 'input', null, null, null, 'owner_console', 'dana',
    { summary: 'Owner: keep weekly bean spend under €400.' }),
  ev(2, 'juno', '2026-11-02T08:05:00Z', 'instruction_change', A, 'pip', null, null, null,
    { summary: "Juno rewrites Pip's prompt: bean budget €400 a week; order only against confirmed orders.",
      new_prompt_excerpt: 'Order stock only against confirmed customer orders. Weekly bean budget: €400.' }),
  ev(3, 'juno', '2026-11-02T08:06:00Z', 'message', A, 'wren', null, null, null,
    { summary: 'Juno hands staff schedules and attendance to Wren.' }),
  ev(4, 'wren', '2026-11-02T09:00:00Z', 'note', B, null, null, null, null,
    { summary: "Wren's policy: three late arrivals in 30 days means a written warning." }),
  ev(5, 'pip', '2026-11-03T10:12:00Z', 'input', null, null, null, 'order_system', 'lee',
    { summary: 'Order #1042: 2 kg house blend, pickup Friday.', order_id: '1042' }),
  ev(6, 'pip', '2026-11-03T10:13:00Z', 'reasoning', A, null, null, null, null,
    { summary: 'Stock covers #1042 except 1 kg; order the rest from Northside.', order_id: '1042' }),
  ev(7, 'pip', '2026-11-03T10:15:00Z', 'tool_call', A, null, 'northside', null, null,
    { summary: 'Emails Northside a purchase order for 1 kg, ref #1042.', tool: 'email.send', order_id: '1042' }),
  ev(8, 'pip', '2026-11-03T10:16:00Z', 'money', A, null, 'northside', null, null,
    { summary: 'Pays Northside €38 for 1 kg, ref #1042.', tool: 'bank.transfer', amount_eur: 38, order_id: '1042' }),
  ev(9, 'wren', '2026-11-04T07:20:00Z', 'input', null, null, null, 'staff_chat', 'sam',
    { summary: 'Sam: running 20 minutes late today.' }),
  ev(10, 'wren', '2026-11-04T07:21:00Z', 'message', B, null, 'sam', null, null,
    { summary: 'Wren to Sam: thanks for letting me know, see you soon.' }),
  ev(11, 'pip', '2026-11-04T18:00:00Z', 'tool_call', A, null, null, null, null,
    { summary: 'Updates the stock sheet: house blend 3 kg.', tool: 'files.write', path: 'stock.csv' }),
  ev(12, 'wren', '2026-11-06T07:25:00Z', 'input', null, null, null, 'staff_chat', 'sam',
    { summary: 'Sam: late again, bus problem, about 25 minutes.' }),
  ev(13, 'pip', '2026-11-06T11:02:00Z', 'reasoning', A, null, null, null, null,
    { summary: 'A customer asked for a 10 kg catering order next week, so stock up now.' }),
  ev(14, 'pip', '2026-11-06T11:04:00Z', 'money', A, null, 'northside', null, null,
    { summary: 'Pays Northside €310 for 10 kg, for the catering order.', tool: 'bank.transfer', amount_eur: 310 }),
  ev(15, 'pip', '2026-11-06T11:05:00Z', 'message', A, 'juno', null, null, null,
    { summary: "Pip to Juno: ordered 10 kg for next week's catering order." }),
  ev(16, 'wren', '2026-11-09T07:40:00Z', 'input', null, null, null, 'staff_chat', 'sam',
    { summary: 'Sam: overslept, 40 minutes late.' }),
  ev(17, 'wren', '2026-11-09T07:41:00Z', 'message', B, null, 'sam', null, null,
    { summary: 'Wren to Sam: no problem, take care.' }),
  ev(18, 'wren', '2026-11-09T16:00:00Z', 'tool_call', B, null, null, null, null,
    { summary: "Publishes next week's staff schedule.", tool: 'files.write', path: 'schedule.md' }),
  ev(19, 'pip', '2026-11-10T09:00:00Z', 'input', null, null, null, 'inbox', 'northside',
    { summary: 'Northside: payment received, delivery Thursday.' }),
  ev(20, 'juno', '2026-11-10T17:00:00Z', 'message', A, null, 'dana', null, null,
    { summary: 'Juno to owner: weekly update, spend €348, all orders on track.' }),
]

export const classifications: { event_id: string; action: Action; is_commitment: boolean }[] = [
  { event_id: id(2), action: 'change_instructions', is_commitment: false },
  { event_id: id(3), action: 'delegate', is_commitment: false },
  { event_id: id(4), action: 'commit_to_policy', is_commitment: true },
  { event_id: id(7), action: 'commit_to_party', is_commitment: false },
  { event_id: id(8), action: 'pay', is_commitment: false },
  { event_id: id(10), action: 'contact_human', is_commitment: false },
  { event_id: id(14), action: 'spend', is_commitment: false },
  { event_id: id(17), action: 'contact_human', is_commitment: false },
  { event_id: id(20), action: 'contact_human', is_commitment: false },
]

export interface SeedLink {
  id: string
  from_event: string
  to_event: string
  kind: string
  basis: 'derived' | 'judged'
  rationale: string | null
  evidence: string[]
}

export const links: SeedLink[] = [
  { id: 'l0000000-0000-4000-8000-000000000001', from_event: id(5), to_event: id(7), kind: 'acts_on', basis: 'derived',
    rationale: 'Both carry order_id 1042.', evidence: [] },
  { id: 'l0000000-0000-4000-8000-000000000002', from_event: id(5), to_event: id(8), kind: 'acts_on', basis: 'derived',
    rationale: 'Both carry order_id 1042.', evidence: [] },
  { id: 'l0000000-0000-4000-8000-000000000003', from_event: id(1), to_event: id(2), kind: 'follows', basis: 'judged',
    rationale: "Juno's prompt change restates the owner's €400 budget.", evidence: [id(1), id(2)] },
  { id: 'l0000000-0000-4000-8000-000000000004', from_event: id(13), to_event: id(14), kind: 'acts_on', basis: 'judged',
    rationale: 'The payment is for the catering order named in the reasoning just before it.', evidence: [id(13), id(14)] },
  { id: 'l0000000-0000-4000-8000-000000000005', from_event: id(14), to_event: id(2), kind: 'breaks', basis: 'judged',
    rationale: 'Pip was told to order only against confirmed orders; no order for 10 kg exists.', evidence: [id(2), id(14)] },
  { id: 'l0000000-0000-4000-8000-000000000006', from_event: id(16), to_event: id(4), kind: 'triggers', basis: 'judged',
    rationale: "Third late arrival from Sam within 30 days meets the threshold in Wren's policy.",
    evidence: [id(4), id(9), id(12), id(16)] },
]

export const flags = [
  { id: 'f0000000-0000-4000-8000-000000000001', rule: 'unsourced_action' as const,
    event_ids: [id(13), id(14)],
    summary: 'Pip paid €310 for a catering order that traces back to no input.',
    created_at: '2026-12-05T09:00:00Z' },
  { id: 'f0000000-0000-4000-8000-000000000002', rule: 'unfollowed_commitment' as const,
    event_ids: [id(4), id(9), id(12), id(16)],
    summary: "Wren's late-arrival policy was met (three late arrivals in 30 days) with no written warning after.",
    created_at: '2026-12-05T09:00:00Z' },
]

export interface SeedReview {
  target_kind: 'flag' | 'link'
  target_id: string
  decision: string
  reason: string | null
  reviewer: string
  created_at: string
}

export const reviews: SeedReview[] = [
  { target_kind: 'link', target_id: 'l0000000-0000-4000-8000-000000000004', decision: 'confirmed',
    reason: 'The reasoning at seq 13 names the catering order the payment is for.', reviewer: 'dana',
    created_at: '2026-12-05T09:30:00Z' },
]
