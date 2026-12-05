-- The record's guarantees, checked against the seed. Run with `supabase test db`.
-- Everything runs in one transaction and is rolled back.

begin;
create extension if not exists pgtap with schema extensions;
set local search_path = public, extensions;

select plan(51);

-- The seed's chain is intact.
select results_eq(
  $$select ok, events_checked, first_bad_seq from verify_chain('harbour')$$,
  $$values (true, 20::bigint, null::bigint)$$,
  'seed chain verifies');

-- Append-only.
select throws_like(
  $$update events set payload = '{"summary": "x"}' where seq = 14$$,
  '%append-only%', 'update on events is refused');
select throws_like(
  $$delete from events where seq = 14$$,
  '%append-only%', 'delete on events is refused');
select throws_like(
  $$truncate events cascade$$,
  '%append-only%', 'truncate on events is refused');

-- A writer cannot choose seq, hash, prev_hash or recorded_at.
insert into events (id, business_id, agent_id, ts, kind, payload, seq, prev_hash, hash, recorded_at)
values ('00000000-0000-4000-8000-0000000000ff', 'harbour', 'pip', '2026-11-11 09:00Z', 'reasoning',
        '{"summary": "forged"}', 999, 'forged', 'forged', '2000-01-01');
select is((select seq from events where id = '00000000-0000-4000-8000-0000000000ff'),
          21::bigint, 'forged seq is overwritten');
select is((select prev_hash from events where seq = 21),
          (select hash from events where seq = 20), 'prev_hash links to the previous event');
select isnt((select hash from events where seq = 21), 'forged', 'forged hash is overwritten');
select isnt((select recorded_at from events where seq = 21), '2000-01-01'::timestamptz,
            'forged recorded_at is overwritten');
select results_eq(
  $$select ok, events_checked from verify_chain('harbour')$$,
  $$values (true, 21::bigint)$$, 'chain still verifies after an append');

-- The canonical hash: no field can shift into its neighbour, and null is not ''.
select isnt(
  canopy_event_hash(jsonb_populate_record(null::events,
    '{"id": "00000000-0000-4000-8000-000000000001", "business_id": "x", "seq": 1, "agent_id": "a",
      "ts": "2026-01-01Z", "recorded_at": "2026-01-01Z", "kind": "note",
      "to_agent_id": "a|b", "to_party_id": "c", "payload": {"summary": "s"}}')),
  canopy_event_hash(jsonb_populate_record(null::events,
    '{"id": "00000000-0000-4000-8000-000000000001", "business_id": "x", "seq": 1, "agent_id": "a",
      "ts": "2026-01-01Z", "recorded_at": "2026-01-01Z", "kind": "note",
      "to_agent_id": "a", "to_party_id": "b|c", "payload": {"summary": "s"}}')),
  'a pipe in a field no longer collides with a field shift');
select isnt(
  canopy_event_hash(jsonb_populate_record(null::events,
    '{"id": "00000000-0000-4000-8000-000000000001", "business_id": "x", "seq": 1, "agent_id": "a",
      "ts": "2026-01-01Z", "recorded_at": "2026-01-01Z", "kind": "note", "model": null,
      "payload": {"summary": "s"}}')),
  canopy_event_hash(jsonb_populate_record(null::events,
    '{"id": "00000000-0000-4000-8000-000000000001", "business_id": "x", "seq": 1, "agent_id": "a",
      "ts": "2026-01-01Z", "recorded_at": "2026-01-01Z", "kind": "note", "model": "",
      "payload": {"summary": "s"}}')),
  'a null field and an empty one hash differently');

-- Heads: the seed's flags pinned the head they saw, and it is still in the chain.
select is((select count(*) from flags
            where head_hash = (select hash from events where business_id = 'harbour' and seq = 20)),
          2::bigint, 'the seed flags pinned the head at seq 20');
select is((select heads_ok from v_chain_status where business_id = 'harbour'), true,
          'every pinned head is in the chain while the log only grows');
select ok(head_existed('harbour', (select hash from events where business_id = 'harbour' and seq = 3)),
          'an earlier head is still a head the chain has had');

-- Rows that name events must name events of their own business.
insert into businesses (id, name) values ('other', 'Other');
insert into agents (business_id, id, name, role) values ('other', 'otto', 'Otto', 'manager');
insert into events (id, business_id, agent_id, ts, kind, payload)
values ('00000000-0000-4000-8000-0000000000aa', 'other', 'otto', now(), 'note', '{"summary": "elsewhere"}');
select throws_ok(
  $$insert into flags (business_id, rule, event_ids, summary)
    values ('harbour', 'x', '{00000000-0000-4000-8000-0000000000aa}', 'x')$$,
  '23503', null, 'a flag naming another business''s event is refused');
select throws_ok(
  $$insert into flags (business_id, rule, event_ids, summary)
    values ('harbour', 'x', '{00000000-0000-4000-8000-0000000000bb}', 'x')$$,
  '23503', null, 'a flag naming a missing event is refused');
select throws_ok(
  $$insert into links (business_id, from_event, to_event, kind, basis, rationale, evidence)
    values ('harbour', '00000000-0000-4000-8000-000000000013', '00000000-0000-4000-8000-000000000014',
            'acts_on', 'judged', 'r', '{00000000-0000-4000-8000-0000000000aa}')$$,
  '23503', null, 'a link whose evidence is another business''s event is refused');
select throws_ok(
  $$insert into classifications (event_id, business_id, rule)
    values ('00000000-0000-4000-8000-0000000000aa', 'harbour', 'x')$$,
  '23503', null, 'a classification of another business''s event is refused');

-- Reviews: the frontend's one write, through review(); append-only.
set local role anon;
select throws_ok(
  $$insert into reviews (business_id, target_kind, target_id, decision, reviewer)
    select 'harbour', 'flag', id, 'reviewed', 'dana' from flags limit 1$$,
  '42501', null, 'anon cannot insert reviews directly');
select throws_ok(
  $$select review('flag', (select id from flags where rule = 'unsourced_action'), 'dismissed', '  ', 'dana')$$,
  '23514', null, 'a dismissal without a reason is refused');
select throws_ok(
  $$select review('link', (select id from links limit 1), 'reviewed', null, 'dana')$$,
  '23514', null, 'a link is confirmed or dismissed, not reviewed');
select throws_ok(
  $$select review('flag', '00000000-0000-4000-8000-0000000000bb', 'reviewed', null, 'dana')$$,
  '23503', null, 'a review of a missing flag is refused');
select is((select (review('flag', (select id from flags where rule = 'unsourced_action'),
                          'reviewed', 'Asked Pip; no catering order exists.', 'dana')).decision),
          'reviewed', 'anon can review a flag through review()');
select is((select status from v_flags where rule = 'unsourced_action'), 'reviewed',
          'v_flags shows the latest review as the status');
select is((select last_review->>'reviewer' from v_flags where rule = 'unsourced_action'), 'dana',
          'v_flags shows who reviewed it');
reset role;
select is((select head_hash from reviews order by id desc limit 1), canopy_head('harbour'),
          'a review pins the head it saw');
select throws_like(
  $$update reviews set decision = 'dismissed', reason = 'x'$$,
  '%append-only%', 'update on reviews is refused');
select throws_like(
  $$delete from reviews$$,
  '%append-only%', 'delete on reviews is refused');
select results_eq(
  $$select from_seq, to_seq, status from v_links where basis = 'judged' order by from_seq$$,
  $$values (1::bigint, 2::bigint, 'suggested'), (13, 14, 'confirmed'), (14, 2, 'suggested'), (16, 4, 'suggested')$$,
  'a judged link is suggested until a person confirms it');

-- Tampering outside the normal path is found at the right event.
alter table events disable trigger events_no_update_delete;
update events set payload = '{"summary": "Pays Northside €31 for 1 kg."}' where seq = 14;
alter table events enable trigger events_no_update_delete;
select results_eq(
  $$select ok, first_bad_seq from verify_chain('harbour')$$,
  $$values (false, 14::bigint)$$, 'a changed payload is reported at its seq');

-- A forger who re-chains everything after the edit passes verify_chain(),
-- but every head pinned before the edit is gone.
alter table events disable trigger events_no_update_delete;
do $$
declare r record;
begin
  for r in select id, seq from events where business_id = 'harbour' and seq >= 14 order by seq loop
    update events set prev_hash = (select hash from events where business_id = 'harbour' and seq = r.seq - 1)
     where id = r.id;
    update events e set hash = canopy_event_hash(e) where e.id = r.id;
  end loop;
end $$;
alter table events enable trigger events_no_update_delete;
select results_eq(
  $$select ok, first_bad_seq from verify_chain('harbour')$$,
  $$values (true, null::bigint)$$, 'a re-chained log passes verify_chain()');
select is((select heads_ok from v_chain_status where business_id = 'harbour'), false,
          'a re-chained log loses the heads it had pinned');
select is((select count(*) from missing_heads('harbour') where source = 'flags'), 2::bigint,
          'both seed flags name a head the chain no longer has');

-- Schema rules.
select throws_ok(
  $$insert into events (business_id, agent_id, ts, kind, entry_point, payload)
    values ('harbour', 'pip', now(), 'input', 'inbox', '{"summary": "no origin"}')$$,
  '23514', null, 'an input without an origin is refused');
select throws_ok(
  $$insert into links (business_id, from_event, to_event, kind, basis)
    values ('harbour', '00000000-0000-4000-8000-000000000013',
            '00000000-0000-4000-8000-000000000014', 'acts_on', 'judged')$$,
  '23514', null, 'a judged link without rationale and evidence is refused');
select throws_ok(
  $$insert into events (business_id, agent_id, ts, kind, otel_trace_id, otel_span_id, payload)
    values ('harbour', 'pip', now(), 'reasoning', 't1', 's1', '{"summary": "a"}'),
           ('harbour', 'pip', now(), 'reasoning', 't1', 's1', '{"summary": "b"}')$$,
  '23505', null, 'the same source span cannot be ingested twice');
select throws_like(
  $$insert into classifications (event_id, business_id, is_commitment, rule)
    values ('00000000-0000-4000-8000-000000000014', 'harbour', true, 'test')$$,
  '%only a note%', 'only a note can be a commitment');

select is((select action from v_trace where business_id = 'harbour' and seq = 7), 'commit_to_party',
          'a purchase order to a supplier reads as commit_to_party');
select throws_ok(
  $$insert into classifications (event_id, business_id, action, rule)
    values ('00000000-0000-4000-8000-000000000011', 'harbour', 'bribe', 'test')$$,
  '23514', null, 'an action outside the ontology is refused');

-- ingest_events(): appends in array order, skips what is loaded, counts late rows,
-- and writes only the mapped columns. The log's latest ts is now 2026-11-11 09:00Z.
select results_eq(
  $$select inserted, late from ingest_events('harbour', '[
    {"otel_trace_id": "it", "otel_span_id": "a", "agent_id": "pip", "ts": "2026-11-12T09:00:00Z",
     "kind": "reasoning", "payload": {"summary": "a"},
     "seq": 999, "hash": "forged", "prev_hash": "forged", "recorded_at": "2000-01-01T00:00:00Z",
     "id": "00000000-0000-4000-8000-0000000000ee", "business_id": "other"},
    {"otel_trace_id": "it", "otel_span_id": "b", "agent_id": "pip", "ts": "2026-11-12T10:00:00Z",
     "kind": "message", "to_party_id": "dana", "model": "m", "payload": {"summary": "b"}},
    {"otel_trace_id": "it", "otel_span_id": "c", "agent_id": "pip", "ts": "2026-11-01T08:00:00Z",
     "kind": "note", "payload": {"summary": "c"}}]'::jsonb)$$,
  $$values (3, 1)$$, 'ingest_events inserts a batch and counts the row older than the log as late');
select results_eq(
  $$select otel_span_id, seq from events where business_id = 'harbour' and otel_trace_id = 'it' order by seq$$,
  $$values ('a', 22::bigint), ('b', 23::bigint), ('c', 24::bigint)$$,
  'ingest_events inserts in array order');
select results_eq(
  $$select inserted, late from ingest_events('harbour', '[
    {"otel_trace_id": "it", "otel_span_id": "a", "agent_id": "pip", "ts": "2026-11-12T09:00:00Z",
     "kind": "reasoning", "payload": {"summary": "a again"}}]'::jsonb)$$,
  $$values (0, 0)$$, 'a span already loaded is skipped');
select results_eq(
  $$select business_id, id = '00000000-0000-4000-8000-0000000000ee', hash = 'forged',
           prev_hash = (select hash from events where business_id = 'harbour' and seq = 21),
           recorded_at > '2001-01-01'
      from events where otel_trace_id = 'it' and otel_span_id = 'a'$$,
  $$values ('harbour', false, false, true, true)$$,
  'forged business_id, id, seq, hash, prev_hash and recorded_at keys are ignored');
select results_eq(
  $$select ok, events_checked from verify_chain('harbour')$$,
  $$values (true, 24::bigint)$$, 'the chain verifies after ingest_events');
select throws_ok(
  $$select * from ingest_events('harbour', '[{"otel_span_id": "x", "agent_id": "pip",
    "ts": "2026-11-12T09:00:00Z", "kind": "note", "payload": {"summary": "x"}}]'::jsonb)$$,
  '23502', null, 'ingest_events refuses a row without a trace id');
select throws_ok(
  $$select * from ingest_events('harbour', '[{"otel_trace_id": "it", "otel_span_id": " ",
    "agent_id": "pip", "ts": "2026-11-12T09:00:00Z", "kind": "note", "payload": {"summary": "x"}}]'::jsonb)$$,
  '23502', null, 'ingest_events refuses a blank span id');
select ok(not has_function_privilege('anon', 'ingest_events(text, jsonb)', 'execute'),
          'anon cannot execute ingest_events');
select ok(not has_function_privilege('authenticated', 'ingest_events(text, jsonb)', 'execute'),
          'authenticated cannot execute ingest_events');
select ok(has_function_privilege('service_role', 'ingest_events(text, jsonb)', 'execute'),
          'service_role can execute ingest_events');

-- The frontend's role reads and cannot write.
set local role anon;
select throws_ok(
  $$insert into flags (business_id, rule, event_ids, summary)
    values ('harbour', 'x', '{00000000-0000-4000-8000-000000000001}', 'x')$$,
  '42501', null, 'anon cannot insert flags');
select throws_ok(
  $$insert into classifications (event_id, business_id, rule)
    values ('00000000-0000-4000-8000-000000000001', 'harbour', 'x')$$,
  '42501', null, 'anon cannot insert classifications');
reset role;

select * from finish();
rollback;
