# How to write new content for the app

For the weekly batch. Everything here waits for the owner's approval on the `?page=new-content` page. Never write straight into a table the app reads.

## The weekly run

1. Look at `content_drafts`. If 150 or more items are still `pending`, add nothing and say so.
2. Count the live rows in each table below. Share out about 100 items, most to the thinnest tables. Any one table gets 30 at most. Split them evenly between `lower` and `upper`.
3. Read what the table already has, and everything in `content_drafts` for it, **including rejected items**. Work out what the owner rejects or changes, and don't repeat it. Use new topics, names, settings and sentence shapes.
4. Write the items as `items.json`: a list of `{"kind": "...", "payload": {...}}`. The fields for each kind are in `KINDS` in `content_review.py`, and `test_content_review.py` has an example of each.
5. Read every item again as if you were the child. Answer it without looking at the answer. Drop it if you hesitate.
6. Run `python content_review.py items.json > insert.sql`. Fix every problem it prints. Then run the SQL.
7. Tell the owner how many are waiting, in which sections, with the link. Keep it short.

## Rules for every item

- **Match the Cambridge Primary English curriculum.** Teach what it covers at that stage, and use its terms. Say "fiction" and "non-fiction", never other names for them.
- **One right answer.** A wrong answer must be clearly wrong, not just less good. If a careful child could defend another answer, drop the item.
- **The reason must be true.** Check spelling, grammar and facts. Don't include a fact you can't be sure of.
- British spelling and words: colour, mum, full stop, rubber, trainers. Curly quotes only inside speech.
- Children aged 6 to 11, in many countries. Use names and places from around the world. No violence beyond mild peril, and no romance, alcohol, gambling, weapons, brands, real living people, religion or politics.
- Don't copy from books, worksheets or websites.
- `lower` is for ages 6 to 9: short sentences and everyday words. `upper` is for ages 8 to 11.
- Explanations speak to the child in one or two short sentences. They say why the answer is right.

## Each section

- **clue_hunter.** The case never states the answer. One sentence proves it, and one is a believable distraction. Don't number the sentences; the app does.
- **shades_of_meaning.** 4 or 5 words that most adults would put in the same order, mildest first. If two could swap places, change one. The gap sentence must need the answer's exact strength.
- **peel_paragraphs.** The explanation says *why* the evidence matters. Each weak sentence fails for a clear reason: vague, off topic, or repeats the point.
- **sentence_powerup.** `{s1}` is the opener, `{s2}` the describing words and `{s3}` the action word. Every mix of openers, describing words and action words must make a correct sentence, so read all eight. Watch for openers that describe the wrong thing.
- **sentence_linking_drills.** Use the seven gym lessons in `GYM`. For a rewrite, `must_use` needs every word a child could fairly use.
- **question_bank.** Start with lessons that have the fewest questions. For typed answers, list every fair answer in `also_right`.
