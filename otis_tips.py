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
    "News": ["Short, punchy headline", "First paragraph: the 5Ws", "Main body: P.E.E.L. paragraphs, with a number fact first and a witness quote second", "End with the effect on the community"],
    "Instruction": ["List what you need first", "Start each step with a bossy verb", "Use First, Next, Finally"],
    "Explanatory": ["Title starts with How or Why", "Use because, so and as a result", "Keep it in the present tense"],
    "Report": ["Open by saying what the topic is", "One subheading per idea", "Facts only, in formal words"],
    "Recount": ["Past tense", "Time order: First, Later, Finally", "End with how you felt"],
    "Diary": ["Start with Dear Diary", "Write as I", "Share secret thoughts and feelings"],
    "Letter": ["Greeting, message, sign-off", "Say why you are writing in line one", "Match the voice to the reader"],
    "Review": ["Say what it is", "Give one good point and one weaker point", "Finish with a star rating and who would like it"],
    "Adventure": ["Hook: start in the action", "Give your hero a problem", "Short sentences for danger"],
    "Mystery": ["Start with something odd", "Drop three clues", "Reveal the answer at the very end"],
    "Fantasy": ["Show one magic rule", "Describe with all five senses", "Magic should cost something"],
    "Descri": ["Show, don't tell", "Use the five senses", "Zoom in from big to tiny"],
    "Opinion": ["State your opinion early: I believe, In my opinion", "Back it up with reasons, facts and examples", "Say what other people think, then why you disagree"],
    "Realistic": ["5 parts: opening, build-up, problem, solution, ending", "Show feelings through actions", "Use speech to move the story on"],
    "Story": ["5 parts: opening, build-up, problem, solution, ending", "Show feelings through actions", "Use speech to move the story on"],
}

# Cheat codes for one part of a text type: "text type": {"part name": [tips]}. They are shown instead of the list above.
PART_CODES = {
    "News Report": {
        "Lead Paragraph": ["Tick off the 5Ws: who, what, where, when, why", "Put the biggest news in the first sentence"],
        "Main Body": ["**First evidence: a number fact.** Pick one that fits your topic, like how much rain fell, how deep the snow was or how many people were hurt",
                      "**Second evidence: a quote** from an eyewitness or bystander, in speech marks",
                      "For the effect, start with As a result or Because of this"],
        "Conclusion": ["Say how it affected the community: who was helped, hurt or changed?", "Then say what happens next"],
    },
}


def cheat_code(subgenre, part):
    """Otis's tips for this part, or for the whole text type, or [] when he has none."""
    special = next((tips for name, tips in PART_CODES.get(subgenre, {}).items() if name in part), None)   # parts can be joined
    if special:
        return special
    return next((tips for name, tips in CHEAT_CODES.items() if name.lower() in subgenre.lower()), [])
