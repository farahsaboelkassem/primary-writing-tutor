-- New content waiting for approval, and tables for two games that only had built-in items. Used by content_review.py.
-- Safe to run more than once. It only adds things.
--
-- Access: as with student_writing, only the server-side key and people signed in to the Supabase dashboard can use these.

-- 1. Every item ever proposed. Children never see this table: approving an item copies it into the table the app reads.
create table if not exists public.content_drafts (
  id           bigint generated always as identity primary key,
  kind         text not null check (kind in ('clue_hunter', 'shades_of_meaning', 'peel_paragraphs', 'sentence_powerup',
                                             'sentence_linking_drills', 'question_bank', 'reading_texts', 'spelling_lessons',
                                             'spelling_questions', 'phonograms', 'vault_items', 'story_dice_vocab',
                                             'writing_madlibs', 'spelling_ducks', 'game_words')),
  fingerprint  text not null,                       -- what the item asks, so the same one is never proposed twice
  payload      jsonb not null,
  status       text not null default 'pending' check (status in ('pending', 'approved', 'rejected')),
  created_at   timestamptz not null default now(),
  decided_at   timestamptz,
  unique (kind, fingerprint)
);
-- For a table made before the later sections were added.
alter table public.content_drafts drop constraint if exists content_drafts_kind_check;
alter table public.content_drafts add constraint content_drafts_kind_check check (kind in (
  'clue_hunter', 'shades_of_meaning', 'peel_paragraphs', 'sentence_powerup', 'sentence_linking_drills', 'question_bank', 'reading_texts',
  'spelling_lessons', 'spelling_questions', 'phonograms', 'vault_items', 'story_dice_vocab', 'writing_madlibs', 'spelling_ducks', 'game_words'));
create index if not exists content_drafts_status on public.content_drafts (status, id);

-- 2. Detective Otis: Clue Hunter
create table if not exists public.clue_hunter (
  item_code              text primary key,
  grade_band             text not null check (grade_band in ('lower', 'upper')),
  case_title             text not null,
  mystery_type           text not null,
  sentences              jsonb not null,
  question               text not null,
  inference_options      jsonb not null,
  correct_inference_idx  integer not null,
  proof_sentence_idx     integer not null,
  red_herring_idx        integer,
  otis_debrief           text not null,
  cambridge_code         text
);

-- 3. Ink Thermometer
create table if not exists public.shades_of_meaning (
  item_code         text primary key,
  grade_band        text not null check (grade_band in ('lower', 'upper')),
  category          text not null,
  base_word         text not null,
  cline_ordered     jsonb not null,
  context_sentence  text not null,
  target_word       text not null,
  distractors       jsonb not null,
  explanation       text not null,
  cambridge_code    text
);

alter table public.content_drafts enable row level security;
alter table public.clue_hunter enable row level security;
alter table public.shades_of_meaning enable row level security;
revoke all on public.content_drafts, public.clue_hunter, public.shades_of_meaning from anon, authenticated;
grant select, insert, update, delete on public.content_drafts, public.clue_hunter, public.shades_of_meaning to service_role;

-- 4. The items built into the two games. Once a table has rows the games stop using their own copies, so these must be here too.
insert into public.clue_hunter (item_code, grade_band, case_title, mystery_type, sentences, question, inference_options, correct_inference_idx, proof_sentence_idx, red_herring_idx, otis_debrief, cambridge_code) values
  ('CLU_LP_001', 'lower', 'The Case of the Vanishing Cupcake', 'character_action', '["1. Mom left three chocolate cupcakes cooling on the kitchen counter.", "2. Leo walked in from soccer practice with muddy cleats.", "3. Ten minutes later, only two cupcakes remained on the plate.", "4. A trail of dark chocolate crumbs led straight to Toby the beagle''s dog bed."]'::jsonb, 'Who took the missing chocolate cupcake?', '["Toby the beagle ate the cupcake.", "Leo ate the cupcake after soccer practice.", "Mom put one cupcake in the fridge."]'::jsonb, 0, 3, 1, 'Leo coming home from soccer is a distraction—the trail of chocolate crumbs leading to Toby''s bed proves who took it!', '3Ri.03'),
  ('CLU_LP_002', 'lower', 'The Midnight Visitor', 'setting_weather', '["1. Tariq zipped up his tent before going to sleep under the stars.", "2. At midnight, heavy drops drummed loudly against the canvas roof.", "3. In the morning, the campfire ashes were cold and gray.", "4. Giant muddy puddles covered the entire campsite path."]'::jsonb, 'What happened while Tariq was asleep?', '["It rained heavily during the night.", "A bear walked through the campsite.", "It snowed all morning."]'::jsonb, 0, 1, 2, 'The text never uses the word ''rain'', but ''heavy drops drummed loudly against the canvas roof'' tells us a rainstorm hit overnight!', '3Ri.03'),
  ('CLU_UP_001', 'upper', 'The Sabotaged Science Fair', 'motive_and_alibi', '["1. At 8:00 AM, Nadia placed her working solar-powered rover on Table 4.", "2. Omar arrived at 8:05 AM wearing bright green paint on his sleeves from art class.", "3. Five minutes later, Nadia returned to find the rover''s main battery wire snipped cleanly.", "4. A pair of silver craft scissors with smudges of bright green paint lay beside Table 4.", "5. The janitor had locked the hallway doors at 7:55 AM and gone to the roof."]'::jsonb, 'Which conclusion is best supported by the evidence?', '["Omar used the craft scissors to cut the rover''s wire.", "The janitor accidentally snipped the wire while cleaning.", "The rover''s battery overheated and snapped on its own."]'::jsonb, 0, 3, 4, 'Connecting Sentence 2 (green paint on Omar''s sleeves) with Sentence 4 (green paint on the scissors beside Table 4) locks in the culprit!', '5Ri.03'),
  ('CLU_UP_002', 'upper', 'The Secret Voyage', 'character_motive', '["1. Captain Vance told the port inspector his ship was carrying empty wooden crates.", "2. However, four dockworkers struggled to lift a single crate up the gangplank.", "3. A crisp sea breeze rattled the ship''s canvas sails as the tide rose.", "4. When one crate tilted, a faint metallic clinking echoed from inside.", "5. Vance nervously checked his pocket watch and ordered the crew to cast off early."]'::jsonb, 'What can we infer about Captain Vance''s cargo?', '["The crates are packed with heavy metal objects, not empty.", "The crates are filled with lightweight feathers and silk.", "Captain Vance forgot to load any crates onto the ship."]'::jsonb, 0, 1, 2, 'If crates were truly empty, four dockworkers wouldn''t struggle to lift just one—and the metallic clinking confirms heavy cargo inside!', '5Ri.03')
on conflict (item_code) do nothing;

insert into public.shades_of_meaning (item_code, grade_band, category, base_word, cline_ordered, context_sentence, target_word, distractors, explanation, cambridge_code) values
  ('SOM_LP_001', 'lower', 'temperature', 'cold', '["cool", "chilly", "cold", "freezing"]'::jsonb, 'Without a winter coat, the snowy wind felt ____.', 'freezing', '["cool", "warm", "mild"]'::jsonb, 'Snowy wind without a coat is extremely cold, so ''freezing'' is the strongest match.', '3Rv.03'),
  ('SOM_UP_001', 'upper', 'character_trait', 'confident', '["assured", "confident", "proud", "boastful", "arrogant"]'::jsonb, 'Instead of congratulating his teammates, the ____ captain bragged that he won the match alone.', 'arrogant', '["assured", "humble", "modest"]'::jsonb, 'Bragging and looking down on teammates shows a negative shade of pride: ''arrogant''.', '5Rv.03')
on conflict (item_code) do nothing;
