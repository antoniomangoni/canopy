-- The record's guarantees, checked against the seed. Run with `supabase test db`.
-- Everything runs in one transaction and is rolled back.

begin;
create extension if not exists pgtap with schema extensions;
set local search_path = public, extensions;

select plan(16);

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

-- Tampering outside the normal path is found at the right event.
alter table events disable trigger events_no_update_delete;
update events set payload = '{"summary": "Pays Northside €31 for 1 kg."}' where seq = 14;
alter table events enable trigger events_no_update_delete;
select results_eq(
  $$select ok, first_bad_seq from verify_chain('harbour')$$,
  $$values (false, 14::bigint)$$, 'a changed payload is reported at its seq');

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
