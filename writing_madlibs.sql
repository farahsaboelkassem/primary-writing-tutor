-- =====================================================================
-- Writing Dojo: Madlib mode
-- Run this once in the Supabase SQL editor, then import
-- writing_madlibs_seed.csv into the table (Table editor > Import data).
-- =====================================================================

create table if not exists public.writing_madlibs (
  id          bigint generated always as identity primary key,
  world       text    not null check (world in ('Fiction', 'Non-Fiction')),
  genre       text    not null,   -- exactly the Dojo text-type label, e.g. 'Adventure', 'News Report', 'Biography'
  title       text    not null,   -- name shown on the chooser, e.g. 'The Map in the Attic'
  topic       text    not null,   -- one-line teaser shown beside the title
  age_band    text    not null default 'All'
              check (age_band in ('All', 'Lower Primary', 'Upper Primary')),
  intro       text,               -- short instruction shown above the boxes
  template    text    not null,   -- the madlib text (see syntax below)
  sort_order  integer not null default 0,
  active      boolean not null default true,   -- untick to hide a madlib without deleting it
  created_at  timestamptz not null default now(),
  unique (genre, title, age_band)
);

comment on table public.writing_madlibs is
  'Fill-in-the-blanks templates for the Writing Dojo Madlib mode.';
comment on column public.writing_madlibs.template is
  'Blank syntax: {{key|hint shown to the child|word type}}. Only the first use of a key needs the hint and type; later uses are just {{key}} and get the same word. Blank line = new paragraph. "# " = heading, "## " = sub-heading, "- " = bullet, "1. " = numbered step.';

create index if not exists writing_madlibs_genre_idx
  on public.writing_madlibs (genre, active, sort_order);

-- Read-only for the app; only you (dashboard / service role) can edit content.
alter table public.writing_madlibs enable row level security;

drop policy if exists "madlibs are readable" on public.writing_madlibs;
create policy "madlibs are readable"
  on public.writing_madlibs
  for select
  to anon, authenticated
  using (active);

-- =====================================================================
-- Which madlibs each student has completed (so they always get a new one).
-- Keyed on genre + title, not the madlib id, so re-importing the CSV is safe.
-- student_id is text and has no foreign key, so it works with whatever id the
-- app uses for students.
-- =====================================================================
create table if not exists public.student_madlib_progress (
  student_id    text        not null,
  genre         text        not null,
  title         text        not null,
  completed_at  timestamptz not null default now(),
  primary key (student_id, genre, title)
);

alter table public.student_madlib_progress enable row level security;

-- Assumes student_id is the signed-in Supabase user's id (auth.uid()).
-- If the app uses the service-role key, RLS is bypassed and these are not needed.
-- If the app signs students in some other way, tell me and I'll adjust the policies.
drop policy if exists "students read own madlib progress" on public.student_madlib_progress;
create policy "students read own madlib progress"
  on public.student_madlib_progress for select to authenticated
  using (student_id = auth.uid()::text);

drop policy if exists "students add own madlib progress" on public.student_madlib_progress;
create policy "students add own madlib progress"
  on public.student_madlib_progress for insert to authenticated
  with check (student_id = auth.uid()::text);

drop policy if exists "students update own madlib progress" on public.student_madlib_progress;
create policy "students update own madlib progress"
  on public.student_madlib_progress for update to authenticated
  using (student_id = auth.uid()::text) with check (student_id = auth.uid()::text);

-- ---------------------------------------------------------------------
-- Adding new madlibs each week: import ONLY the new rows (Table editor >
-- Import data appends). Each needs a title not already used in that genre.
-- Existing students will see the new ones automatically.
--
-- After importing the CSV, check you have 2 madlibs in each of 21 genres:
--   select world, genre, count(*) from public.writing_madlibs
--   group by world, genre order by world, genre;
--
-- To start the madlib content over:  truncate public.writing_madlibs restart identity;
-- (student progress is kept, because it is keyed on genre + title)
--
-- Later, to add a madlib written just for one age group, add a row with
-- age_band = 'Lower Primary' or 'Upper Primary'. Rows marked 'All' show
-- for both.
-- ---------------------------------------------------------------------
