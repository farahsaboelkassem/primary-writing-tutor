-- Checked marks and parents' permission, so Otis can learn from real writing later. Used by check_marks.py.
-- Run student_writing_setup.sql first. Safe to run more than once. It only adds things.
--
-- Access: as with student_writing, only the server-side key and people signed in to the Supabase dashboard can read these.

-- 1. Which children's writing may be used. No row, or allowed = false, means no.
create table if not exists public.training_permission (
  student_id  text primary key references public.student_profiles (student_id) on update cascade on delete cascade,
  allowed     boolean not null default false,
  updated_at  timestamptz not null default now()
);

-- 2. What the grown-up decided about each marked piece.
create table if not exists public.writing_checks (
  writing_id       bigint primary key references public.student_writing (id) on delete cascade,
  verdict          text not null check (verdict in ('agreed', 'corrected', 'not used')),
  content_score    integer not null check (content_score    between 0 and 5),
  vocabulary_score integer not null check (vocabulary_score between 0 and 3),
  grammar_score    integer not null check (grammar_score    between 0 and 7),
  structure_score  integer not null check (structure_score  between 0 and 7),
  spelling_score   integer not null check (spelling_score   between 0 and 3),
  mistakes         jsonb not null default '[]'::jsonb,   -- [{"type","wrote","better"}], as corrected
  hide_words       text not null default '',             -- real names in the piece, comma separated
  ai_marks         jsonb not null default '{}'::jsonb,   -- what Otis gave, to measure how often Otis is right
  checked_at       timestamptz not null default now()
);

alter table public.training_permission enable row level security;
alter table public.writing_checks enable row level security;
revoke all on public.training_permission, public.writing_checks from anon, authenticated;
grant select, insert, update, delete on public.training_permission, public.writing_checks to service_role;

-- 3. The only pieces that may be used: checked, not turned down, and with permission still switched on today.
--    Names are taken out by check_marks.training_examples(), so use that and not this view directly.
create or replace view public.training_pieces with (security_invoker = true) as
select w.id, w.genre, w.subgenre, w.age_band, w.body, w.word_count, c.verdict, c.content_score, c.vocabulary_score,
       c.grammar_score, c.structure_score, c.spelling_score, c.mistakes, c.hide_words, c.ai_marks, p.display_name
from public.student_writing w
join public.writing_checks c on c.writing_id = w.id and c.verdict in ('agreed', 'corrected')
join public.training_permission t on t.student_id = w.student_id and t.allowed
join public.student_profiles p on p.student_id = w.student_id
where w.source = 'marking_arena' and w.body is not null;

revoke all on public.training_pieces from anon, authenticated;
grant select on public.training_pieces to service_role;
