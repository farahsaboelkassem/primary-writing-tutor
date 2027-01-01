-- Run once in Supabase (SQL Editor). Adds the "email them the marking feedback" choice to each parent or teacher.
-- It starts switched off for everyone already on the list. Nothing else changes.
alter table report_recipients add column if not exists send_feedback boolean not null default false;
