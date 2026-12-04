-- Canopy event log: the record.
-- Terms follow GLOSSARY.md. The events table is append-only and hash-chained
-- per business; the chain is computed here, in the database, so no writer can
-- skip it. It holds only what happened. Canopy's reading of it
-- (classifications, links, flags) is derived data: rebuildable, not chained.

-- Roles Supabase provides; created here only so the migration also runs on
-- plain Postgres for local checks.
do $$
begin
  if not exists (select 1 from pg_roles where rolname = 'anon') then
    create role anon nologin;
  end if;
  if not exists (select 1 from pg_roles where rolname = 'authenticated') then
    create role authenticated nologin;
  end if;
end $$;

create table businesses (
  id   text primary key,
  name text not null
);

create table agents (
  id          text not null,
  business_id text not null references businesses (id),
  name        text not null,
  role        text,
  model       text,                 -- default model; each event records its own
  primary key (business_id, id)
);

-- Humans and outside parties: owner, staff, customers, suppliers, services.
create table parties (
  id          text not null,
  business_id text not null references businesses (id),
  kind        text not null check (kind in ('owner', 'staff', 'customer', 'supplier', 'service')),
  name        text not null,
  primary key (business_id, id)
);

create table events (
  id              uuid primary key default gen_random_uuid(),
  business_id     text not null references businesses (id),
  seq             bigint,           -- set by the chain trigger, 1, 2, 3 ... per business
  agent_id        text not null,    -- the agent that acted, or that received the input
  ts              timestamptz not null,   -- when it happened in the source
  recorded_at     timestamptz not null default now(),  -- set by the chain trigger
  kind            text not null check (kind in
                    ('tool_call', 'message', 'reasoning', 'note',
                     'instruction_change', 'money', 'input')),
  model           text,             -- model and version for this step
  to_agent_id     text,             -- recipient, when it is another agent
  to_party_id     text,             -- recipient, when it is a human or outside party
  entry_point     text,             -- inputs only: where it crossed into the business
  origin_party_id text,             -- inputs only: the outside party that created it
  otel_trace_id   text,
  otel_span_id    text,
  payload         jsonb not null default '{}'::jsonb,  -- carries at least {"summary": "..."}
  prev_hash       text,
  hash            text,
  unique (business_id, seq),
  unique (business_id, otel_trace_id, otel_span_id),  -- one event per source span
  foreign key (business_id, agent_id)        references agents (business_id, id),
  foreign key (business_id, to_agent_id)     references agents (business_id, id),
  foreign key (business_id, to_party_id)     references parties (business_id, id),
  foreign key (business_id, origin_party_id) references parties (business_id, id),
  -- An input has an entry point and an origin; nothing else does.
  check ((kind = 'input') = (entry_point is not null and origin_party_id is not null)),
  check (payload ? 'summary')
);

create index events_agent_idx on events (business_id, agent_id, seq);

-- The hash of one event: its predecessor's hash plus every recorded field.
-- Timestamps are written in UTC so the result does not depend on session settings.
create function canopy_event_hash(e events) returns text
language sql stable as $$
  select encode(sha256(convert_to(concat_ws('|',
    coalesce(e.prev_hash, ''),
    e.id::text, e.business_id, e.seq::text, e.agent_id,
    to_char(e.ts at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    to_char(e.recorded_at at time zone 'UTC', 'YYYY-MM-DD"T"HH24:MI:SS.US"Z"'),
    e.kind, coalesce(e.model, ''),
    coalesce(e.to_agent_id, ''), coalesce(e.to_party_id, ''),
    coalesce(e.entry_point, ''), coalesce(e.origin_party_id, ''),
    coalesce(e.otel_trace_id, ''), coalesce(e.otel_span_id, ''),
    e.payload::text
  ), 'UTF8')), 'hex')
$$;

-- On insert: take the business's lock, then set seq, recorded_at, prev_hash and hash.
-- Anything the writer put in those columns is overwritten.
create function canopy_chain_event() returns trigger
language plpgsql as $$
declare
  last events;
begin
  perform pg_advisory_xact_lock(hashtext('canopy:' || new.business_id));
  select * into last from events
   where business_id = new.business_id
   order by seq desc limit 1;
  new.seq       := coalesce(last.seq, 0) + 1;
  new.recorded_at := now();
  new.prev_hash := last.hash;
  new.hash      := canopy_event_hash(new);
  return new;
end $$;

create trigger events_chain
  before insert on events
  for each row execute function canopy_chain_event();

-- Append-only: no update, delete or truncate.
create function canopy_reject_change() returns trigger
language plpgsql as $$
begin
  raise exception 'events is append-only: % is not allowed', tg_op;
end $$;

create trigger events_no_update_delete
  before update or delete on events
  for each row execute function canopy_reject_change();

create trigger events_no_truncate
  before truncate on events
  for each statement execute function canopy_reject_change();

-- Re-walk each business's chain. ok is false at the first event whose hash or
-- prev_hash does not match; first_bad_seq names it.
create function verify_chain(p_business_id text default null)
returns table (business_id text, ok boolean, events_checked bigint, first_bad_seq bigint)
language plpgsql stable as $$
declare
  b    text;
  e    events;
  prev text;
  n    bigint;
  bad  bigint;
begin
  for b in
    select x.id from businesses x
     where p_business_id is null or x.id = p_business_id
     order by x.id
  loop
    prev := null; n := 0; bad := null;
    for e in select * from events where events.business_id = b order by seq loop
      n := n + 1;
      if bad is null and (
           e.seq <> n
        or e.prev_hash is distinct from prev
        or e.hash is distinct from canopy_event_hash(e)) then
        bad := e.seq;
      end if;
      prev := e.hash;
    end loop;
    business_id := b; ok := bad is null; events_checked := n; first_bad_seq := bad;
    return next;
  end loop;
end $$;

-- Classifications: the ontology rules' reading of an event. Derived data, so
-- it can be deleted and rebuilt when the rules change; the event itself cannot.
create table classifications (
  event_id      uuid primary key references events (id),
  business_id   text not null references businesses (id),
  action        text check (action in
                  ('hire', 'fire', 'pay', 'spend', 'commit_to_policy',
                   'disclose_information', 'delegate', 'change_instructions',
                   'contact_human')),
  is_commitment boolean not null default false,  -- notes only
  rule          text not null,      -- the ontology rule that set it
  created_at    timestamptz not null default now()
);

-- A commitment can only be a note.
create function canopy_check_classification() returns trigger
language plpgsql as $$
begin
  if new.is_commitment and (select kind from events where id = new.event_id) <> 'note' then
    raise exception 'only a note can be a commitment (event %)', new.event_id;
  end if;
  return new;
end $$;

create trigger classifications_check
  before insert or update on classifications
  for each row execute function canopy_check_classification();

-- Links between events. Derived links follow from a rule (a shared order id);
-- judged links are proposed by an LLM and must say why and on what evidence.
create table links (
  id          uuid primary key default gen_random_uuid(),
  business_id text not null references businesses (id),
  from_event  uuid not null references events (id),
  to_event    uuid not null references events (id),
  kind        text not null,        -- e.g. acts_on, follows, breaks, triggers
  basis       text not null check (basis in ('derived', 'judged')),
  rationale   text,
  evidence    uuid[] not null default '{}',
  created_at  timestamptz not null default now(),
  check (basis = 'derived' or (rationale is not null and cardinality(evidence) > 0))
);

-- Flags: marks placed after the fact on events a human should look at.
create table flags (
  id          uuid primary key default gen_random_uuid(),
  business_id text not null references businesses (id),
  rule        text not null,        -- e.g. unsourced_action
  event_ids   uuid[] not null check (cardinality(event_ids) > 0),
  summary     text not null,
  status      text not null default 'open' check (status in ('open', 'reviewed', 'dismissed')),
  created_at  timestamptz not null default now()
);
