-- Every piece of writing a child submits, with marks and mistake types, for tracking progress and weak spots.
-- Safe to run more than once. Written to by writing_store.py.
--
-- Access: row level security is on with no policies, and the public roles have no rights at all, so only the
-- server-side key (SUPABASE_SERVICE_KEY) and people signed in to the Supabase dashboard can read it.
-- Writing that the safeguarding checks stopped is never saved here.

create table if not exists public.student_writing (
  id            bigint generated always as identity primary key,
  student_id    text not null references public.student_profiles (student_id) on update cascade on delete cascade,
  source        text not null check (source in ('marking_arena', 'writing_dojo')),
  title         text not null default '',
  part          text not null default '',          -- Writing Dojo: which part of the piece
  genre         text not null default '',
  subgenre      text not null default '',
  age_band      text not null default '',
  body          text,                              -- null only for marks earned before this table existed
  word_count    integer not null default 0,
  content_hash  text not null,                     -- the same words submitted twice stay one row
  total_score   integer,                           -- out of 25; null when not marked
  content_score    integer check (content_score    between 0 and 5),
  vocabulary_score integer check (vocabulary_score between 0 and 3),
  grammar_score    integer check (grammar_score    between 0 and 7),
  structure_score  integer check (structure_score  between 0 and 7),
  spelling_score   integer check (spelling_score   between 0 and 3),
  band          text not null default '',
  feedback      jsonb not null default '{}'::jsonb,
  mistakes      jsonb not null default '[]'::jsonb, -- [{"type","wrote","better","why"}]
  created_at    timestamptz not null default now(),
  unique (student_id, source, part, content_hash)
);
create index if not exists student_writing_student_idx on public.student_writing (student_id, created_at desc);

alter table public.student_writing enable row level security;
revoke all on public.student_writing from anon, authenticated;
grant select, insert, update, delete on public.student_writing to service_role;

-- 1. Progress: one row per child per skill. Percentages, so skills with different maximum marks compare fairly.
create or replace view public.writing_progress with (security_invoker = true) as
with marks as (
  select w.student_id, s.skill, 100.0 * s.score / s.out_of as pct,
         row_number() over (partition by w.student_id, s.skill order by w.created_at, w.id) as n_first,
         row_number() over (partition by w.student_id, s.skill order by w.created_at desc, w.id desc) as n_last
  from public.student_writing w
  cross join lateral (values
    ('Content and ideas', w.content_score, 5), ('Vocabulary', w.vocabulary_score, 3),
    ('Grammar and punctuation', w.grammar_score, 7), ('Structure', w.structure_score, 7),
    ('Spelling', w.spelling_score, 3)) as s (skill, score, out_of)
  where w.total_score is not null and s.score is not null
)
select m.student_id, p.display_name, p.grade_level, m.skill,
       count(*) as pieces_marked,
       round(avg(pct)) as average_pct,
       round(avg(pct) filter (where n_first <= 3)) as first_3_pct,
       round(avg(pct) filter (where n_last <= 3)) as latest_3_pct,
       -- only once the first three and latest three are different pieces
       case when count(*) >= 6 then round(avg(pct) filter (where n_last <= 3)) - round(avg(pct) filter (where n_first <= 3)) end as change
from marks m join public.student_profiles p using (student_id)
group by m.student_id, p.display_name, p.grade_level, m.skill;

-- 2. Each child's own repeated mistakes.
create or replace view public.writing_mistakes_by_student with (security_invoker = true) as
select w.student_id, p.display_name, p.grade_level, m ->> 'type' as mistake,
       count(*) as times, count(distinct w.id) as pieces, max(w.created_at) as last_seen
from public.student_writing w
join public.student_profiles p using (student_id)
cross join lateral jsonb_array_elements(w.mistakes) m
group by w.student_id, p.display_name, p.grade_level, m ->> 'type';

-- 3. Common weak spots across everyone. For skills, a child counts when their latest three pieces average below 60%.
create or replace view public.writing_weak_spots with (security_invoker = true) as
select 'skill' as kind, skill as weak_spot,
       count(*) filter (where latest_3_pct < 60) as students_affected, count(*) as students_marked,
       round(avg(latest_3_pct)) as average_pct, null::bigint as times_seen
from public.writing_progress group by skill
union all
select 'mistake', mistake, count(*), (select count(distinct student_id) from public.student_writing where total_score is not null),
       null, sum(times)::bigint
from public.writing_mistakes_by_student group by mistake
order by kind desc, students_affected desc, times_seen desc nulls last, average_pct;

revoke all on public.writing_progress, public.writing_mistakes_by_student, public.writing_weak_spots from anon, authenticated;
grant select on public.writing_progress, public.writing_mistakes_by_student, public.writing_weak_spots to service_role;

-- Marks from before this table existed (the words themselves were not kept then), so progress starts from the first marked piece.
insert into public.student_writing
  (student_id, source, title, genre, subgenre, age_band, body, word_count, content_hash, total_score,
   content_score, vocabulary_score, grammar_score, structure_score, spelling_score, band, feedback, created_at)
select a.student_id, 'marking_arena', a.item_title, coalesce(a.genre_or_skill, ''), coalesce(a.details ->> 'subgenre', ''),
       coalesce(a.details ->> 'age_band', ''), null, coalesce((a.details ->> 'word_count')::int, 0), 'activity-' || a.id,
       (a.details ->> 'score')::int, (a.details ->> 'wc_score')::int, (a.details ->> 'wv_score')::int,
       (a.details ->> 'wg_score')::int, (a.details ->> 'ws_score')::int, (a.details ->> 'ww_score')::int,
       coalesce(a.details ->> 'band', ''), jsonb_build_object('summary', coalesce(a.details ->> 'feedback', '')),
       coalesce(a.created_at, now())
from public.student_activity_log a
join public.student_profiles p using (student_id)
where a.activity_type = 'marked_item' and a.details ? 'score'
  -- once the app is saving here, later activity is already in the table
  and a.created_at < coalesce((select min(created_at) from public.student_writing where body is not null and source = 'marking_arena'), 'infinity')
on conflict do nothing;
