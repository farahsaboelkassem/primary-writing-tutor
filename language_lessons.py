"""Language Arts (vocabulary and language) lessons for The Writing Adventure.

HOW IT IS ORGANISED
-------------------
* ONE list of lessons for everyone (no upper / lower primary split). Lessons are grouped into
  TOPICS and each topic into SUBTOPICS. See TOPICS at the bottom of this file.
* Every lesson lists the Cambridge Primary English 0058 framework codes it covers ("codes",
  the Rv and Wv vocabulary and language objectives). The stage is read from those codes
  (3Rv.01 = Stage 3), so lessons inside a subtopic run easiest first.
* To add a lesson: write it in a list below, then add its id to a subtopic in TOPICS.

HOW TO EDIT
-----------
* A lesson has: id, emoji, title, blurb, codes, intro, rules (a heading, some text and
  examples) and a tip.
* Practice questions use Q(kind, question, correct_answer, [wrong answers], explanation).
  - kind is "spot" (reading: find it, understand it) or "use" (writing: apply it).
  - Always type the CORRECT answer first. The app shuffles the answers for the child.
  - Keep the wrong answers believable but clearly wrong.
* Use **double asterisks** for bold. Use ___ for a gap in a question.
* Keep every lesson id unique and do not change ids after children have saved
  progress, because progress is stored against the id.
"""


def Q(kind, question, correct, wrong, why):
    return {"kind": kind, "q": question, "options": [correct] + list(wrong), "why": why}


def R(title, text, examples=()):
    return {"title": title, "text": text, "examples": list(examples)}


# =====================================================================
# LOWER PRIMARY (3Rv.01-07 reading, 3Wv.01-07 writing)
# =====================================================================
LOWER_LESSONS = [
    {
        "id": "lv_context",
        "emoji": "🔎",
        "title": "Clues in the sentence",
        "blurb": "Work out a tricky word from the words around it.",
        "codes": ["3Rv.01"],
        "intro": "When you meet a word you do not know, do not give up. The other words in the sentence are clues.",
        "rules": [
            R("Read around the word", "Look at the words before and after the tricky word.",
              ["The enormous elephant was so big that it blocked the whole road. (enormous = very big)"]),
            R("Look for clue words", "Words like because, but, so and like often give clues about the meaning.",
              ["The soup was scalding. I burnt my tongue. (scalding = very hot)"]),
            R("Check your guess", "Put your guess in place of the tricky word and read the sentence again. Does it make sense?", []),
        ],
        "tip": "Cover the tricky word and ask yourself: what word would fit here?",
        "questions": [
            Q("spot", "What does **gigantic** mean? The gigantic tree was so tall that it reached above the clouds.", "very big",
              ["very small", "very old"], "The tree reached above the clouds, so gigantic means very big."),
            Q("spot", "What does **exhausted** mean? After running the race, Sam was exhausted. He fell asleep on the sofa.", "very tired",
              ["very hungry", "very happy"], "Falling asleep is a clue that Sam was very tired."),
            Q("spot", "What does **fragile** mean? Be careful with the glass vase. It is fragile and could break easily.", "easily broken",
              ["very heavy", "very colourful"], "The sentence says it could break easily."),
            Q("spot", "What does **ravenous** mean? The children had not eaten all day, so they were ravenous.", "very hungry",
              ["very sleepy", "very cold"], "They had not eaten all day, which is the clue."),
            Q("spot", "Choose the word that fits the gap: The lake was so ___ that we could see every pebble at the bottom.", "clear",
              ["muddy", "noisy"], "You can only see the pebbles if the water is clear."),
            Q("spot", "What does **timid** mean? Mia was timid. She hid behind her mum and would not speak to anyone.", "shy and scared",
              ["loud and cheerful", "angry"], "Hiding and not speaking are clues that she was shy and scared."),
            Q("spot", "What does **dreary** mean? It was a dreary, grey day. The rain fell and nobody wanted to play outside.", "gloomy and dull",
              ["bright and sunny", "exciting"], "Grey and rainy are clues that the day was gloomy."),
        ],
    },
    {
        "id": "lv_synonyms",
        "emoji": "🔁",
        "title": "Synonyms for everyday words",
        "blurb": "Swap big, little and good for better words.",
        "codes": ["3Rv.02", "3Wv.02"],
        "intro": "Synonyms are words that mean almost the same thing. Swapping a plain word for a better synonym makes writing more interesting.",
        "rules": [
            R("Big, little and good", "These words are used a lot. Try some of their synonyms.",
              ["big → huge, enormous, gigantic", "little → tiny, small, miniature", "good → excellent, wonderful, kind"]),
            R("Pick the best fit", "Synonyms do not mean exactly the same thing. Choose the one that suits your sentence.", ["a gigantic dragon", "a tiny ant"]),
            R("Collect interesting words", "When you read a story and find a word you like, write it down in your word list.", []),
        ],
        "tip": "Next time you write big, little or good, stop and ask: is there a better word?",
        "questions": [
            Q("spot", "Which word means almost the same as **big**?", "enormous",
              ["tiny", "gentle"], "Enormous means very big."),
            Q("spot", "Which word is a synonym for **little**?", "tiny",
              ["huge", "loud"], "Tiny means very small."),
            Q("spot", "Which word is a synonym for **good**?", "excellent",
              ["terrible", "empty"], "Excellent means very good."),
            Q("use", "Choose the best synonym for **big**: A ___ dragon roared above the castle.", "gigantic",
              ["tiny", "sleepy"], "Gigantic is a strong word for very big."),
            Q("use", "Choose the best word: We had a ___ holiday by the sea.", "wonderful",
              ["terrible", "wet"], "Wonderful is a stronger word than nice."),
            Q("spot", "Which pair are synonyms?", "happy and cheerful",
              ["hot and cold", "big and small"], "Happy and cheerful mean almost the same."),
            Q("spot", "Which word would NOT be a good swap for **big**?", "tiny",
              ["huge", "giant"], "Tiny is the opposite of big."),
        ],
    },
    {
        "id": "lv_dictionary",
        "emoji": "📘",
        "title": "Alphabet order and dictionaries",
        "blurb": "Find words fast and build your own word list.",
        "codes": ["3Rv.03", "3Wv.07"],
        "intro": "Dictionaries and glossaries put words in alphabetical order. If you know how, you can find any word quickly.",
        "rules": [
            R("Alphabetical order", "Look at the first letter. If two words start with the same letter, look at the second letter.",
              ["apple, bed, cat, dog", "table, tent, tiger (ta comes before te, and te before ti)"]),
            R("Guide words", "The two words at the top of a dictionary page show the first and last word on that page.", []),
            R("Dictionary and thesaurus", "A dictionary tells you what a word means. A thesaurus gives you synonyms. Keep your own list of interesting words too.", []),
        ],
        "tip": "Say the alphabet in your head if you get stuck: A B C D E F G ...",
        "questions": [
            Q("spot", "Which list is in alphabetical order?", "apple, bed, cat, dog",
              ["bed, apple, cat, dog", "apple, cat, bed, dog"], "A comes before B, B before C and C before D."),
            Q("spot", "Which word comes first in a dictionary?", "plane",
              ["plum", "pond"], "Plane comes before plum because a comes before u. Both come before pond."),
            Q("spot", "Which word comes last in alphabetical order?", "stamp",
              ["slide", "snail"], "sl, sn, st: t is the last of these letters."),
            Q("spot", "A page has the guide words **fish** and **flower**. Which word is on that page?", "flame",
              ["frog", "fork"], "Flame comes after fish and before flower."),
            Q("use", "Which tool would you use to find a word that means the same as **happy**?", "A thesaurus",
              ["An atlas", "A calendar"], "A thesaurus lists synonyms."),
            Q("use", "Which tool tells you what an unknown word means?", "A dictionary",
              ["A thesaurus", "A timetable"], "A dictionary explains meanings."),
            Q("use", "Put these words in alphabetical order: **tiger, tent, table**", "table, tent, tiger",
              ["tent, table, tiger", "tiger, tent, table"], "ta comes before te, and te comes before ti."),
        ],
    },
    {
        "id": "lv_impact",
        "emoji": "💥",
        "title": "Words with impact",
        "blurb": "Adjectives and noun phrases that paint a picture.",
        "codes": ["3Rv.04", "3Wv.05"],
        "intro": "Some words make the reader see, hear or feel something strongly. Good writers choose them carefully.",
        "rules": [
            R("Adjectives", "An adjective describes a noun. A strong adjective makes a stronger picture.",
              ["a dark forest → a gloomy, tangled forest"]),
            R("Noun phrases", "A noun phrase is a noun with describing words around it.",
              ["the tall, silver rocket", "a bag of shiny gold coins"]),
            R("Precise words", "Choose the exact word. A cottage is more precise than a house. Stomped is more precise than walked.", []),
        ],
        "tip": "Ask yourself: what picture will this word put in the reader’s head?",
        "questions": [
            Q("spot", "Which sentence creates the strongest picture?", "A fierce, howling storm battered the tiny cottage.",
              ["There was a storm.", "A storm was there at the cottage."], "It uses strong adjectives and a strong verb."),
            Q("spot", "Which part is a noun phrase? **The tall, silver rocket zoomed into space.**", "The tall, silver rocket",
              ["zoomed into space", "into space"], "It is a noun with describing words around it."),
            Q("spot", "Which adjective makes the cake sound the most tempting?", "scrumptious",
              ["ordinary", "plain"], "Scrumptious is a strong, tasty word."),
            Q("use", "Choose the best word to make a scary giant: The ___ giant stomped through the village.", "terrifying",
              ["friendly", "tiny"], "Terrifying makes the giant sound frightening."),
            Q("use", "Which noun phrase is the most interesting?", "a crooked, moss-covered cottage",
              ["a house", "a nice house"], "It gives lots of detail."),
            Q("use", "Which verb has the most impact? The monster ___ into the room.", "burst",
              ["went", "moved"], "Burst is a strong, sudden verb."),
            Q("spot", "Why is **sparkling** a good word in: The sparkling river twinkled in the sunlight?", "It helps us picture the river",
              ["It tells us the time", "It joins two sentences"], "Sparkling helps the reader see the water."),
        ],
    },
    {
        "id": "lv_dialogue",
        "emoji": "🗨️",
        "title": "Better verbs for dialogue",
        "blurb": "Go beyond said to show how someone speaks.",
        "codes": ["3Rv.05", "3Wv.03"],
        "intro": "Said is a fine word, but other verbs can tell us how a character feels or sounds.",
        "rules": [
            R("Introduce and conclude speech", "These verbs can come before or after the spoken words.",
              ["“Stop!” shouted Ben.", "Mia whispered, “Be quiet.”"]),
            R("Match the feeling", "shouted (loud or angry), whispered (secret), sighed (sad or tired), giggled (funny), muttered (grumpy), exclaimed (excited), asked and replied (questions and answers).", []),
            R("Do not overdo it", "Sometimes said is the best choice. Use fancy verbs when they add something.", []),
        ],
        "tip": "Read the speech out loud in the voice the verb suggests.",
        "questions": [
            Q("spot", "Which verb shows someone spoke very quietly? “Don’t wake the baby,” she ___.", "whispered",
              ["roared", "shouted"], "Whispered means spoke very quietly."),
            Q("spot", "What does the verb tell us? **“I don’t want to go,” muttered Tom.**", "Tom is grumpy and speaking quietly",
              ["Tom is very excited", "Tom is asking a question"], "Muttered suggests a quiet, grumpy voice."),
            Q("spot", "Which verb best shows excitement? “We won the cup!” she ___.", "cheered",
              ["sighed", "mumbled"], "Cheered shows excitement."),
            Q("use", "Choose the best verb: “Where is my hat?” Dad ___.", "asked",
              ["sobbed", "giggled"], "It is a question, so asked fits."),
            Q("use", "Choose the best verb: “Ouch! That hurt!” he ___.", "yelped",
              ["whispered", "hummed"], "Yelped is a sudden, sharp sound."),
            Q("use", "Choose the best verb for a sad character: “I miss my friends,” she ___.", "sighed",
              ["cheered", "laughed"], "Sighed shows sadness."),
            Q("spot", "Which verb tells us someone is annoyed? “Hurry up!” Mum ___.", "snapped",
              ["sang", "giggled"], "Snapped shows she is cross."),
        ],
    },
    {
        "id": "lv_openers",
        "emoji": "🌅",
        "title": "Sentence openings: time, place and manner",
        "blurb": "Start your sentences in different ways.",
        "codes": ["3Rv.06", "3Wv.04"],
        "intro": "How a sentence starts changes how the reader feels. An opener can tell us when, where or how something happens.",
        "rules": [
            R("Time", "Tells us when.", ["Later that day,", "Early in the morning,", "After lunch,"]),
            R("Place", "Tells us where.", ["In the distance,", "Under the old bridge,", "Across the valley,"]),
            R("Manner", "Tells us how.", ["Slowly and carefully,", "Quietly,", "With a loud roar,"]),
            R("Comma", "Put a comma after the opener.", ["Later that day, we went home."]),
        ],
        "tip": "Try starting three sentences in a row in three different ways.",
        "questions": [
            Q("spot", "Which opener tells us **when**?", "Later that day,",
              ["In the distance,", "Slowly and carefully,"], "Later that day is about time."),
            Q("spot", "Which opener tells us **where**?", "Under the old bridge,",
              ["After breakfast,", "Quickly and quietly,"], "Under the old bridge is about place."),
            Q("spot", "What does the opener tell us? **Slowly and carefully, Dan opened the box.**", "How Dan opened the box",
              ["When Dan opened the box", "Where Dan opened the box"], "Slowly and carefully is about manner."),
            Q("use", "Choose an opener of time: ___, we went home.", "Later that afternoon",
              ["In the distance", "With a great roar"], "Later that afternoon tells us when."),
            Q("use", "Choose an opener of place: ___, a lighthouse flashed.", "In the distance",
              ["Early one morning", "Quickly and quietly"], "In the distance tells us where."),
            Q("use", "Choose an opener of manner: ___, the cat crept towards the bird.", "Silently and slowly",
              ["Last Tuesday", "Beside the shed"], "Silently and slowly tells us how."),
            Q("use", "Which sentence is punctuated correctly?", "Early in the morning, the farmer fed the hens.",
              ["Early in the morning the farmer, fed the hens.", "Early, in the morning the farmer fed the hens."],
              "The comma goes after the whole opener."),
        ],
    },
    {
        "id": "lv_sound",
        "emoji": "🔔",
        "title": "Sound words and simple figurative language",
        "blurb": "Onomatopoeia, alliteration and similes.",
        "codes": ["3Rv.07", "3Wv.06"],
        "intro": "Some words sound like the noise they describe. Figurative language uses words in a special way to help us picture something.",
        "rules": [
            R("Onomatopoeia", "A word that sounds like its meaning.", ["buzz", "splash", "crash", "hiss", "pop", "sizzle"]),
            R("Alliteration", "Words that start with the same sound.", ["slippery snakes slid slowly"]),
            R("Simile", "A comparison using like or as.", ["as quick as a flash", "ran like the wind"]),
        ],
        "tip": "Say the sound word out loud. Does it sound like the noise?",
        "questions": [
            Q("spot", "Which word is onomatopoeia?", "sizzle",
              ["sausage", "hungry"], "Sizzle sounds like the noise of frying."),
            Q("spot", "Which sentence contains a simile?", "The baby was as quiet as a mouse.",
              ["The baby was asleep.", "The baby slept in a cot."], "It compares the baby to a mouse using as."),
            Q("spot", "Which words begin with the same sound (alliteration)?", "slippery snakes slid slowly",
              ["the old cat sat", "a green frog jumped"], "Slippery, snakes, slid and slowly all start with s."),
            Q("spot", "Which word imitates the sound of a clock?", "tick-tock",
              ["clock", "time"], "Tick-tock sounds like a clock."),
            Q("use", "Choose the best sound word: The balloon burst with a loud ___!", "bang",
              ["blue", "float"], "Bang sounds like a burst."),
            Q("use", "Finish the simile: as fast as a ___", "cheetah",
              ["snail", "pillow"], "A cheetah is very fast."),
            Q("use", "Which sentence uses onomatopoeia?", "The rain went pitter-patter on the roof.",
              ["The rain fell all night.", "It was a rainy night."], "Pitter-patter sounds like the rain."),
        ],
    },
    {
        "id": "lv_topic_words",
        "emoji": "🔭",
        "title": "Topic words",
        "blurb": "Use the right special words for a topic.",
        "codes": ["3Wv.01"],
        "intro": "Every topic has its own special words. Using them correctly makes your writing clear and clever.",
        "rules": [
            R("Weather", "Words for the weather.", ["forecast", "thunder", "drizzle", "temperature"]),
            R("Space", "Words about space.", ["planet", "orbit", "astronaut", "galaxy"]),
            R("Animals", "Words about animals.", ["habitat", "predator", "prey", "mammal"]),
            R("Science", "Words about finding things out.", ["experiment", "observe", "result"]),
        ],
        "tip": "Before you write about a topic, list five special words you could use.",
        "questions": [
            Q("use", "Which word belongs in a piece about **space**?", "orbit",
              ["recipe", "fraction"], "Planets move in an orbit."),
            Q("use", "Which word belongs in a piece about **the weather**?", "forecast",
              ["galaxy", "habitat"], "A forecast tells us what the weather will be like."),
            Q("use", "Choose the best word: A lion hunts its ___ (the animal it catches).", "prey",
              ["orbit", "forecast"], "Prey is an animal that is hunted."),
            Q("use", "Choose the best word: The place where an animal lives is its ___.", "habitat",
              ["planet", "thunder"], "An animal’s home environment is its habitat."),
            Q("spot", "Which word does NOT belong with the others? **planet, orbit, galaxy, drizzle**", "drizzle",
              ["planet", "orbit"], "Drizzle is about weather. The others are about space."),
            Q("use", "Choose the best word for a cooking piece: First, ___ the eggs into the bowl.", "crack",
              ["orbit", "gallop"], "You crack eggs when you cook."),
            Q("use", "Choose the best word: A scientist makes a careful ___ to find out how plants grow.", "experiment",
              ["habitat", "costume"], "A scientist does an experiment to test an idea."),
        ],
    },
]


# =====================================================================
# UPPER PRIMARY (6Rv.01-06 reading, 6Wv.01-06 writing)
# =====================================================================
UPPER_LESSONS = [
    {
        "id": "uv_context",
        "emoji": "🔎",
        "title": "Meaning from context",
        "blurb": "Unfamiliar words and old-fashioned phrases.",
        "codes": ["6Rv.01"],
        "intro": "Unfamiliar words and phrases, including old-fashioned ones from older stories, can be worked out from the words around them.",
        "rules": [
            R("Use the surrounding sentences", "Look for clues before and after, for examples, and for contrasts with words like but and however.", []),
            R("Old-fashioned phrases", "Older stories use phrases we rarely use now.",
              ["to and fro = back and forth", "ere long = before long", "in a trice = in an instant", "I beg your pardon = please say that again"]),
            R("Test your guess", "Replace the phrase with your guess and reread. Does the sentence still make sense?", []),
        ],
        "tip": "Treat each unfamiliar phrase like a puzzle and look for the clues.",
        "questions": [
            Q("spot", "What does **to and fro** mean? The pendulum swung to and fro, never stopping.", "back and forth",
              ["up and down", "round and round"], "A pendulum swings back and forth."),
            Q("spot", "What does **in a trice** mean? The magician hid the coin in a trice. Nobody saw him move.", "very quickly",
              ["very slowly", "with great difficulty"], "Nobody saw him move, so it was very fast."),
            Q("spot", "What does **ere long** mean? “Fear not; ere long the storm will pass.”", "before long",
              ["very long ago", "after a long time"], "Ere is an old word for before."),
            Q("spot", "What does **the apple of his eye** mean? Grandpa adored his little granddaughter. She was the apple of his eye.", "someone he loved dearly",
              ["something he ate", "something he feared"], "The word adored is the clue."),
            Q("spot", "What does **bewildered** mean? She was bewildered by the maze of corridors. Every turn looked the same, and she had no idea where to go.", "confused",
              ["delighted", "bored"], "Having no idea where to go is a clue."),
            Q("spot", "What does **“I beg your pardon?”** most likely mean when someone did not hear? “I beg your pardon? I did not catch what you said.”", "Please say that again",
              ["I am begging for money", "Go away"], "The next sentence is the clue."),
            Q("spot", "What does **meagre** mean? The family had only a meagre meal: one thin slice of bread each.", "small and not enough",
              ["huge and tasty", "hot and spicy"], "One thin slice each shows it was not much."),
        ],
    },
    {
        "id": "uv_origins",
        "emoji": "🌍",
        "title": "Word origins and derivations",
        "blurb": "Roots and words borrowed from other languages.",
        "codes": ["6Rv.02"],
        "intro": "Many English words come from other languages. Knowing where a word comes from can help you work out what it means.",
        "rules": [
            R("Latin roots", "Many words are built on Latin roots.",
              ["aqua (water): aquarium, aquatic", "port (carry): transport, export", "spect (look): inspect, spectator", "dict (say): predict, dictate"]),
            R("Greek roots", "Many scientific words come from Greek.",
              ["tele (far): telephone, telescope", "photo (light): photograph", "bio (life): biology", "graph (write): autograph"]),
            R("Borrowed words", "English has borrowed words from all over the world.",
              ["ballet (French)", "pizza (Italian)", "tsunami (Japanese)", "kindergarten (German)", "safari (Swahili)", "pyjamas (Hindi and Urdu)"]),
            R("Word families", "Words with the same root belong to the same family.", ["telephone, television, telescope"]),
        ],
        "tip": "If you meet a new long word, look for a root you already know.",
        "questions": [
            Q("spot", "Which language did the word **tsunami** come from?", "Japanese",
              ["French", "Italian"], "Tsunami is a Japanese word."),
            Q("spot", "The Latin root **aqua** means water. Which word is linked to it?", "aquarium",
              ["telescope", "biology"], "An aquarium holds water and fish."),
            Q("spot", "The Greek root **tele** means far away. What does a **telescope** let you do?", "See things far away",
              ["Hear very quiet sounds", "Measure time"], "Tele means far and scope means to look."),
            Q("spot", "Which word came into English from Italian?", "pizza",
              ["kindergarten", "safari"], "Kindergarten is from German and safari is from Swahili."),
            Q("use", "The root **bio** means life. Which word means the study of living things?", "biology",
              ["geography", "astronomy"], "Biology is the study of life."),
            Q("use", "Which word is in the same family as **transport** (port means carry)?", "export",
              ["expect", "expand"], "Export also comes from the root port."),
            Q("use", "The Latin root **spect** means look. What does a **spectator** do?", "Watches",
              ["Writes", "Carries"], "A spectator looks on at an event."),
        ],
    },
    {
        "id": "uv_word_bank",
        "emoji": "🗂️",
        "title": "Collecting powerful words and synonyms",
        "blurb": "Word lists, dictionaries and thesauruses.",
        "codes": ["6Rv.03", "6Wv.06"],
        "intro": "Strong writers collect interesting words from their reading and keep their own lists. Dictionaries and thesauruses help them choose and check words.",
        "rules": [
            R("Collect as you read", "Write down the word, its meaning and the sentence you found it in. You can save words in the Vocabulary Vault.", []),
            R("Thesaurus", "A thesaurus lists synonyms. Check each one in a dictionary so you use the right shade of meaning.", []),
            R("Dictionary", "A dictionary gives meaning, word class, spelling, pronunciation and origin.", []),
        ],
        "tip": "A word you have used three times is a word you now own.",
        "questions": [
            Q("spot", "Which tool should you use to find alternatives for **angry**?", "A thesaurus",
              ["An atlas", "A timetable"], "A thesaurus lists synonyms."),
            Q("spot", "Which of these is a synonym for **reluctant**?", "unwilling",
              ["eager", "delighted"], "Reluctant means not wanting to do something."),
            Q("spot", "Which synonym for **walk** fits best? The soldiers ___ in perfect time across the square.", "marched",
              ["strolled", "tiptoed"], "Soldiers march in time."),
            Q("use", "A thesaurus suggests gaze, glance and glare for look. Which fits? She ___ angrily at the boy who broke her model.", "glared",
              ["glanced", "gazed"], "Glared means a long, angry look."),
            Q("use", "Why should you check a thesaurus word in a dictionary before using it?", "Synonyms can have different shades of meaning",
              ["All synonyms mean exactly the same", "Dictionaries spell words differently"], "Words that are similar can still have different strengths."),
            Q("spot", "What is the most useful thing to record when you find an interesting word in a book?", "The word, its meaning and the sentence it was in",
              ["Only the page number", "Only the first letter"], "That gives you everything you need to use it again."),
            Q("use", "Which synonym for **said** best suits an excited character? “We found the treasure!” she ___.", "exclaimed",
              ["mumbled", "whispered"], "Exclaimed shows excitement."),
        ],
    },
    {
        "id": "uv_writer_choice",
        "emoji": "🎯",
        "title": "A writer’s choice of language",
        "blurb": "How words affect the reader.",
        "codes": ["6Rv.04"],
        "intro": "Writers choose words on purpose. The choices change how we feel about a character, a place or an event.",
        "rules": [
            R("Words carry feelings", "Some words sound positive and others negative, even when the meaning is close.",
              ["curious (positive) / nosy (negative)", "determined / stubborn"]),
            R("Verb choice", "A verb can show mood and movement.", ["The cat crept towards the bird.", "He stormed out of the room."]),
            R("Comment on the effect", "Say what the word makes the reader feel or picture.", ["The word shrieked makes the scream sound sharp and frightening."]),
        ],
        "tip": "Use the sentence starter: this word makes the reader feel…",
        "questions": [
            Q("spot", "Which description makes the dog sound frightening?", "The snarling dog bared its teeth.",
              ["The dog sat quietly.", "The dog wagged its tail."], "Snarling and bared its teeth suggest danger."),
            Q("spot", "Why has the writer chosen the verb **crept**? The cat crept towards the bird.", "To show the cat is moving slowly and secretly",
              ["To show the cat is running fast", "To show the cat is tired"], "Crept suggests slow, quiet movement."),
            Q("spot", "Which word suggests criticism?", "nosy",
              ["curious", "interested"], "Nosy has a negative feeling."),
            Q("spot", "What effect does **gloomy** have? A gloomy castle loomed over the village.", "It makes the setting seem dark and unwelcoming",
              ["It makes the setting seem cheerful", "It tells us the time of day"], "Gloomy gives a dark, sad mood."),
            Q("spot", "The writer says the boy **stormed** out of the room. What does this suggest?", "He was angry",
              ["He was sleepy", "He was shy"], "Stormed suggests anger."),
            Q("use", "Which word choice makes the character sound admirable?", "determined",
              ["stubborn", "pig-headed"], "Determined is positive."),
            Q("use", "Which sentence explains the effect of a word choice best?", "The word shrieked makes the scream sound sharp and frightening.",
              ["The word shrieked is a verb.", "The writer used the word shrieked."], "It comments on the effect on the reader."),
        ],
    },
    {
        "id": "uv_idioms",
        "emoji": "💬",
        "title": "Figurative expressions and idioms",
        "blurb": "Sayings that do not mean what they say.",
        "codes": ["6Rv.05"],
        "intro": "An idiom is a saying whose meaning is different from its words. You cannot work it out word by word.",
        "rules": [
            R("Common idioms", "Learn what they really mean.",
              ["as cool as a cucumber = very calm", "crying crocodile tears = pretending to be sad", "break the ice = start a friendly conversation", "piece of cake = very easy", "let the cat out of the bag = reveal a secret", "under the weather = feeling ill", "once in a blue moon = very rarely"]),
            R("Do not take them literally", "If a phrase sounds strange when you take it word for word, it might be an idiom.", ["It is raining cats and dogs. (very heavily)"]),
        ],
        "tip": "Use context to decide if a phrase is literal or an idiom.",
        "questions": [
            Q("spot", "What does **as cool as a cucumber** mean? Despite the loud thunder, Ana stayed as cool as a cucumber.", "Very calm",
              ["Very cold", "Very fresh"], "Ana stayed calm."),
            Q("spot", "What does it mean when someone is **crying crocodile tears**?", "Pretending to be sad",
              ["Crying very loudly", "Crying about animals"], "Crocodile tears are not real."),
            Q("spot", "What does **under the weather** mean? “I’m feeling under the weather today,” said Dad.", "Slightly ill",
              ["Standing in the rain", "Very happy"], "It means not feeling well."),
            Q("spot", "Which idiom means the same as **to reveal a secret**?", "let the cat out of the bag",
              ["break the ice", "hit the nail on the head"], "Let the cat out of the bag means to reveal a secret."),
            Q("use", "Choose the idiom: The maths test was a ___. I finished in ten minutes.", "piece of cake",
              ["blue moon", "cold shoulder"], "Piece of cake means very easy."),
            Q("use", "Choose the idiom: We only see my cousin ___.", "once in a blue moon",
              ["under the weather", "as cool as a cucumber"], "Once in a blue moon means very rarely."),
            Q("spot", "Why is it a mistake to read **raining cats and dogs** literally?", "It really means it is raining very heavily",
              ["It means animals are falling", "It means it is snowing"], "Idioms do not mean what the words say."),
        ],
    },
    {
        "id": "uv_imagery",
        "emoji": "🖼️",
        "title": "Figurative language and imagery",
        "blurb": "Similes, metaphors and personification.",
        "codes": ["6Rv.06", "6Wv.05"],
        "intro": "Figurative language describes one thing by comparing it with another. It creates a picture in the reader’s mind and goes beyond the literal.",
        "rules": [
            R("Simile", "A comparison using like or as.", ["The sun was like a golden coin."]),
            R("Metaphor", "Says one thing is another.", ["The sun was a golden coin."]),
            R("Personification", "Gives human actions to things that are not human.", ["The wind whispered through the trees."]),
            R("Explain the effect", "Say what picture it creates and why it works.", ["This makes the reader picture a round, shiny sun."]),
        ],
        "tip": "A simile says like or as. A metaphor says it is.",
        "questions": [
            Q("spot", "Which sentence is a metaphor?", "The classroom was a zoo.",
              ["The classroom was like a zoo.", "The classroom was very noisy."], "It says the classroom was a zoo."),
            Q("spot", "Which sentence uses personification?", "The old house groaned in the storm.",
              ["The old house was very big.", "The old house was as dark as night."], "Groaning is a human action."),
            Q("spot", "What picture does this create? **The lake was a sheet of glass.**", "The water was smooth and still",
              ["The water was dirty and muddy", "The water was rough and wild"], "Glass is smooth and flat."),
            Q("spot", "Which is a simile?", "She ran like the wind.",
              ["She ran very quickly.", "She was the wind."], "It uses like to compare."),
            Q("use", "Finish the simile to create a vivid picture: The fog was as thick as ___.", "pea soup",
              ["Tuesday", "a whisper"], "Pea soup is very thick."),
            Q("use", "Which sentence uses personification to describe the wind?", "The wind snatched the hat from his head.",
              ["The wind was strong.", "The wind blew at forty miles per hour."], "Snatched is something a person does."),
            Q("use", "Which best explains how this figurative language works? **The moon was a silver coin in the sky.**", "It compares the moon to a coin, so we picture something round and shiny",
              ["It says the moon is made of metal", "It tells us the time at night"], "A metaphor helps the reader picture the moon."),
        ],
    },
    {
        "id": "uv_topic_words",
        "emoji": "🧪",
        "title": "Specialist topic vocabulary",
        "blurb": "Use subject words accurately.",
        "codes": ["6Wv.01"],
        "intro": "Each subject has its own technical words. Using them accurately shows that you understand the topic.",
        "rules": [
            R("Science", "Words about how things work.", ["evaporate", "condense", "dissolve", "habitat", "organism"]),
            R("Geography", "Words about places and the Earth.", ["erosion", "tributary", "climate", "settlement", "continent"]),
            R("Maths", "Words about number and shape.", ["perimeter", "symmetry", "numerator", "angle", "product"]),
            R("English", "Words about stories and poems.", ["narrator", "stanza", "chapter"]),
        ],
        "tip": "Match the word to the topic, then check you are using it in the right way.",
        "questions": [
            Q("use", "Choose the correct word: When water turns into a gas, it ___.", "evaporates",
              ["condenses", "dissolves"], "Evaporating means turning from liquid into gas."),
            Q("use", "Choose the correct word: A ___ is a small river that flows into a larger one.", "tributary",
              ["continent", "settlement"], "A tributary joins a bigger river."),
            Q("use", "Choose the correct word: The ___ of a shape is the distance all the way around it.", "perimeter",
              ["symmetry", "angle"], "Perimeter is the length around the edge."),
            Q("use", "Choose the correct word: A poem is made up of verses called ___.", "stanzas",
              ["chapters", "paragraphs"], "A stanza is a group of lines in a poem."),
            Q("use", "Choose the correct word: When sugar mixes completely into water, it ___.", "dissolves",
              ["evaporates", "condenses"], "Dissolving means mixing in completely."),
            Q("spot", "Which word does NOT belong in a geography report about rivers? **meander, estuary, source, numerator**", "numerator",
              ["estuary", "source"], "Numerator is a maths word."),
            Q("use", "Choose the correct word: The person who tells a story is called the ___.", "narrator",
              ["tributary", "organism"], "The narrator tells the story."),
        ],
    },
    {
        "id": "uv_shades",
        "emoji": "🌡️",
        "title": "Shades of meaning",
        "blurb": "Choose the word with the right strength and tone.",
        "codes": ["6Wv.02"],
        "intro": "Words that mean almost the same can have different strengths and different feelings. Choose the one that fits the situation.",
        "rules": [
            R("Strength", "Some words are stronger than others.", ["warm → hot → boiling → scorching", "tired → weary → exhausted", "unhappy → miserable → heartbroken"]),
            R("Formal and informal", "Choose formal words for letters and reports.", ["buy / purchase", "help / assist", "tell / inform"]),
            R("Positive and negative", "Some words carry a judgement.", ["thrifty (positive) / stingy (negative)", "slim (positive) / skinny (negative)"]),
        ],
        "tip": "Ask who is reading and how strongly you want them to feel.",
        "questions": [
            Q("use", "Which word is the strongest?", "scorching",
              ["warm", "hot"], "Scorching is stronger than hot or warm."),
            Q("use", "Which list goes from weakest to strongest?", "pleased, happy, delighted, ecstatic",
              ["ecstatic, delighted, happy, pleased", "happy, pleased, ecstatic, delighted"], "It starts mild and gets stronger."),
            Q("use", "Choose the best word for a formal letter: Please ___ me of the date.", "inform",
              ["tip off", "spill"], "Inform is the formal choice."),
            Q("use", "Which word has a positive meaning? He was very ___ with his money, careful not to waste it.", "thrifty",
              ["stingy", "mean"], "Thrifty is positive. Stingy and mean are negative."),
            Q("use", "Choose the best word: After the marathon, the runners were ___ and collapsed on the grass.", "exhausted",
              ["sleepy", "bored"], "Exhausted is the strongest and fits the situation."),
            Q("spot", "Which word means **a little bit angry**?", "irritated",
              ["furious", "enraged"], "Irritated is mild. Furious and enraged are strong."),
            Q("use", "Choose the word with the strongest feeling: The news made her ___.", "devastated",
              ["disappointed", "unhappy"], "Devastated is much stronger than unhappy."),
        ],
    },
    {
        "id": "uv_affixes",
        "emoji": "🧩",
        "title": "Prefixes and suffixes",
        "blurb": "Change a word’s meaning by adding to it.",
        "codes": ["6Wv.03"],
        "intro": "Adding a prefix to the front or a suffix to the end of a word changes its meaning or its word class.",
        "rules": [
            R("Prefixes", "Added to the start of a word.",
              ["un-, dis-, mis-: unhappy, disagree, misspell", "re- (again): rebuild", "pre- (before): preview", "in-, im-, il-, ir- (not): impossible, illegal, irregular", "sub- (under): submarine", "inter- (between): international"]),
            R("Suffixes", "Added to the end of a word.",
              ["-ful (full of): joyful", "-less (without): hopeless", "-ness (makes a noun): kindness", "-ment: enjoyment", "-ous: dangerous", "-ly: slowly"]),
            R("Spelling changes", "Sometimes the spelling changes when you add a suffix.", ["happy → happiness (y becomes i)"]),
        ],
        "tip": "Break a long word into prefix, root and suffix to work out what it means.",
        "questions": [
            Q("spot", "What does the prefix **re-** mean in **rebuild**?", "again",
              ["not", "under"], "Re- means again."),
            Q("spot", "What does the suffix **-less** mean in **fearless**?", "without",
              ["full of", "again"], "Fearless means without fear."),
            Q("use", "Add a prefix to make the opposite of **possible**.", "impossible",
              ["unpossible", "dispossible"], "Words beginning with p usually take im-."),
            Q("use", "Choose the word that means **not legal**.", "illegal",
              ["unlegal", "inlegal"], "Words beginning with l usually take il-."),
            Q("use", "Which suffix turns the verb **enjoy** into a noun?", "-ment (enjoyment)",
              ["-less (enjoyless)", "-ly (enjoyly)"], "Enjoyment is a noun."),
            Q("use", "Which word means **to spell wrongly**?", "misspell",
              ["respell", "unspell"], "Mis- means wrongly. Respell means spell again."),
            Q("use", "Add a suffix to make **care** mean ‘without care’.", "careless",
              ["careful", "caring"], "-less means without. Careful means full of care."),
        ],
    },
    {
        "id": "uv_detail",
        "emoji": "🎨",
        "title": "Vocabulary for imaginative detail",
        "blurb": "Precise words and the senses.",
        "codes": ["6Wv.04"],
        "intro": "Choose precise nouns, verbs and adjectives to paint a picture, and use the senses to bring a scene to life.",
        "rules": [
            R("Precise nouns and verbs", "Be specific.", ["dog → terrier", "walked → trudged", "tree → ancient oak"]),
            R("Use the senses", "Sight, sound, smell, touch and taste.", ["the tang of salt", "the crunch of frost underfoot"]),
            R("Show, do not tell", "Instead of saying how someone feels, show it.", ["Her knees trembled and her breath came in short gasps."]),
        ],
        "tip": "Close your eyes and picture the scene. What can you see, hear, smell and feel?",
        "questions": [
            Q("spot", "Which sentence uses a precise verb?", "The fox prowled along the fence.",
              ["The fox went along the fence.", "The fox was along the fence."], "Prowled is more precise than went."),
            Q("spot", "Which sentence shows the feeling instead of telling it?", "Her hands trembled and her breath came in short gasps.",
              ["She was scared.", "She felt very scared indeed."], "It shows fear through what she does."),
            Q("spot", "Which detail appeals to the sense of smell?", "the sweet, smoky scent of burning toffee",
              ["the bright, yellow sun", "the loud, clanging bell"], "Scent is about smell."),
            Q("use", "Choose the most precise noun: A ___ circled above the field.", "hawk",
              ["bird", "creature"], "Hawk is more precise than bird."),
            Q("use", "Choose the best verb: The old man ___ up the steep hill, leaning on his stick.", "trudged",
              ["went", "moved"], "Trudged shows slow, tired walking."),
            Q("use", "Which phrase adds the most imaginative detail?", "a ramshackle shed with a sagging, moss-covered roof",
              ["a small shed", "a shed that was old"], "It paints a detailed picture."),
            Q("use", "Which sentence uses sound to bring the scene to life?", "Floorboards creaked and the wind moaned in the chimney.",
              ["The house stood on the hill.", "It was a stormy night."], "Creaked and moaned are sound words."),
        ],
    },
]


# =====================================================================
# LESSONS ADDED TO COVER THE WHOLE FRAMEWORK (Stages 1 to 5)
# =====================================================================
_NEW = [
    {
        "id": "k1_picture_clues",
        "emoji": "🖼️",
        "title": "Pictures and clues for new words",
        "blurb": "Use pictures and the words around a word to understand it.",
        "codes": ["1Rv.01", "1Rv.02", "2Rv.01"],
        "intro": "When you meet a word you do not know, a picture or the words next to it can help you.",
        "rules": [
            R("Look at the picture", "A picture often shows what a tricky word means.", ["A picture of a boy with an umbrella in the rain helps with the word downpour."]),
            R("Read the whole sentence", "The other words in the sentence give clues.", ["The kitten was tiny. It could fit in my hand. (tiny = very small)"]),
            R("Try it out", "Put your guess in the sentence. Does it make sense?", []),
        ],
        "tip": "Look, read, guess, check.",
        "questions": [
            Q("spot", "A picture shows a boy holding an umbrella in heavy rain. The caption says: **Sam shelters from the downpour.** What does downpour mean?", "heavy rain",
              ["bright sun", "a strong wind"], "The picture shows heavy rain."),
            Q("spot", "What does **tiny** mean? **The kitten was tiny. It could fit in my hand.**", "very small",
              ["very loud", "very fast"], "Fitting in a hand is a clue that it is very small."),
            Q("spot", "How did Dad feel? **Dad was delighted. He smiled and clapped his hands.**", "very happy",
              ["very sleepy", "cross"], "Smiling and clapping are clues that he was very happy."),
            Q("spot", "What does **lapped** mean? **The pup was thirsty, so it lapped up the water.**", "drank with its tongue",
              ["threw", "splashed"], "A thirsty pup is drinking."),
            Q("use", "Choose the word that fits: The soup was so hot that I had to ___ it before I ate it.", "cool",
              ["paint", "skip"], "The clue is that the soup was too hot."),
            Q("use", "A picture shows a girl high on a swing, laughing. Which word could the caption use?", "joyful",
              ["gloomy", "sleepy"], "Laughing is a clue that she is joyful."),
            Q("spot", "What is a good first step when you meet a word you do not know?", "Look at the picture and the words around it",
              ["Skip the whole page", "Guess any word"], "Pictures and nearby words are clues."),
        ],
    },
    {
        "id": "k1_rhyme",
        "emoji": "🎶",
        "title": "Rhyme, rhythm and repeating sounds",
        "blurb": "Spot words that rhyme and lines that have a beat.",
        "codes": ["1Rv.05", "2Rv.04"],
        "intro": "Poems and songs play with sounds. Rhyming words end with the same sound, and rhythm is the beat of the words.",
        "rules": [
            R("Rhyme", "Rhyming words end with the same sound. They may be spelt differently.", ["cat, hat, mat", "snail, whale, tale"]),
            R("Rhythm", "Clap the beats in a word or line. Every beat is a syllable.", ["ba-na-na has 3 claps"]),
            R("Repetition", "Repeating a word or line makes a pattern you can join in with.", ["Splash, splash, splash went the rain."]),
        ],
        "tip": "Say the words out loud and listen to the ends.",
        "questions": [
            Q("spot", "Which word rhymes with **cat**?", "hat", ["dog", "cut"], "Cat and hat end with the same sound."),
            Q("spot", "Which pair rhymes?", "snail and whale", ["snail and snake", "whale and wheel"], "Snail and whale both end with the sound ale."),
            Q("spot", "Which word rhymes with **light**?", "kite", ["lit", "lick"], "Light and kite end with the same sound."),
            Q("spot", "How many claps (syllables) are in **banana**?", "3", ["2", "4"], "Ba-na-na has three parts."),
            Q("use", "Choose the word that rhymes: The cat sat on the ___.", "mat", ["dog", "bed"], "Cat and mat rhyme."),
            Q("use", "Which line uses repetition?", "Splash, splash, splash went the rain.",
              ["The rain fell on the roof.", "It was a rainy day."], "The word splash is repeated."),
            Q("use", "Finish the rhyme: I see a bee up in the ___.", "tree", ["sky", "cloud"], "Bee and tree rhyme."),
        ],
    },
    {
        "id": "k1_alphabet",
        "emoji": "🔤",
        "title": "Alphabet order",
        "blurb": "Put words in order by their first letter.",
        "codes": ["1Rv.04", "2Rv.03"],
        "intro": "The alphabet has 26 letters in a fixed order. Dictionaries put words in alphabetical order, so you can find any word fast.",
        "rules": [
            R("Say the alphabet", "a b c d e f g h i j k l m n o p q r s t u v w x y z", []),
            R("Use the first letter", "To put words in order, look at the first letter of each word.", ["ant, bat, cat"]),
            R("Dictionaries", "A dictionary lists words in alphabetical order and tells you what they mean.", []),
        ],
        "tip": "Sing the alphabet song in your head if you get stuck.",
        "questions": [
            Q("spot", "Which word comes first in alphabetical order?", "ant", ["bat", "cat"], "A comes before b and c."),
            Q("spot", "Which letter comes after **m**?", "n", ["l", "o"], "The alphabet goes l, m, n."),
            Q("spot", "Which list is in alphabetical order?", "bee, dog, fox, hen", ["dog, bee, fox, hen", "bee, dog, hen, fox"], "b, d, f, h is the right order."),
            Q("spot", "Which word would you find last in a dictionary?", "zebra", ["lion", "tiger"], "Z is the last letter."),
            Q("use", "Put these in order: **pig, cow, hen**", "cow, hen, pig", ["pig, hen, cow", "hen, cow, pig"], "c, h, p is the right order."),
            Q("use", "Which letter is missing? a b c d ___ f g", "e", ["g", "h"], "E comes after d."),
            Q("use", "Which word would be on a dictionary page between **cat** and **egg**?", "dog", ["ant", "fox"], "D comes after c and before e."),
        ],
    },
    {
        "id": "k1_story_words",
        "emoji": "🏰",
        "title": "Story words and describing words",
        "blurb": "Story starters, endings and adjectives for characters and places.",
        "codes": ["1Wv.01", "1Wv.02", "2Wv.02", "2Wv.04"],
        "intro": "Stories have special words. Some start and end a tale, and describing words help us picture characters and places.",
        "rules": [
            R("Story starters and enders", "Many tales start and end with set phrases.", ["Once upon a time,", "One day,", "Long ago,", "And they all lived happily ever after."]),
            R("Describing the setting", "Adjectives tell us what a place is like.", ["a dark, spooky forest", "a damp cave"]),
            R("Describing characters", "Adjectives tell us what a character is like.", ["a kind princess", "a grumpy troll"]),
            R("Interesting words", "Swap plain words such as nice for words that say more.", ["nice → delightful"]),
        ],
        "tip": "Ask: what is it like? Then pick the best describing word.",
        "questions": [
            Q("spot", "Which is a way to start a fairy tale?", "Once upon a time,", ["The end.", "In conclusion,"], "Once upon a time is a classic story starter."),
            Q("spot", "Which word describes the forest? **The dark, spooky forest was silent.**", "spooky", ["the", "was"], "Spooky tells us what the forest is like."),
            Q("use", "Choose the best describing word: The ___ giant stomped through the village.", "enormous", ["quietly", "happily"], "Enormous is an adjective that describes the giant."),
            Q("use", "Which word is more interesting than **nice**?", "delightful", ["okay", "fine"], "Delightful says more than nice."),
            Q("use", "Choose the best ending for a story:", "And they all lived happily ever after.",
              ["First, mix the flour.", "Dear Sir or Madam,"], "It is a classic way to end a tale."),
            Q("use", "Choose a describing word for a character: The ___ princess helped everyone.", "kind", ["quickly", "under"], "Kind describes the princess."),
            Q("spot", "Which sentence describes a setting?", "The cave was damp and dark.", ["Tom ran away.", "She said hello."], "It tells us what the cave is like."),
        ],
    },
    {
        "id": "k1_time_openers",
        "emoji": "⏰",
        "title": "Starting sentences with time words",
        "blurb": "Begin sentences in different ways, like One day and Later.",
        "codes": ["2Rv.05", "2Wv.03"],
        "intro": "Writers do not start every sentence the same way. Time words are an easy way to vary how a sentence begins.",
        "rules": [
            R("Time openers", "These tell us when something happens.", ["One morning,", "Later,", "Suddenly,", "That night,", "After lunch,"]),
            R("A comma", "Put a comma after the opener.", ["One day, a frog hopped by."]),
        ],
        "tip": "Look at your last three sentences. Do they all start the same way?",
        "questions": [
            Q("spot", "Which word is a time opener? **Suddenly, the door opened.**", "Suddenly", ["door", "opened"], "Suddenly tells us when."),
            Q("spot", "Which sentence starts with a time opener?", "That morning, we went to the zoo.",
              ["We went to the zoo.", "The zoo was big."], "That morning tells us when."),
            Q("use", "Choose a time opener: ___, the sun came out.", "Later that day", ["Under the bed", "Very quietly"], "Later that day tells us when."),
            Q("use", "Which sentence is punctuated correctly?", "One day, a frog hopped by.",
              ["One day a frog, hopped by.", "One, day a frog hopped by."], "The comma goes after the opener."),
            Q("use", "Choose the best opener: We ate lunch. ___ we played football.", "After that,", ["We", "And"],
              "After that is a time opener, so the sentence starts differently."),
            Q("spot", "Why do writers change how sentences start?", "To keep the reader interested",
              ["To make the writing longer", "Because the rules say so"], "Variety keeps writing interesting."),
        ],
    },
    {
        "id": "k2_overused",
        "emoji": "♻️",
        "title": "Synonyms in context and overused words",
        "blurb": "Find stronger words for nice, good, said, went and very.",
        "codes": ["4Rv.01", "4Wv.02"],
        "intro": "Use the clues around an unfamiliar word to suggest a synonym. Then swap tired, overused words for stronger ones in your own writing.",
        "rules": [
            R("Use context for a synonym", "Read around the word and think of a word that means the same.", ["The weary traveller sat down to rest. (weary = tired)"]),
            R("Overused words", "Words like nice, good, big, said, went and got turn up too often.", ["nice → wonderful", "big → enormous", "went → hurried"]),
            R("Check the fit", "Make sure the new word suits the sentence.", []),
        ],
        "tip": "If you have used the same word three times, find a better one.",
        "questions": [
            Q("spot", "Which word could replace **gleeful**? **The gleeful children ran onto the playground.**", "joyful", ["tired", "angry"], "Running onto a playground is a clue that they were joyful."),
            Q("spot", "Which synonym fits **weary**? **The weary traveller sat down to rest.**", "exhausted", ["curious", "cheerful"], "Sitting down to rest is a clue that he was tired."),
            Q("use", "Replace the overused word: **We had a nice day at the beach.**", "We had a wonderful day at the beach.",
              ["We had a nice nice day at the beach.", "We had a very nice day at the beach."], "Wonderful is a stronger choice than nice."),
            Q("use", "Choose a stronger word: She ___ the first prize at the fair.", "won", ["got", "had"], "Won is more precise than got."),
            Q("use", "Which replaces **very big**?", "enormous", ["quite large", "a bit big"], "Enormous means very big in one strong word."),
            Q("use", "Which replaces **said** in: **“Go away!” she said angrily.**", "snapped", ["spoke", "told"], "Snapped shows the anger."),
            Q("spot", "Why is **said** not always the best word?", "A stronger verb can show how someone feels",
              ["It is spelt wrongly", "It is too long"], "Precise verbs give extra information."),
        ],
    },
    {
        "id": "k2_word_roots",
        "emoji": "🌳",
        "title": "Word families and common roots",
        "blurb": "Words that share a root share part of their meaning.",
        "codes": ["4Rv.02", "4Ww.04"],
        "intro": "Words in a family share a root. If you know one word in the family, you can work out the others.",
        "rules": [
            R("Roots", "A root is the main part of a word.", ["medical, medicine", "sign, signal, signature", "act, action, actor, active"]),
            R("Compare meanings", "Look at what the words have in common.", ["port means carry: transport, export"]),
            R("Different endings", "Prefixes and suffixes build more words on the same root.", ["help, helpful, helper, helpless"]),
        ],
        "tip": "Look for the part of the word you already know.",
        "questions": [
            Q("spot", "Which word belongs to the same family as **medical**?", "medicine", ["media", "metal"], "Medical and medicine share the root medic."),
            Q("spot", "Which word shares a root with **sign**?", "signature", ["singer", "silent"], "Signature is built on sign."),
            Q("spot", "The root **port** means carry. Which word shows this?", "transport", ["pottery", "poster"], "Transport means to carry across."),
            Q("use", "Complete the family: act, action, actor, ___", "active", ["acorn", "apple"], "Active shares the root act."),
            Q("use", "Which word is in the family of **music**?", "musician", ["muscle", "mustard"], "Musician is built on music."),
            Q("use", "Which word does NOT belong to the family of **help**?", "hello", ["helpless", "helper"], "Hello has nothing to do with help."),
            Q("spot", "Why are word families useful?", "If you know one word you can work out the meaning of others",
              ["They make words shorter", "They tell you how to spell every word"], "The shared root gives a clue to the meaning."),
        ],
    },
    {
        "id": "k2_strong_verbs",
        "emoji": "💨",
        "title": "Verbs with impact",
        "blurb": "Choose verbs like rushed or crept instead of went.",
        "codes": ["4Rv.05", "4Wv.04"],
        "intro": "A strong verb tells the reader exactly how something happens. It can replace a plain verb and an adverb together.",
        "rules": [
            R("Plain to precise", "Swap a plain verb for one that paints a picture.", ["went → rushed", "walked → crept", "looked → glanced", "ate → gobbled"]),
            R("Comment on the effect", "Say what the verb shows about the character or the mood.", ["Crept shows the thief is quiet and secretive."]),
        ],
        "tip": "Ask: how did they do it? Then find one verb that says it.",
        "questions": [
            Q("spot", "Which verb tells you more than **went**?", "rushed", ["was", "did"], "Rushed shows how someone went."),
            Q("spot", "Why is **crept** better than **walked**? **The thief crept along the wall.**", "It shows he moved quietly and secretly",
              ["It is shorter", "It shows he was running"], "Crept shows quiet, careful movement."),
            Q("use", "Choose the strongest verb: The dog ___ across the garden after the ball.", "bolted", ["went", "moved"], "Bolted shows great speed."),
            Q("use", "Choose the best verb: The tired runner ___ up the hill.", "trudged", ["leapt", "skipped"], "Trudged shows slow, heavy steps."),
            Q("use", "Which verb means to look quickly?", "glanced", ["stared", "gazed"], "A glance is a quick look."),
            Q("use", "Choose the best verb: The hungry boy ___ his dinner.", "gobbled", ["nibbled", "tasted"], "Gobbled shows eating very quickly."),
            Q("spot", "Which verb best shows a very fast movement? **She ___ down the stairs.**", "raced", ["strolled", "drifted"], "Raced shows speed."),
        ],
    },
    {
        "id": "k2_shades_adj",
        "emoji": "🌡️",
        "title": "Shades of meaning in adjectives and adverbs",
        "blurb": "Tell the difference between tepid, warm, hot and boiling.",
        "codes": ["4Rv.06", "4Wv.03"],
        "intro": "Adjectives and adverbs that mean almost the same can still have different strengths. Choose the shade that fits.",
        "rules": [
            R("Strength", "Words can be mild or strong.", ["tepid → warm → hot → boiling", "cool → chilly → freezing", "pleased → happy → ecstatic"]),
            R("Adverbs too", "Adverbs also have shades.", ["softly, quietly, faintly", "rarely, sometimes, frequently, always"]),
        ],
        "tip": "Line the words up from weakest to strongest, then choose.",
        "questions": [
            Q("spot", "Which list goes from coolest to hottest?", "tepid, warm, hot, boiling", ["boiling, hot, warm, tepid", "hot, tepid, boiling, warm"], "It starts mild and gets stronger."),
            Q("spot", "Which word is the strongest?", "ecstatic", ["happy", "pleased"], "Ecstatic means extremely happy."),
            Q("use", "Which adverb shows the softest voice? She spoke ___.", "softly", ["loudly", "boldly"], "Softly means in a gentle, quiet way."),
            Q("use", "Choose the best word: After the long hike, we were ___.", "exhausted", ["sleepy", "bored"], "Exhausted means extremely tired."),
            Q("spot", "Which word is gentler than **furious**?", "annoyed", ["enraged", "livid"], "Annoyed is mild."),
            Q("use", "Cool, chilly, freezing. Which is in the middle in strength?", "chilly", ["cool", "freezing"], "Chilly is stronger than cool but weaker than freezing."),
            Q("use", "Choose the adverb that says something happens a lot: He ___ forgets his keys.", "frequently", ["rarely", "never"], "Frequently means often."),
        ],
    },
    {
        "id": "k2_alliteration_similes",
        "emoji": "🐝",
        "title": "Alliteration and similes",
        "blurb": "Repeated sounds and comparisons with as or like.",
        "codes": ["4Rv.07", "4Rv.08", "4Wv.05"],
        "intro": "Alliteration repeats a sound at the start of words. A simile compares one thing with another using as or like.",
        "rules": [
            R("Alliteration", "Words that start with the same sound.", ["Peter picked purple peppers."]),
            R("Simile", "A comparison using like or as ... as ...", ["as quiet as a mouse", "ran like the wind"]),
            R("Effect", "Say what picture or feeling it creates.", ["As bright as the sun makes us picture something very bright."]),
        ],
        "tip": "A simile always has as or like in it.",
        "questions": [
            Q("spot", "Which phrase uses alliteration?", "Peter picked purple peppers", ["The old cat sat down", "A green frog jumped"], "The p sound is repeated."),
            Q("spot", "Which is a simile?", "as quiet as a mouse", ["the quiet mouse", "a mouse in the house"], "It compares using as ... as ..."),
            Q("use", "Finish the simile: as busy as a ___", "bee", ["rock", "cloud"], "Bees are always busy."),
            Q("spot", "What effect does the simile **as bright as the sun** have?", "It helps us picture something very bright",
              ["It tells us the time", "It makes the sentence a question"], "The comparison creates a clear picture."),
            Q("use", "Complete with alliteration: The bold brown bear ___ by the bridge.", "bounced", ["jumped", "walked"], "Bounced starts with b like bold, brown, bear and bridge."),
            Q("use", "Which simile is written correctly?", "as strong as an ox", ["as strong like an ox", "strong as ox"], "A simile uses as ... as ... or like, not both."),
            Q("spot", "Why might a writer use alliteration in a title?", "The repeated sound is catchy and easy to remember",
              ["It makes the words shorter", "It shows a question"], "Repeated sounds are memorable."),
        ],
    },
    {
        "id": "k2_mood",
        "emoji": "🎭",
        "title": "Words that create feeling and mood",
        "blurb": "Choose words that make the reader feel something.",
        "codes": ["5Rv.05", "5Wv.03"],
        "intro": "Writers choose words on purpose to create a mood. The same scene can feel cheerful, gloomy or tense depending on the words.",
        "rules": [
            R("Cheerful", "sparkling, radiant, bright, skipped", []),
            R("Gloomy", "grey, empty, dreary, murky, weary", []),
            R("Tense or scary", "howling, shadows, shivering, unbearable, shrieked", []),
            R("Match the mood", "Pick words that all push the reader the same way.", ["Grey clouds pressed down on the empty street."]),
        ],
        "tip": "First decide the mood you want. Then choose every word to fit it.",
        "questions": [
            Q("spot", "Which sentence creates a gloomy mood?", "Grey clouds pressed down on the empty street.",
              ["Sunshine splashed across the busy street.", "The street had shops on it."], "Grey, pressed down and empty are gloomy words."),
            Q("spot", "Which word creates a cheerful mood?", "sparkling", ["murky", "dreary"], "Sparkling is bright and happy."),
            Q("use", "Choose the word to build tension: The silence was ___ as the door slowly opened.", "unbearable", ["pleasant", "amusing"], "Unbearable makes the reader tense."),
            Q("use", "Which word shows joy? She skipped home with a ___ smile.", "radiant", ["grim", "weary"], "Radiant means glowing with happiness."),
            Q("spot", "How does the word **shrieked** make the reader feel?", "Alarmed or frightened", ["Calm", "Sleepy"], "A shriek is a sharp, scary sound."),
            Q("use", "Choose the word to show excitement: The crowd ___ as the team ran out.", "roared", ["sighed", "mumbled"], "Roared is loud and excited."),
            Q("spot", "What mood do the words **howling, shadows** and **shivering** create?", "Fear", ["Joy", "Boredom"], "They are all spooky words."),
        ],
    },
]

# Extra framework codes for older lessons, so every stage the lesson helps with shows on its card.
EXTRA_CODES = {
    "uv_idioms": ["5Rv.02"],
    "uv_imagery": ["5Rv.06", "5Rv.07"],
    "uv_affixes": ["5Rv.01"],
    "uv_writer_choice": ["5Rv.05"],
    "uv_shades": ["5Wv.02"],
    "uv_topic_words": ["5Wv.01"],
}

_LESSONS = {l["id"]: l for l in (LOWER_LESSONS + UPPER_LESSONS + _NEW)}
for _id, _codes in EXTRA_CODES.items():
    _LESSONS[_id]["codes"] = list(_LESSONS[_id]["codes"]) + [c for c in _codes if c not in _LESSONS[_id]["codes"]]


def stage_span(lesson):
    """(first stage, last stage) read from the framework codes, e.g. ["1Rv.04", "2Rv.03"] -> (1, 2)."""
    nums = [int(str(c)[0]) for c in lesson.get("codes", []) if str(c)[:1].isdigit()]
    return (min(nums), max(nums)) if nums else (1, 6)


def S(sid, title, blurb, lessons):
    return {"id": sid, "title": title, "blurb": blurb, "lessons": lessons}


# =====================================================================
# TOPICS: Topic -> subtopics -> lessons. Based on the vocabulary and language strands
# (Rv and Wv) of the Cambridge Primary English 0058 framework, Stages 1 to 6.
# Every lesson must appear exactly once. check_lessons() tells you if one is missing.
# =====================================================================
TOPICS = [
    {"id": "understanding", "emoji": "🔎", "title": "Understanding words",
     "blurb": "Work out what words mean, find them in dictionaries and see how they are built.",
     "subtopics": [
         S("meaning", "Working out meanings", "Use pictures, context and clues, including old-fashioned phrases.",
           ["k1_picture_clues", "lv_context", "uv_context"]),
         S("alphabet", "Alphabet and dictionaries", "Alphabet order, guide words, dictionaries and thesauruses.",
           ["k1_alphabet", "lv_dictionary"]),
         S("families", "Word families and origins", "Roots, prefixes, suffixes and words from other languages.",
           ["k2_word_roots", "uv_affixes", "uv_origins"]),
     ]},
    {"id": "choosing", "emoji": "🎯", "title": "Choosing the best words",
     "blurb": "Collect powerful words and pick the one that fits.",
     "subtopics": [
         S("synonyms", "Synonyms and overused words", "Swap plain words for better ones and build a word bank.",
           ["lv_synonyms", "k2_overused", "uv_word_bank"]),
         S("verbs", "Powerful verbs", "Verbs that show exactly how something happens.",
           ["k2_strong_verbs"]),
         S("describing", "Describing words", "Adjectives, noun phrases and shades of meaning.",
           ["k1_story_words", "lv_impact", "k2_shades_adj", "uv_shades"]),
         S("topic", "Topic vocabulary", "The special words for each subject.",
           ["lv_topic_words", "uv_topic_words"]),
     ]},
    {"id": "figurative", "emoji": "🎶", "title": "Sound and figurative language",
     "blurb": "Rhyme, sound words, similes, metaphors, idioms and imagery.",
     "subtopics": [
         S("sound", "Rhyme and sound words", "Rhyme, rhythm and onomatopoeia.",
           ["k1_rhyme", "lv_sound"]),
         S("similes", "Similes and alliteration", "Comparisons with as or like, and repeated sounds.",
           ["k2_alliteration_similes"]),
         S("imagery", "Imagery and imagination", "Metaphor, personification and vivid detail.",
           ["uv_imagery", "uv_detail"]),
         S("idioms", "Idioms", "Sayings that do not mean what they say.",
           ["uv_idioms"]),
     ]},
    {"id": "choices", "emoji": "✍️", "title": "A writer's choices",
     "blurb": "How word choices, verbs and sentence openings change the way a text reads.",
     "subtopics": [
         S("mood", "Mood and feeling", "Words that make the reader feel something.",
           ["k2_mood", "uv_writer_choice"]),
         S("dialogue", "Verbs for dialogue", "Go beyond said.",
           ["lv_dialogue"]),
         S("openers", "Sentence openings", "Time, place and manner openers.",
           ["k1_time_openers", "lv_openers"]),
     ]},
]


def _build(topics):
    built = []
    for t in topics:
        subs = []
        for s in t["subtopics"]:
            lessons = sorted((_LESSONS[i] for i in s["lessons"]), key=stage_span)   # easiest stage first
            subs.append({**s, "lessons": lessons})
        built.append({**t, "subtopics": subs, "lessons": [l for s in subs for l in s["lessons"]]})
    return built


_TOPIC_LIST = _build(TOPICS)

# One level for everyone. The key "all" tells the screens there is no upper / lower split.
LEVELS = {
    "all": {
        "label": "Language Arts",
        "stages": "Stages 1 to 6",
        "framework": "Vocabulary and language, Stages 1 to 6 (1Rv to 6Rv, 1Wv to 6Wv)",
        "topics": _TOPIC_LIST,
        "lessons": [l for t in _TOPIC_LIST for l in t["lessons"]],
    },
}


def check_lessons():
    """Return a list of problems found in the lesson data (empty list = all good)."""
    problems, seen_ids = [], set()
    placed = [i for t in TOPICS for s in t["subtopics"] for i in s["lessons"]]
    for lesson_id in _LESSONS:
        if lesson_id not in placed:
            problems.append(f"{lesson_id}: not in any subtopic")
    for lesson_id in placed:
        if lesson_id not in _LESSONS:
            problems.append(f"{lesson_id}: listed in TOPICS but no such lesson")
        elif placed.count(lesson_id) > 1:
            problems.append(f"{lesson_id}: appears twice")
    for lesson in _LESSONS.values():
        lid = lesson["id"]
        if lid in seen_ids:
            problems.append(f"{lid}: duplicate id")
        seen_ids.add(lid)
        for key in ("id", "emoji", "title", "blurb", "codes", "intro", "rules", "tip", "questions"):
            if not lesson.get(key):
                problems.append(f"{lid}: missing {key}")
        for n, q in enumerate(lesson["questions"], 1):
            opts = q["options"]
            if q["kind"] not in ("spot", "use"):
                problems.append(f"{lid} q{n}: kind must be spot or use")
            if len(opts) < 2 or len(set(opts)) != len(opts):
                problems.append(f"{lid} q{n}: options must be 2 or more and all different")
            if not q["why"].strip():
                problems.append(f"{lid} q{n}: missing explanation")
    return problems
