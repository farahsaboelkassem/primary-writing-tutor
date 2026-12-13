"""
reading_content.py
The Reading hub's skill list (names, tips, short codes). The reading TEXTS and QUESTIONS are no longer here:
they live in the Supabase tables reading_texts and reading_questions (see reading_setup.sql), loaded by reading_data.py.

Every question carries a skill_id from this list. The "code" is the short tag printed in mock-exam mark schemes
(RET = explicit retrieval, INF = inference ...) so a parent or teacher can see which skills lose marks.

To add a skill: add it to SKILLS below, then use its id in skill_id in the two tables.
"""

# ---------------------------------------------------------------------------
# Skills
#   src  "guide"     = from the Year 4 Reading Comprehension Skills document
#        "framework" = added from the Cambridge Primary English 0058 framework
# ---------------------------------------------------------------------------

GROUPS = [
    ("understand", "Understanding the text"),
    ("craft", "Language and the writer's craft"),
    ("structure", "Structure and finding information"),
    ("language", "Grammar, punctuation and vocabulary"),
]

SKILLS = [
    {
        "id": "retrieval", "code": "RET", "group": "understand", "src": "guide", "icon": "🔍",
        "name": "Explicit Retrieval: Reading for Facts",
        "blurb": "Find facts that are written directly in the text.",
        "objs": {"lower": "3Ri.06 · 3Ri.14 · 3Ri.16", "upper": "5Ri.06 · 5Ri.14 · 5Ri.15"},
        "tips": {
            "lower": ["Read the question twice and circle the key words.",
                      "Scan the text for those words. The answer is usually in the same sentence.",
                      "Copy the facts from the text and check how many answers you need."],
            "upper": ["Underline the question word and key words, and note how many answers or marks it wants.",
                      "Look for synonyms of your key words as well as exact matches.",
                      "Answer with facts from the text only, then re-check against the sentence you found."],
        },
    },
    {
        "id": "inference", "code": "INF", "group": "understand", "src": "guide", "icon": "🕵️",
        "name": "Inference: Reading Between the Lines",
        "blurb": "Work out what the writer suggests but does not say.",
        "objs": {"lower": "3Ri.10 · 3Ri.12", "upper": "5Ri.09 · 5Ri.11"},
        "tips": {
            "lower": ["Find the clues: what a character says, does or looks like.",
                      "Ask: how would a real person feel if they did this?",
                      "Answer: “I think … because the text says …”."],
            "upper": ["Gather clues from actions, speech, expressions and events.",
                      "Link the clues to what you know about people and the world to reach a logical inference.",
                      "Prove it: use a short quotation, then explain what it shows."],
        },
    },
    {
        "id": "evidence", "code": "EVI", "group": "understand", "src": "framework", "icon": "📌",
        "name": "Using Evidence and Quotations",
        "blurb": "Back up your answer with the exact words from the text.",
        "objs": {"lower": "3Ri.16", "upper": "4Ri.15 · 5Ri.15"},
        "tips": {
            "lower": ["Decide your answer first.",
                      "Find the one part of the text that proves it.",
                      "Copy the words exactly and put them in speech marks."],
            "upper": ["State your point clearly, then find the best quotation to support it.",
                      "Keep quotations short: only the words that prove your point.",
                      "Explain how the quotation supports your point (Point, Quote, Explain)."],
        },
    },
    {
        "id": "main_idea", "code": "MAI", "group": "understand", "src": "framework", "icon": "🗺️",
        "name": "Main Idea and Summary",
        "blurb": "Say what a text is mostly about, in a few words.",
        "objs": {"lower": "3Ri.07", "upper": "5Ri.07"},
        "tips": {
            "lower": ["Ask: what is this text mostly about?",
                      "The main idea is bigger than any single detail.",
                      "A good title sums up the whole text."],
            "upper": ["Pick out the main point of each sentence or paragraph, then group the links between them.",
                      "A summary is short, uses your own words and leaves out small details.",
                      "Check that your summary covers the whole text, not just one part."],
        },
    },
    {
        "id": "predict", "code": "PRE", "group": "understand", "src": "framework", "icon": "🔮",
        "name": "Predicting What Happens Next",
        "blurb": "Use clues in the story to say what will probably happen.",
        "objs": {"lower": "3Ri.11", "upper": "5Ri.10"},
        "tips": {
            "lower": ["Look for clues in what characters do and in the setting.",
                      "Think about other stories you know.",
                      "Say: “I predict … because …”."],
            "upper": ["Use different kinds of clues: personality, setting, warnings and earlier events.",
                      "Choose the prediction that fits the most clues.",
                      "Support your prediction with evidence from the text."],
        },
    },
    {
        "id": "theme", "code": "THE", "group": "understand", "src": "framework", "icon": "💡",
        "name": "Themes and Comparing Texts",
        "blurb": "Spot the big message of a story and compare texts.",
        "objs": {"lower": "3Ri.17", "upper": "5Ri.16 · 5Rs.01"},
        "tips": {
            "lower": ["Ask: what lesson does the story teach?",
                      "Think about how the main character changes or what goes wrong.",
                      "Different stories can teach the same lesson."],
            "upper": ["A theme is a big idea (such as honesty or generosity), not a plot summary.",
                      "Look at what characters learn, gain or lose.",
                      "When comparing, say what is the same and what is different."],
        },
    },
    {
        "id": "language", "code": "LAN", "group": "craft", "src": "guide", "icon": "🧰",
        "name": "Language and Structure: The Writer's Toolbox",
        "blurb": "Spot the tools writers use and explain their effect.",
        "objs": {"lower": "3Rv.04 · 3Rv.05 · 3Rv.07", "upper": "4Rv.07 · 5Rv.05 · 5Rv.06 · 5Rv.07"},
        "tips": {
            "lower": ["Name the tool: simile (like or as), sound word, or a powerful word.",
                      "Find it in the text.",
                      "Say what picture or feeling it gives the reader."],
            "upper": ["Identify the device: simile, metaphor, personification, alliteration, hyperbole, short sentence or rhetorical question.",
                      "Quote the example exactly.",
                      "Explain the effect: what image or mood does it create, and why did the writer choose it?"],
        },
    },
    {
        "id": "viewpoint", "code": "VIE", "group": "craft", "src": "guide", "icon": "🎯",
        "name": "Purpose, Audience and Viewpoint",
        "blurb": "Why was it written, who is it for, and who is telling it?",
        "objs": {"lower": "3Ri.05", "upper": "5Ri.05 · 5Ri.17"},
        "tips": {
            "lower": ["Does it tell a story (entertain), give facts (inform), give steps (instruct) or sell something (persuade)?",
                      "Think about who it is written for.",
                      "Find words that show the writer's feelings."],
            "upper": ["Decide the purpose from the clues: entertain, inform, instruct or persuade.",
                      "Tone is the writer's attitude; mood is how the reader feels. Check the word choice.",
                      "First person (I) shows one character's thoughts; third person (he, she) is an outside narrator."],
        },
    },
    {
        "id": "text_features", "code": "TXT", "group": "structure", "src": "framework", "icon": "🎭",
        "name": "Playscripts and Text Features",
        "blurb": "Read playscripts and use the features of different texts.",
        "objs": {"lower": "3Rs.02 · 3Ri.09", "upper": "5Ri.08 · 5Rs.02"},
        "tips": {
            "lower": ["In a playscript, names show who speaks and brackets show how to act.",
                      "Scene headings tell you where the action happens.",
                      "Follow instructions in order, one step at a time."],
            "upper": ["Stage directions guide actors and create atmosphere.",
                      "Compare a playscript with a story: what is shown through speech and what is described?",
                      "Say how each feature helps the reader or the performer."],
        },
    },
    {
        "id": "sequencing", "code": "SEQ", "group": "structure", "src": "guide", "icon": "🔢",
        "name": "Sequencing and Matching",
        "blurb": "Put events in order and match paragraphs to topics.",
        "objs": {"lower": "3Rs.01 · 3Rs.03 · 3Rs.04", "upper": "4Rs.03 · 5Rs.01 · 5Rs.03"},
        "tips": {
            "lower": ["Look for time words: first, next, then, after, finally.",
                      "Say the story to yourself in order.",
                      "Match each paragraph to the heading that sums it up."],
            "upper": ["Use time and sequence words, but also cause and effect, to order events.",
                      "Work out the main topic of each paragraph before matching.",
                      "Check your final order makes sense from start to finish."],
        },
    },
    {
        "id": "skim_scan", "code": "SKM", "group": "structure", "src": "framework", "icon": "🔦",
        "name": "Skim, Scan and Find Information",
        "blurb": "Use headings, contents, indexes and glossaries to find things fast.",
        "objs": {"lower": "3Ri.14 · 3Ri.15 · 3Rv.03", "upper": "4Ri.13 · 5Ri.13 · 5Rv.04"},
        "tips": {
            "lower": ["Contents and index pages tell you where to look.",
                      "Scan for a key word. Don't read every word.",
                      "Glossaries and dictionaries are in alphabetical order."],
            "upper": ["Skim to get the general idea (headings, first sentences). Scan to find a specific detail.",
                      "Use headings, contents, indexes and glossaries to go straight to the right part.",
                      "Check that the detail you found answers the exact question."],
        },
    },
    {
        "id": "fact_opinion", "code": "F/O", "group": "structure", "src": "framework", "icon": "⚖️",
        "name": "Fact or Opinion",
        "blurb": "Tell what can be proved from what someone thinks.",
        "objs": {"lower": "3Ri.13", "upper": "5Ri.12"},
        "tips": {
            "lower": ["A fact can be checked and proved.",
                      "An opinion tells what someone thinks or feels.",
                      "Opinion clues: I think, best, worst, horrible, lovely."],
            "upper": ["Ask: could I check this in a reliable source? If yes, it is a fact.",
                      "Opinion clues include evaluative words (best, dazzling) and phrases such as surely or frankly.",
                      "Writers often mix facts and opinions to persuade, so look at each sentence."],
        },
    },
    {
        "id": "grammar", "code": "GRA", "group": "language", "src": "guide", "icon": "🧩",
        "name": "Word Classes and Sentence Types",
        "blurb": "Name word classes, clauses, connectives and sentence types.",
        "objs": {"lower": "3Rg.05 · 3Rg.08 · 3Rg.09", "upper": "5Rg.02 · 5Rg.03"},
        "tips": {
            "lower": ["Noun = person, place or thing. Verb = action. Adjective describes a noun. Adverb describes a verb.",
                      "Statements tell, questions ask, commands give orders.",
                      "Connectives such as and, but and because join ideas."],
            "upper": ["Decide a word's job in its sentence, not just how it looks.",
                      "A main clause stands alone. A subordinate clause starts with a word like although or because. A relative clause adds detail (who, which).",
                      "Check connectives: do they add, contrast, give a reason or show time?"],
        },
    },
    {
        "id": "sentence_change", "code": "SEN", "group": "language", "src": "guide", "icon": "🔧",
        "name": "Sentence Manipulation",
        "blurb": "Change tense, combine clauses, move adverbs, fix agreement.",
        "objs": {"lower": "3Wg.05 · 3Wg.06 · 3Wg.07", "upper": "5Wg.04 · 5Wg.07 · 5Wg.08"},
        "tips": {
            "lower": ["To change tense, change the verb (play → played).",
                      "Join sentences with a connective such as because, but or and.",
                      "Check the verb matches who is doing it (the dogs run)."],
            "upper": ["When you change tense, change every verb that needs it.",
                      "Combine sentences with a connective. If the subordinate clause comes first, add a comma.",
                      "An adverb can often move, but check the meaning stays the same."],
        },
    },
    {
        "id": "punctuation", "code": "PUN", "group": "language", "src": "guide", "icon": "✏️",
        "name": "Punctuation",
        "blurb": "Speech marks, apostrophes and commas.",
        "objs": {"lower": "3Rg.02 · 3Rg.03 · 3Rg.04", "upper": "5Wg.01 · 5Wg.02 · 5Wg.03"},
        "tips": {
            "lower": ["Speech marks go round the words that are spoken.",
                      "An apostrophe shows missing letters (it's = it is).",
                      "Use a capital letter to start and a full stop, question mark or exclamation mark to end."],
            "upper": ["Punctuate direct speech: speech marks, a comma or end mark inside them, a new line for a new speaker.",
                      "Apostrophes show omission (don't) or possession (the dog's bone, the dogs' bones).",
                      "Commas separate list items, follow openers and mark extra information."],
        },
    },
    {
        "id": "vocabulary", "code": "VOC", "group": "language", "src": "guide", "icon": "📚",
        "name": "Vocabulary in Context",
        "blurb": "Work out word meanings from clues, prefixes and suffixes.",
        "objs": {"lower": "3Rv.01 · 3Rv.02", "upper": "5Rv.01 · 5Rv.02"},
        "tips": {
            "lower": ["Read the whole sentence. The other words are clues.",
                      "Try your word in place of the tricky one. Does it still make sense?",
                      "Look for a smaller word you know inside the word."],
            "upper": ["Use context: definitions, opposites and examples near the word.",
                      "Break the word into prefix, root and suffix (un-, -ful, -ment).",
                      "Idioms don't mean what the words say. Work out the meaning from how it is used."],
        },
    },
    {
        "id": "speech_pronoun_modal", "code": "SPM", "group": "language", "src": "framework", "icon": "💬",
        "name": "Speech, Pronouns and Modal Verbs",
        "blurb": "Direct and reported speech, pronoun reference, modal verbs.",
        "objs": {"lower": "3Rg.04 · 3Rg.08", "upper": "5Rg.01 · 5Rg.04 · 5Rg.05"},
        "tips": {
            "lower": ["Words inside speech marks are what the person really said.",
                      "A pronoun (he, she, it, they) stands in for a noun. Find who or what it means.",
                      "Look back at the sentence before to find the noun."],
            "upper": ["Reported speech has no speech marks and usually moves the verb back (will → would).",
                      "Possessive pronouns (mine, yours, theirs) stand alone. Check what each pronoun refers to.",
                      "Modal verbs show certainty: will is certain, might is only possible."],
        },
    },
]


SKILL_BY_ID = {s["id"]: s for s in SKILLS}

# Skills whose questions are sentence-level language work. In a mock exam these form the
# separate "Language" section; all other skills are read against the main texts.
LANGUAGE_SKILLS = ["grammar", "sentence_change", "punctuation", "vocabulary", "speech_pronoun_modal"]
READING_SKILLS = [s["id"] for s in SKILLS if s["id"] not in LANGUAGE_SKILLS]
