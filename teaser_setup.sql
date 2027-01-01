-- Tables for the "Try Otis" teaser page (try_otis.py). Run training_setup.sql first. Safe to run more than once. It only adds things.
-- Access: only the server-side key and people signed in to the Supabase dashboard can read these.

-- 1. One row per invited child: the parent's contact email and what they agreed to.
create table if not exists public.teaser_children (
  student_id       text primary key references public.student_profiles (student_id) on update cascade on delete cascade,
  parent_email     text not null,
  consent_version  text not null,                     -- which wording they agreed to (CONSENT_VERSION in try_otis.py)
  consented_at     timestamptz not null default now(),
  training_consent boolean not null default false,    -- a separate choice: may marked pieces be kept to train Otis?
  marks_day        date,                              -- for the daily limit
  marks_count      integer not null default 0,
  created_at       timestamptz not null default now()
);

-- 2. Parents who want one email when the full app is live. Only email rows where confirmed_at is filled in.
create table if not exists public.launch_notify (
  id            uuid primary key default gen_random_uuid(),
  email         text not null unique,
  confirmed_at  timestamptz,
  created_at    timestamptz not null default now()
);

alter table public.teaser_children enable row level security;
alter table public.launch_notify enable row level security;
revoke all on public.teaser_children, public.launch_notify from anon, authenticated;
grant select, insert, update, delete on public.teaser_children, public.launch_notify to service_role;
