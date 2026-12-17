"""Everything Otis says. Edit the words between the quotes, save, and reboot the app."""

# One entry per page: "word from the menu name": ("headline", "tip")
PAGE_TIPS = {
    "Home": ("Ready for today's adventure?", "Pick the Writing Dojo to build a piece, or the Marking Arena to check one."),
    "Writing Dojo": ("Build it block by block!", "Read the example first, then write one part at a time."),
    "Marking Arena": ("Check before you send!", "Read it aloud. Do you stop for breath? That may need a full stop."),
    "Reading": ("Read like a writer!", "Spot one strong verb you could borrow."),
    "Vocabulary Vault": ("Collect power words!", "Save 3 words, then use 1 today."),
    "Grammar": ("Sharpen your sentences!", "Capital letter at the start, punctuation at the end."),
    "Language Arts": ("Level up your style!", "Try one simile: as ___ as a ___."),
    "Spelling": ("Sound it out!", "Clap the syllables and spell one chunk at a time."),
    "Game": ("Play and learn!", "Read the whole sentence before you choose."),
    "Progress": ("Look how far you've come!", "Rewrite an old piece and beat your score."),
}

# Cheat codes: "word from the genre name": [three short tips]
# The first match wins, so keep longer names (like Autobiography) above shorter ones.
CHEAT_CODES = {
    "Autobiography": ["Write as I and my", "Go in time order", "Say how you felt and why it mattered"],
    "Biography": ["Write as he, she or they", "Include dates and places", "End with why this person matters"],
    "Persuasive": ["AFOREST: alliteration, facts, opinions, rhetorical questions, emotion, statistics, three", "One reason per paragraph", "End by telling the reader what to do"],
    "Discussion": ["Give both sides", "Link with However and On the other hand", "Save your opinion for the end"],
    "News": ["Short, punchy headline", "First line: who, what, where, when", "Add a quote from a witness"],
    "Instruction": ["List what you need first", "Start each step with a bossy verb", "Use First, Next, Finally"],
    "Explanation": ["Title starts with How or Why", "Use because, so and as a result", "Keep it in the present tense"],
    "Report": ["Open by saying what the topic is", "One subheading per idea", "Facts only, in formal words"],
    "Recount": ["Past tense", "Time order: First, Later, Finally", "End with how you felt"],
    "Diary": ["Start with Dear Diary", "Write as I", "Share secret thoughts and feelings"],
    "Letter": ["Greeting, message, sign-off", "Say why you are writing in line one", "Match the voice to the reader"],
    "Review": ["Say what it is", "Give one good point and one weaker point", "Finish with a star rating and who would like it"],
    "Adventure": ["Hook: start in the action", "Give your hero a problem", "Short sentences for danger"],
    "Mystery": ["Start with something odd", "Drop three clues", "Reveal the answer at the very end"],
    "Fantasy": ["Show one magic rule", "Describe with all five senses", "Magic should cost something"],
    "Descri": ["Show, don't tell", "Use the five senses", "Zoom in from big to tiny"],
    "Story": ["5 parts: opening, build-up, problem, solution, ending", "Show feelings through actions", "Use speech to move the story on"],
}
