-- Lessons from provenance-notebook, in four parts:
--   A. The event hash is taken over a canonical JSON object instead of fields
--      joined with '|', so no field value can shift into its neighbour.
--   B. Reviews: an owner's decision on a flag or link is a new, append-only row
--      beside the record, never an edit. The frontend writes one through review().
--   C. Heads: flags, links and reviews pin the chain head they saw. A rewritten
--      and re-chained log still passes verify_chain(), but those heads vanish.
--   D. Rows that name events must name events of their own business.

-- A. Canonical event hash ------------------------------------------------------

-- Postgres renders jsonb with keys ordered by length then bytes, and ", " and
-- ": " as separators. canopy.verify.jsonb_text reproduces that in Python.
create or replace function canopy_event_hash(e events) returns text
language sql stable as $$
  select encode(sha256(convert_to(jsonb_build_object(
    'v',               2,
    'prev_hash',       e.prev_hash,
    'id',              e.id,
    'business_id',     e.business_id,
    'seq',             e.seq,
    'agent_id',        e.agent_id,
    'ts',              to_char(e.ts at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    'recorded_at',     to_char(e.recorded_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    'kind',            e.kind,
    'model',           e.model,
    'to_agent_id',     e.to_agent_id,
    'to_party_id',     e.to_party_id,
    'entry_point',     e.entry_point,
    'origin_party_id', e.origin_party_id,
    'otel_trace_id',   e.otel_trace_id,
    'otel_span_id',    e.otel_span_id,
    'payload',         e.payload
  )::text, 'UTF8')), 'hex')
$$;

-- How Postgres writes a jsonb value, so a client can test its own rendering.
create function canopy_jsonb_text(j jsonb) returns text
language sql immutable as $$ select j::text $$;

-- The append-only refusal names the table, now that it guards more than events.
create or replace function canopy_reject_change() returns trigger
language plpgsql as $$
begin
  raise exception '% is append-only: % is not allowed', tg_table_name, tg_op;
end $$;

-- D. References to events stay inside the business ------------------------------

-- Postgres has no foreign keys on array elements; this is the stand-in.
create function canopy_check_event_refs(p_business_id text, p_ids uuid[], p_what text)
returns void language plpgsql stable as $$
declare
  missing uuid;
begin
  select i into missing from unnest(p_ids) i
   where not exists (select 1 from events e where e.id = i and e.business_id = p_business_id)
   limit 1;
  if found then
    raise exception '% names event %, which is not an event of business %',
      p_what, missing, p_business_id using errcode = '23503';
  end if;
end $$;

create function canopy_check_classification_refs() returns trigger
language plpgsql as $$
begin
  perform canopy_check_event_refs(new.business_id, array[new.event_id], 'classification');
  return new;
end $$;

create function canopy_check_link_refs() returns trigger
language plpgsql as $$
begin
  perform canopy_check_event_refs(new.business_id,
    array[new.from_event, new.to_event] || new.evidence, 'link');
  return new;
end $$;

create function canopy_check_flag_refs() returns trigger
language plpgsql as $$
begin
  perform canopy_check_event_refs(new.business_id, new.event_ids, 'flag');
  return new;
end $$;

create trigger classifications_refs before insert or update on classifications
  for each row execute function canopy_check_classification_refs();
create trigger links_refs before insert or update on links
  for each row execute function canopy_check_link_refs();
create trigger flags_refs before insert or update on flags
  for each row execute function canopy_check_flag_refs();

-- C. Heads -----------------------------------------------------------------------

-- The business's head: the hash of its latest event, null before the first.
create function canopy_head(p_business_id text) returns text
language sql stable as $$
  select hash from events where business_id = p_business_id order by seq desc limit 1
$$;

-- True if the business's chain has an event with this hash. Every head the chain
-- has had stays true while the log only grows; a rewrite makes it false.
create function head_existed(p_business_id text, p_hash text) returns boolean
language sql stable as $$
  select exists (select 1 from events where business_id = p_business_id and hash = p_hash)
$$;

-- On insert, pin the head the row saw. Anything the writer put there is overwritten.
create function canopy_pin_head() returns trigger
language plpgsql as $$
begin
  new.head_hash := canopy_head(new.business_id);
  return new;
end $$;

alter table flags add column head_hash text;
alter table links add column head_hash text;

create trigger flags_pin_head before insert on flags
  for each row execute function canopy_pin_head();
create trigger links_pin_head before insert on links
  for each row execute function canopy_pin_head();

-- B. Reviews ---------------------------------------------------------------------

-- A person's decision on a flag or a link. Flags are reviewed or dismissed; links
-- are confirmed or dismissed (a judged link stays suggested until confirmed).
-- A dismissal must say why. The latest review is the current status.
create table reviews (
  id          bigint generated always as identity primary key,
  business_id text not null references businesses (id),
  target_kind text not null check (target_kind in ('flag', 'link')),
  target_id   uuid not null,
  decision    text not null,
  reason      text,
  reviewer    text not null check (btrim(reviewer) <> ''),
  head_hash   text,
  created_at  timestamptz not null default now(),
  check ((target_kind = 'flag' and decision in ('reviewed', 'dismissed'))
      or (target_kind = 'link' and decision in ('confirmed', 'dismissed'))),
  check (decision <> 'dismissed' or btrim(coalesce(reason, '')) <> '')
);

create index reviews_target_idx on reviews (target_kind, target_id, id desc);

-- The target must exist in the review's business; the time is the database's.
create function canopy_check_review() returns trigger
language plpgsql as $$
begin
  if (new.target_kind = 'flag' and not exists
        (select 1 from flags where id = new.target_id and business_id = new.business_id))
  or (new.target_kind = 'link' and not exists
        (select 1 from links where id = new.target_id and business_id = new.business_id)) then
    raise exception 'review names % %, which is not a % of business %',
      new.target_kind, new.target_id, new.target_kind, new.business_id using errcode = '23503';
  end if;
  new.created_at := now();
  return new;
end $$;

create trigger reviews_check before insert on reviews
  for each row execute function canopy_check_review();
create trigger reviews_pin_head before insert on reviews
  for each row execute function canopy_pin_head();
create trigger reviews_no_update_delete before update or delete on reviews
  for each row execute function canopy_reject_change();
create trigger reviews_no_truncate before truncate on reviews
  for each statement execute function canopy_reject_change();

alter table reviews enable row level security;
create policy read_all on reviews for select to anon, authenticated using (true);
revoke insert, update, delete, truncate on reviews from anon, authenticated;
grant select on reviews to anon, authenticated;

-- The one write the frontend may make. The reviewer is self-declared in the
-- prototype: the anon key carries no identity.
create function review(p_target_kind text, p_target_id uuid, p_decision text,
                       p_reason text, p_reviewer text)
returns reviews language plpgsql security definer set search_path = public as $$
declare
  b text;
  r reviews;
begin
  if p_target_kind = 'flag' then
    select business_id into b from flags where id = p_target_id;
  elsif p_target_kind = 'link' then
    select business_id into b from links where id = p_target_id;
  end if;
  if b is null then
    raise exception 'no % with id %', p_target_kind, p_target_id using errcode = '23503';
  end if;
  insert into reviews (business_id, target_kind, target_id, decision, reason, reviewer)
  values (b, p_target_kind, p_target_id, p_decision, p_reason, p_reviewer)
  returning * into r;
  return r;
end $$;

revoke execute on function review(text, uuid, text, text, text) from public;
grant execute on function review(text, uuid, text, text, text) to anon, authenticated, service_role;

-- Pinned heads that are no longer in their business's chain. Empty while the
-- log has only grown.
create function missing_heads(p_business_id text default null)
returns table (business_id text, source text, row_id text, head_hash text)
language sql stable as $$
  select x.business_id, x.source, x.row_id, x.head_hash
  from (
    select f.business_id, 'flags' as source, f.id::text as row_id, f.head_hash from flags f
    union all
    select l.business_id, 'links', l.id::text, l.head_hash from links l
    union all
    select r.business_id, 'reviews', r.id::text, r.head_hash from reviews r
  ) x
  where x.head_hash is not null
    and (p_business_id is null or x.business_id = p_business_id)
    and not head_existed(x.business_id, x.head_hash)
$$;

-- Views: new columns go at the end, so the existing contract is unchanged. -------

create or replace view v_flags with (security_invoker = true) as
select
  f.id               as flag_id,
  f.business_id,
  f.rule,
  f.summary,
  coalesce((select r.decision from reviews r
             where r.target_kind = 'flag' and r.target_id = f.id
             order by r.id desc limit 1), f.status) as status,
  f.created_at,
  cardinality(f.event_ids) as event_count,
  min(t.ts)          as first_ts,
  max(t.ts)          as last_ts,
  array_agg(distinct t.agent_id)   as agent_ids,
  array_agg(distinct t.agent_name) as agent_names,
  jsonb_agg(jsonb_build_object(
      'event_id', t.event_id, 'seq', t.seq, 'ts', t.ts, 'agent_id', t.agent_id,
      'agent_name', t.agent_name, 'kind', t.kind, 'action', t.action,
      'summary', t.summary)
    order by t.seq)  as events,
  (select jsonb_build_object('decision', r.decision, 'reason', r.reason,
            'reviewer', r.reviewer, 'created_at', r.created_at, 'head_hash', r.head_hash)
     from reviews r
    where r.target_kind = 'flag' and r.target_id = f.id
    order by r.id desc limit 1) as last_review,
  f.head_hash
from flags f
join v_trace t on t.event_id = any (f.event_ids)
group by f.id;

create or replace view v_links with (security_invoker = true) as
select
  l.id               as link_id,
  l.business_id,
  l.kind,
  l.basis,
  l.rationale,
  l.evidence,
  l.from_event,
  fe.seq             as from_seq,
  fe.agent_name      as from_agent_name,
  fe.summary         as from_summary,
  l.to_event,
  te.seq             as to_seq,
  te.agent_name      as to_agent_name,
  te.summary         as to_summary,
  coalesce(lr.decision, case l.basis when 'derived' then 'confirmed' else 'suggested' end)
                     as status,
  case when lr.id is not null then jsonb_build_object('decision', lr.decision,
         'reason', lr.reason, 'reviewer', lr.reviewer, 'created_at', lr.created_at,
         'head_hash', lr.head_hash) end as last_review,
  l.head_hash
from links l
join v_trace fe on fe.event_id = l.from_event
join v_trace te on te.event_id = l.to_event
left join lateral (
  select r.* from reviews r
   where r.target_kind = 'link' and r.target_id = l.id
   order by r.id desc limit 1) lr on true;

create or replace view v_chain_status with (security_invoker = true) as
select c.*,
       canopy_head(c.business_id) as head_hash,
       not exists (select 1 from missing_heads(c.business_id)) as heads_ok
from verify_chain() c;

grant select on v_flags, v_links, v_chain_status to anon, authenticated;
grant execute on function canopy_head(text), head_existed(text, text), missing_heads(text),
  canopy_jsonb_text(jsonb) to anon, authenticated;
