-- Run once in Supabase (SQL Editor). Makes the two tables that autosave and "stay signed in" need.
-- Row security is on with no policies, so only the app's service key (SUPABASE_SERVICE_KEY) can use them.
create table if not exists student_drafts (
  student_id text primary key,
  data jsonb not null default '{}'::jsonb,
  updated_at timestamptz not null default now()
);
alter table student_drafts enable row level security;

create table if not exists student_sessions (
  token_hash text primary key,
  student_id text not null,
  expires_at timestamptz not null,
  created_at timestamptz not null default now()
);
create index if not exists student_sessions_student_idx on student_sessions (student_id);
alter table student_sessions enable row level security;
