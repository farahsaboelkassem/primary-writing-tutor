"""Grades 1-2 writing checklists and tips, and how each stage is marked.

MARKING is the place to adjust marking: word-count limits, what each band means and the stretch goals.
Grades 5-6 keep the full Cambridge Stage 5 rubric and Stage 6 stretch list in writing_tutor.py.
The Grades 1-2 and 3-4 descriptors are written for this app in the spirit of Cambridge Stages 2 and 4.
They are not official Cambridge wording.
"""

# ------------------------------------------------------------------
# Marking by stage
# ------------------------------------------------------------------
# zero_words: this many words or fewer scores 0. cap_words: this many or fewer can't score above 7/25.
_RANGES = {
    "top": {"Wc": (4, 5), "Wv": (3, 3), "Wg": (6, 7), "Ws": (6, 7), "Ww": (3, 3)},
    "middle": {"Wc": (2, 3), "Wv": (2, 2), "Wg": (3, 5), "Ws": (3, 5), "Ww": (2, 2)},
    "bottom": {"Wc": (1, 1), "Wv": (1, 1), "Wg": (1, 2), "Ws": (1, 2), "Ww": (1, 1)},
}

MARKING = {
    "lower": {
        "standard": "GRADES 1-2 (about Cambridge Stage 2)",
        "zero_words": 5,
        "cap_words": 20,
        "bands": {
            "top": {
                "range": _RANGES["top"],
                "Wc": "Ideas are clear and fit the task. A story has a character, a place and something that happens; "
                      "non-fiction gives several true or sensible points about the topic. Some detail is added.",
                "Wv": "Some words are chosen for effect or are right for the topic, including describing words.",
                "Wg": "Most sentences make sense and are marked with capital letters and full stops. Some sentences are "
                      "joined with and, but, because, so or when. Question or exclamation marks used when needed. "
                      "Tense is mostly right.",
                "Ws": "Sentences are in an order that makes sense, with a beginning, a middle and an end. Some time or "
                      "order words (first, then, next, after). Paragraphs are NOT required.",
                "Ww": "Common words are mostly spelt correctly. Harder words are sounded out and easy to read.",
            },
            "middle": {
                "range": _RANGES["middle"],
                "Wc": "Ideas fit the task but are simple, like a short list of events or facts.",
                "Wv": "Simple, everyday words that make sense, with one or two describing or topic words.",
                "Wg": "Some sentences are complete, and some capital letters and full stops are right. Ideas are mostly "
                      "joined with 'and'.",
                "Ws": "Some sentences follow on from each other. The beginning or the end may be missing.",
                "Ww": "Some common words are correct. Other words can be worked out from their sounds.",
            },
            "bottom": {
                "range": _RANGES["bottom"],
                "Wc": "One or two ideas with some link to the task.",
                "Wv": "A few simple words, often repeated.",
                "Wg": "Words or phrases rather than sentences. Little punctuation.",
                "Ws": "Ideas are written down in no clear order.",
                "Ww": "A few simple words are correct. Many words are hard to read.",
            },
        },
        "stretch_title": "Grade 3 Stretch Checklist",
        "stretch": {
            "Wc": {"G3-Wc1": {"text": "Add details about characters, places or facts"},
                   "G3-Wc2": {"text": "Write for a clear reason, like to tell, explain or persuade"}},
            "Ws": {"G3-Ws1": {"text": "Group sentences about the same idea together"},
                   "G3-Ws2": {"text": "Start sentences in different ways"}},
            "Wg": {"G3-Wg1": {"text": "Join ideas with because, when, if or so"},
                   "G3-Wg2": {"text": "Use commas in a list"},
                   "G3-Wg3": {"text": "Put speech marks around spoken words"}},
            "Ww": {"G3-Ww1": {"text": "Spell words that end in -ing, -ed, -er and -ly"},
                   "G3-Ww2": {"text": "Spell common tricky words correctly"}},
            "Wv": {"G3-Wv1": {"text": "Pick a stronger word than nice, good, big or said"},
                   "G3-Wv2": {"text": "Use topic words that fit the writing"}},
        },
    },
    "middle": {
        "standard": "GRADES 3-4 (about Cambridge Stage 4)",
        "zero_words": 10,
        "cap_words": 40,
        "bands": {
            "top": {
                "range": _RANGES["top"],
                "Wc": "Ideas are relevant and developed with detail. The main features of the text type are clear. In a "
                      "story, characters and settings are described; in non-fiction, points are explained with facts, "
                      "reasons or examples. The writer's purpose or viewpoint is clear.",
                "Wv": "Words are chosen with care to interest the reader: strong verbs, adjectives, adverbs or topic "
                      "words. May include a simile or other simple figurative language.",
                "Wg": "Sentences are mostly accurate, with simple and compound sentences and some complex ones (because, "
                      "when, if, although). Tenses are consistent. End punctuation is accurate, and commas in lists, "
                      "apostrophes and speech marks are mostly right.",
                "Ws": "A clear opening, development and ending. Ideas are grouped, usually in paragraphs or sections, "
                      "and linked with a range of connectives.",
                "Ww": "Common words and many longer words are correct, including common prefixes, suffixes and "
                      "homophones. Mistakes are in ambitious words.",
            },
            "middle": {
                "range": _RANGES["middle"],
                "Wc": "Ideas are relevant but only some are developed. Some features of the text type are there.",
                "Wv": "Words are suitable and sometimes interesting, but everyday words are often repeated.",
                "Wg": "Simple and compound sentences are mostly right, joined with and, but, so or because. Capital "
                      "letters and full stops are mostly right. Other punctuation is tried but not always correct.",
                "Ws": "The order makes sense. Some time words or connectives are used. Paragraphs may be missing or uneven.",
                "Ww": "Most common words are correct. Longer words are sensible attempts.",
            },
            "bottom": {
                "range": _RANGES["bottom"],
                "Wc": "A few simple ideas with some link to the task.",
                "Wv": "Simple, limited words that carry the basic meaning.",
                "Wg": "Some simple sentences are correct. Capital letters and full stops are often missing.",
                "Ws": "Some ideas follow on from each other, but the piece has little shape.",
                "Ww": "Simple words are correct. Many common words are not.",
            },
        },
        "stretch_title": "Grade 5 Stretch Checklist",
        "stretch": {
            "Wc": {"G5-Wc1": {"text": "Develop characters, settings or arguments in detail"},
                   "G5-Wc2": {"text": "Keep a clear viewpoint all the way through"},
                   "G5-Wc3": {"text": "Use the features of the text type on purpose"}},
            "Ws": {"G5-Ws1": {"text": "Use paragraphs to organise ideas"},
                   "G5-Ws2": {"text": "Link paragraphs with connectives"}},
            "Wg": {"G5-Wg1": {"text": "Use commas to separate parts of longer sentences"},
                   "G5-Wg2": {"text": "Punctuate direct speech correctly"},
                   "G5-Wg3": {"text": "Use apostrophes correctly"},
                   "G5-Wg4": {"text": "Mix simple, compound and complex sentences"}},
            "Ww": {"G5-Ww1": {"text": "Spell words with a range of prefixes and suffixes"},
                   "G5-Ww2": {"text": "Spell common homophones correctly (their, there, they're)"}},
            "Wv": {"G5-Wv1": {"text": "Choose precise words for mood or meaning"},
                   "G5-Wv2": {"text": "Use similes, alliteration or other figurative language"}},
        },
    },
    "upper": {"standard": "STAGE 5", "zero_words": 20, "cap_words": 60,
              "stretch_title": "Stage 6 Stretch Checklist"},
}

# ------------------------------------------------------------------
# Grades 1-2 checklists. Block names match writing_tutor.py. Anything not listed uses the Grades 3-4 list.
# ------------------------------------------------------------------
_TITLE = ("My title says what my writing is about.", "I used a capital letter.")

EARLY_FICTION = {
    "Block 1: Exposition": ("I said who is in my story.", "I said where they are.", "I used a describing word (a dark wood)."),
    "Block 2: Rising Action": ("Something goes wrong in my story.", "I said how my character feels.", "I used 'but' or 'because'."),
    "Block 3: Climax": ("I wrote the most exciting part.", "I used a sound word (Crash!) or a short sentence.",
                        "I said what my character did."),
    "Block 4: Falling Action": ("I said what happened next.", "I said how my character feels now."),
    "Block 5: Resolution": ("The problem is fixed.", "I wrote an ending.", "Every sentence has a capital letter and a full stop."),
}

_ARRIVE = ("I said where my character is.", "I said what went wrong.", "I said how my character feels.")

EARLY_CHECKLISTS = {
    "Non-chronological Report": {
        "Block 1: Title": _TITLE,
        "Block 2: Introduction": ("I said what my topic is.",),
        "Block 3: Body Paragraphs": ("I wrote three or more true facts.", "I put facts about the same thing together.",
                                     "I used topic words.", "I used capital letters and full stops."),
        "Block 4: Conclusion": ("I wrote a last sentence about my topic.",),
    },
    "Explanatory Writing": {
        "Block 1: Title": ("My title starts with How or Why.",),
        "Block 2: Introduction": ("I said what I will explain.",),
        "Block 3: Main Body": ("I told it in the right order.", "I used first, next and then.", "I used 'because' or 'so'."),
        "Block 4: Conclusion": ("I wrote a last sentence to finish.",),
    },
    "Instructional Writing": {
        "Block 1: Title": ("My title starts with 'How to'.",),
        "Block 2: Introduction": ("I said what we will make or do.",),
        "Block 3: What You Need": ("I wrote a list of the things you need.",),
        "Block 4: Steps": ("I put the steps in order.", "I numbered my steps.", "Each step starts with a doing word (Cut, Mix, Put)."),
        "Block 5: Tips & Warnings": ("I wrote one helpful tip.",),
        "Block 6: Conclusion": ("I said what you have at the end.",),
    },
    "News Report": {
        "Block 1: Headline": ("My headline is short.", "It tells the big news."),
        "Block 2: Sub-headline (optional)": ("I wrote one more sentence about the news.",),
        "Block 3: Byline": ("I wrote my name.",),
        "Block 4: Lead Paragraph": ("I said who it is about.", "I said what happened.", "I said where and when."),
        "Block 5: Main Body": ("I told more about what happened.", "I wrote a number, like how many.", "I wrote what someone said.", "I said what changed because of it."),
        "Block 6: Conclusion": ("I said how people feel or what is different now.", "I said what will happen next."),
    },
    "Personal Recount": {
        "Block 1: Title": _TITLE,
        "Block 2: Introduction": ("I said who was there.", "I said where and when."),
        "Block 3: Main Body": ("I told what happened in order.", "I used first, then and after that.", "I said how I felt."),
        "Block 4: Conclusion": ("I said what I liked best.",),
    },
    "Autobiography": {
        "Block 1: Title": _TITLE,
        "Block 2: Introduction": ("I wrote my name and my age.", "I said where I live or was born."),
        "Block 3: Main Body": ("I told about when I was little.", "I told about my life now.", "I used 'I' and 'my'."),
        "Block 4: Conclusion": ("I said what I want to do when I am older.",),
    },
    "Biography": {
        "Block 1: Title": ("My title has the person's name.",),
        "Block 2: Introduction": ("I said who the person is.", "I said why people know them."),
        "Block 3: Main Body": ("I wrote true facts about their life.", "I put them in order.", "I used 'he', 'she' or 'they'."),
        "Block 4: Conclusion": ("I said why this person is special.",),
    },
    "Diary": {
        "Block 1: Day and Date": ("I wrote the day.",),
        "Block 2: Salutation": ("I wrote 'Dear Diary,'.",),
        "Block 3: Introduction": ("I said what kind of day it was.",),
        "Block 4: Main Body": ("I told what I did today.", "I used 'I'.", "I said how I felt."),
        "Block 5: Conclusion": ("I said what I hope for tomorrow.",),
        "Block 6: Closing / Sign-Off": ("I said goodbye and wrote my name.",),
    },
    "Balanced Argument": {
        "Block 1: Headline": ("My title asks a question.",),
        "Block 2: Introduction": ("I said what people disagree about.",),
        "Block 3: Main Body": ("I gave a reason for yes.", "I gave a reason for no.", "I used 'because' and 'but'."),
        "Block 4: Conclusion": ("I said what I think in the end.",),
    },
    "Opinion Piece": {
        "Block 1: Headline": ("My title says what I think.",),
        "Block 2: Introduction": ("I wrote 'I think...'.",),
        "Block 3: Main Body": ("I gave two reasons.", "I used 'because'."),
        "Block 4: Conclusion": ("I said what I think one more time.",),
    },
    "Formal Letter": {
        "Block 1: Header (Date, Address & Greeting)": ("I wrote the date.", "I wrote 'Dear' and the person's name."),
        "Block 2: Introduction": ("I said why I am writing.",),
        "Block 3: Main Body": ("I asked for what I need.", "I said why, using 'because'.", "I used polite words (please, thank you)."),
        "Block 4: Sign-Off (Conclusion, Closing & Signature)": ("I said thank you.", "I wrote my name."),
    },
    "Friendly Letter": {
        "Block 1: Header (Date, Address & Greeting)": ("I wrote the date.", "I wrote 'Dear' and my friend's name."),
        "Block 2: Opening Paragraph": ("I asked how my friend is.",),
        "Block 3: Main Body": ("I told my news.", "I said how I felt.", "I asked my friend a question."),
        "Block 4: Sign-Off (Closing, Signing Off & Name)": ("I said goodbye in a kind way.", "I wrote my name."),
    },
    "Persuasive Writing::Article": {
        "Block 1: Headline": ("My headline says what I want.",),
        "Block 2: Introduction": ("I said what I think.",),
        "Block 3: Main Body": ("I gave two reasons.", "I used 'because'."),
        "Block 4: Conclusion & Call to Action": ("I told the reader what to do.",),
    },
    "Persuasive Writing::Leaflet": {
        "Block 1: Eye-Catching Title": ("My title is short and exciting.",),
        "Block 2: Introduction / Why It Matters": ("I said why this is important.",),
        "Block 3: Key Sections": ("I wrote short sentences.", "I gave two good reasons."),
        "Block 4: Call to Action": ("I told the reader what to do (Come and join us!).",),
    },
    "Persuasive Writing::Speech": {
        "Block 1: Powerful Opening": ("I said hello to everyone.", "I said what my talk is about."),
        "Block 2: The Problem / Why Now": ("I said what is wrong.",),
        "Block 3: Main Arguments": ("I gave two reasons.", "I used 'we' and 'because'."),
        "Block 4: Memorable Closing": ("I told everyone what to do.", "I said thank you."),
    },
    "Persuasive Writing::Letter": {
        "Block 1: Your Address & Date": ("I wrote the date.",),
        "Block 2: Recipient & Salutation": ("I wrote 'Dear' and the person's name.",),
        "Block 3: Introduction & Purpose": ("I said what I want.",),
        "Block 4: Main Body": ("I gave two reasons.", "I used 'because'.", "I was polite."),
        "Block 5: Conclusion": ("I asked one more time and said please.",),
        "Block 6: Sign-Off": ("I wrote my name.",),
    },
    "Persuasive Writing::Advertisement": {
        "Block 1: Catchy Slogan": ("My slogan is short and fun to say.",),
        "Block 2: The Problem (Brief)": ("I asked the reader a question.",),
        "Block 3: The Solution": ("I said what it is.", "I used good describing words (fun, tasty, fast)."),
        "Block 4: Final Call to Action": ("I told the reader what to do (Try it today!).",),
    },
    "Hooks and opening sentences": {
        "Block 1: Core Hooks (Dialogue, Action & Description)": ("Start with someone talking.", "Start with someone doing something.",
                                                                 "Start with what the place looks like."),
        "Block 2: Sensory & Curiosity Hooks (Sound & Question)": ("Start with a sound word (Crash!).", "Start with a question."),
        "Block 3: Stretch Hooks (Inner Thought & Flash-Forward Clue)": ("Start with what someone is thinking.",),
    },
    "Scene Descriptions": {
        "Block 1: Wide Shot": ("I said where the place is.", "I said if it is day or night."),
        "Block 2: Zoom In": ("I said what you can see.", "I said what you can hear or smell.", "I used describing words."),
        "Block 3: Mood Reveal": ("I said how the place makes you feel.",),
    },
    "Character Descriptions": {
        "Block 1: First Impression": ("I said who the character is.", "I said what they look like."),
        "Block 2: STEAL in Detail": ("I said what they do.", "I wrote something they say.", "I used describing words."),
        "Block 3: Reveal": ("I told a secret or a surprise about them.",),
    },
    "Writing Dialogue": {
        "Block 1: Scene Setting": ("I said who is talking.", "I said where they are."),
        "Block 2: The Exchange": ("I put speech marks around the spoken words.", "I used 'said' or 'asked'.", "Both characters talk."),
        "Block 3: Aftermath": ("I said what they did next.",),
    },
    "Building Suspense & Tension": {
        "Block 1: Quiet Clue & Pace Shift": ("It starts quiet.", "I added a strange sound or a shadow."),
        "Block 2: Mounting Tension (4S & Suspense Tricks)": ("I used short sentences.", "I used a sound word (Creak!)."),
        "Block 3: Cliffhanger Peak": ("I said how scared my character feels.", "I stopped at an exciting part."),
    },
    "Problem & Conflict Starters": {
        "Block 1: Getting Lost": _ARRIVE,
        "Block 2: Losing Something Significant": _ARRIVE,
        "Block 3: Being Chased or Trapped": _ARRIVE,
        "Block 4: Being Singled Out (Outcast)": _ARRIVE,
    },
    "Circular & Reflective Endings": {
        "Block 1: Echo the Opening Setting": ("My character is back where the story started.",),
        "Block 2: Show Character Change (FAT Reflection)": ("I said how my character feels now.", "I said what they learned."),
        "Block 3: Final Resonant Line": ("I wrote a good last sentence.",),
    },
}

# Tip cards. Persuasive Writing shares one list for all five layouts.
EARLY_FEATURES = {
    "Non-chronological Report": ("Write true facts about one topic.", "Put facts about the same thing together.",
                                 "Use topic words, like 'beak' for a bird.", "Use 'and', 'but' and 'because'."),
    "Explanatory Writing": ("Tell how or why something happens.", "Put it in order: first, next, then.", "Use 'because' and 'so'."),
    "Instructional Writing": ("Start your title with 'How to'.", "Write a list of what you need.", "Number your steps.",
                              "Start each step with a doing word, like Cut or Mix."),
    "News Report": ("Write a short headline.", "Say who, what, where and when.", "Tell it like it already happened.",
                    "Add what someone said."),
    "Personal Recount": ("Tell about something you did.", "Use 'I' and 'we'.", "Put it in order: first, then, after that.",
                         "Say how you felt."),
    "Autobiography": ("Write about your own life.", "Use 'I' and 'my'.", "Start with when you were little."),
    "Biography": ("Write about a real person's life.", "Use 'he', 'she' or 'they'.", "Put the facts in order.",
                  "Say why they are special."),
    "Diary": ("Start with 'Dear Diary,'.", "Write about your day.", "Use 'I'.", "Say how you felt."),
    "Balanced Argument": ("Give a reason for yes.", "Give a reason for no.", "Use 'but' to show the other side.",
                          "Say what you think at the end."),
    "Opinion Piece": ("Start with 'I think'.", "Give reasons with 'because'.", "Say what you think again at the end."),
    "Formal Letter": ("Start with 'Dear' and a name.", "Say why you are writing.", "Use polite words.", "End with your name."),
    "Friendly Letter": ("Start with 'Dear' and a name.", "Tell your news.", "Ask your friend a question.", "Say goodbye and write your name."),
    "Persuasive Writing": ("Say what you want.", "Give two good reasons.", "Use 'because'.", "Talk to the reader with 'you'.",
                           "End by telling the reader what to do."),
}
