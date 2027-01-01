"""Otis's built-in helper: handles the small, everyday jobs so the AI services are kept for the big ones.

What it does without any AI request
  feedback()     "Check this part" in the Writing Dojo: one strength, one fix, one wish, from the child's own words
  next_lessons() which lessons to suggest after marking
  idea()         a writing prompt when the child leaves the topic box empty
  guide()        "Extra Help" words and phrases for a part

  coach()        word upgrades (and links between steps in instructions) after marking, only as a backup when the AI can't answer

Every one of these returns None when the helper isn't sure, and app.py then asks the AI as before. Marking,
reading handwriting, a child's own topic and the AI quiz always go to the AI.

Child safety: app.py runs the safeguarding check before any of this. The AI also looks for worries that check misses, and
this helper can't, so feedback() passes on real-life writing and anything touching on a hard subject (see for_the_ai()).

It also keeps count of OpenRouter requests, so the last part of the day's allowance is saved for marking.

The trained part lives in otis_helper_model.json.gz (made by train_otis_helper.py from public books and this app's own
lessons, never from children's writing). If that file is missing everything simply goes to the AI.
"""
import gzip
import json
import math
import os
import re
import threading
import time
from datetime import datetime, timezone

MODEL_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "otis_helper_model.json.gz")

# How sure the helper must be before it tells a child something is wrong. Raise these to make it more careful.
MIX_SURE = 0.97
STOP_SURE = 0.90
MIX_DOUBT = 0.15           # below this, a word may be the wrong one, so the AI reads the part instead
STOP_DOUBT = 0.30
MAX_LOCAL_WORDS = 150      # longer parts deserve a proper read by the AI

MIXUPS = {
    "there": ("there", "their", "they're"), "to": ("to", "too", "two"), "your": ("your", "you're"),
    "its": ("its", "it's"), "where": ("where", "were", "we're"), "then": ("then", "than"), "of": ("of", "off"),
    "are": ("are", "our"), "know": ("know", "now", "no"), "hear": ("hear", "here"), "write": ("write", "right"),
    "threw": ("threw", "through"), "new": ("new", "knew"),
}
_MIX_OF = {w: k for k, ws in MIXUPS.items() for w in ws}
MIX_WHY = {
    "there": "'there' is for a place, and for 'there is' and 'there was'", "their": "'their' means belonging to them", "they're": "'they're' is short for 'they are'",
    "to": "'to' is for going somewhere or doing something", "too": "'too' means also, or more than enough", "two": "'two' is the number 2",
    "your": "'your' means belonging to you", "you're": "'you're' is short for 'you are'",
    "its": "'its' means belonging to it", "it's": "'it's' is short for 'it is'",
    "where": "'where' asks about a place", "were": "'were' is the past of 'are'", "we're": "'we're' is short for 'we are'",
    "then": "'then' means next", "than": "'than' compares two things", "of": "'of' goes with 'a cup of tea'", "off": "'off' is the opposite of 'on'",
    "are": "'are' is a verb, like 'we are'", "our": "'our' means belonging to us",
    "know": "'know' is when it's in your head", "now": "'now' means at this moment", "no": "'no' is the opposite of 'yes'",
    "hear": "you 'hear' with your ears", "here": "'here' means in this place", "write": "you 'write' with a pencil",
    "right": "'right' means correct, or not left", "threw": "'threw' is the past of 'throw'", "through": "'through' means in one side and out the other",
    "new": "'new' is the opposite of 'old'", "knew": "'knew' is the past of 'know'",
}

# Misspellings children often make that could be mistaken for a rare real word, or that need two words.
KNOWN_SLIPS = {
    "alot": "a lot", "becos": "because", "becuase": "because", "becus": "because", "becouse": "because", "becase": "because",
    "bcause": "because", "cos": "because", "wos": "was", "woz": "was", "wot": "what", "wen": "when", "wich": "which",
    "sed": "said", "sayed": "said", "thay": "they", "thier": "their", "ther": "there", "peple": "people", "pepole": "people",
    "peopel": "people", "frend": "friend", "freind": "friend", "frends": "friends", "freinds": "friends", "skool": "school",
    "scool": "school", "shcool": "school", "enuf": "enough", "enugh": "enough", "nite": "night", "luv": "love", "dont": "don't",
    "didnt": "didn't", "cant": "can't", "wasnt": "wasn't", "isnt": "isn't", "couldnt": "couldn't", "wouldnt": "wouldn't",
    "doesnt": "doesn't", "havent": "haven't", "im": "I'm", "ive": "I've", "gona": "going to", "gonna": "going to", "wanna": "want to",
    "runned": "ran", "goed": "went", "comed": "came", "eated": "ate", "buyed": "bought", "catched": "caught", "teached": "taught",
    "thinked": "thought", "swimmed": "swam", "finded": "found", "maked": "made", "writed": "wrote", "taked": "took",
    "beutiful": "beautiful", "beatiful": "beautiful", "beautifull": "beautiful", "definately": "definitely", "suprise": "surprise",
    "suprised": "surprised", "favorit": "favourite", "favourit": "favourite", "hav": "have", "litle": "little", "littel": "little",
    "verry": "very", "wanted to": "wanted to", "whent": "went", "cam": "came", "stoped": "stopped", "droped": "dropped",
    "hapy": "happy", "funy": "funny", "sumthing": "something", "somthing": "something", "sudenly": "suddenly", "suddenley": "suddenly",
    "untill": "until", "realy": "really", "intresting": "interesting", "diffrent": "different", "probaly": "probably",
}
NEVER_SUGGEST = {"hell", "damn", "damned", "ass", "bastard", "bitch", "whore", "rape", "raped", "sex", "sexual", "sexy", "naked",
                 "breast", "breasts", "kill", "killer", "murder", "suicide", "drunk", "negro", "negroes", "nigger", "slave", "slut",
                 "cock", "prick", "pussy", "dick", "piss", "tit", "tits", "devil", "gun", "guns", "whisky", "beer", "wine", "opium",
                 "corpse", "stab", "stabbed", "hang", "hanged", "virgin", "prostitute", "savage", "savages", "gay", "queer", "fag"}

_MODEL = None
_LOCK = threading.Lock()


def model():
    """The trained model, read once. An empty dictionary if the file is missing."""
    global _MODEL
    if _MODEL is None:
        with _LOCK:
            if _MODEL is None:
                try:
                    with gzip.open(MODEL_FILE, "rt", encoding="utf-8") as f:
                        m = json.load(f)
                    m["known"] = frozenset(m["known"].split())
                    _MODEL = m
                except Exception as exc:
                    print(f"[otis] helper model could not be loaded, using the AI instead: {exc}")
                    _MODEL = {}
    return _MODEL


# ------------------------------------------------------------------
# Reading the text
# ------------------------------------------------------------------
def plain(text):
    return (str(text or "").replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"'))


def tokenise(text):
    return re.findall(r"[A-Za-z]+(?:'[A-Za-z]+)?|[0-9]+|[.,!?;:\"]", plain(text))


def _is_word(tok):
    return tok[:1].isalpha()


def sentences(text):
    parts = re.split(r"(?<=[.!?])\s+|(?<=[.!?][\"'])\s+(?=[A-Z\"])|\n+", plain(text))
    return [" ".join(p.split()) for p in parts if p.strip()]


def mix_features(toks, i):
    """The words around position i. The word itself is never used, so the model can't just copy the child."""
    at = lambda j: toks[j].lower() if 0 <= j < len(toks) else "<>"
    l1, l2, r1, r2 = at(i - 1), at(i - 2), at(i + 1), at(i + 2)
    f = {f"l1={l1}": 1, f"l2={l2}": 1, f"r1={r1}": 1, f"r2={r2}": 1, f"l={l2} {l1}": 1, f"r={r1} {r2}": 1, f"m={l1} {r1}": 1}
    for name, w in (("ls", l1), ("rs", r1), ("r2s", r2)):
        if len(w) > 4:
            f[f"{name}={w[-2:]}"] = 1
    return f


def mix_probs(key, feats):
    parts = model()["mixups"][key]
    score = {w: p["b"] + sum(p["w"].get(f, 0.0) for f in feats) for w, p in parts.items()}
    top = max(score.values())
    exp = {w: math.exp(s - top) for w, s in score.items()}
    total = sum(exp.values())
    return {w: v / total for w, v in exp.items()}


def stop_features(toks, i, start):
    """Could a sentence end between word i-1 and word i?"""
    at = lambda j: toks[j] if 0 <= j < len(toks) else "<>"
    l1, l2, r1, r2 = at(i - 1), at(i - 2), at(i), at(i + 1)
    f = {f"l1={l1}": 1, f"r1={r1}": 1, f"r2={r2}": 1, f"m={l1} {r1}": 1, f"r={r1} {r2}": 1, f"l={l2} {l1}": 1, f"lr2={l1}_{r2}": 1,
         f"n={min(6, (i - start) // 2)}": 1, f"left={min(6, (len(toks) - i) // 2)}": 1}
    if len(l1) > 4:
        f[f"ls={l1[-2:]}"] = 1
    if len(r2) > 3:
        f[f"r2s={r2[-2:]}"] = 1
    return f


def stop_prob_from(feats):
    s = model()["stops"]
    z = s["b"] + sum(s["w"].get(f, 0.0) for f in feats)
    return 1 / (1 + math.exp(-max(-30, min(30, z))))


# ------------------------------------------------------------------
# Spelling
# ------------------------------------------------------------------
_LETTERS = "abcdefghijklmnopqrstuvwxyz"


def _sound(w):
    """A rough 'how it sounds' key, so 'nife' finds 'knife' and 'fone' finds 'phone'."""
    for a, b in (("ght", "t"), ("kn", "n"), ("wr", "r"), ("wh", "w"), ("ph", "f"), ("ck", "k"), ("tch", "ch"), ("ough", "u"),
                 ("qu", "kw"), ("ce", "se"), ("ci", "si"), ("cy", "sy"), ("c", "k"), ("x", "ks"), ("z", "s")):
        w = w.replace(a, b)
    w = re.sub(r"(.)\1+", r"\1", w)
    return w[:1] + re.sub(r"[aeiouy]", "", w[1:])


def _edits(w):
    splits = [(w[:i], w[i:]) for i in range(len(w) + 1)]
    out = set()
    for a, b in splits:
        if b:
            out.add(a + b[1:])
            out.update(a + c + b[1:] for c in _LETTERS)
        if len(b) > 1:
            out.add(a + b[1] + b[0] + b[2:])
        out.update(a + c + b for c in _LETTERS)
    out.discard(w)
    return out


def _edit_cost(wrong, right):
    """Cheaper when it is the sort of slip children make: a doubled letter, swapped letters or a vowel."""
    squash = lambda s: re.sub(r"(.)\1+", r"\1", s)
    if squash(wrong) == squash(right):
        return 0.6
    if sorted(wrong) == sorted(right):
        return 0.9
    if _sound(wrong) == _sound(right):
        return 1.2
    return 3.2


def fix_spelling(word):
    """The word the child most likely meant, or None if it is fine or the helper isn't sure."""
    m = model()
    w = word.lower()
    if w in KNOWN_SLIPS:
        return KNOWN_SLIPS[w]
    if len(w) < 4 or not w.isalpha() or w in m["known"] or re.search(r"(.)\1\1", w):
        return None
    common = m["common"]
    cands = {c for c in _edits(w) if c in common and len(c) > 2}
    if len(w) >= 5:
        key = _sound(w)
        cands |= {c for c in _sound_index().get(key, ()) if abs(len(c) - len(w)) <= 2}
    ranked = sorted(((math.log(common[c] + 1) - 2.2 * _edit_cost(w, c) - (0 if c[0] == w[0] else 2.5), c) for c in cands), reverse=True)
    if not ranked or ranked[0][0] < 0.3:
        return None
    if len(ranked) > 1 and ranked[0][0] - ranked[1][0] < 1.3:
        return None                         # two words fit nearly as well, so don't guess
    return ranked[0][1]


_SOUNDS = None


def _sound_index():
    global _SOUNDS
    if _SOUNDS is None:
        idx = {}
        for c in model()["common"]:
            idx.setdefault(_sound(c), []).append(c)
        _SOUNDS = idx
    return _SOUNDS


# ------------------------------------------------------------------
# Finding slips
# ------------------------------------------------------------------
def _like(original, new):
    return new[:1].upper() + new[1:] if original[:1].isupper() else new


def _around(toks, i, left=2, right=2):
    lo, hi = max(0, i - left), min(len(toks), i + right + 1)
    while lo < i and not _is_word(toks[lo]):
        lo += 1
    for j in range(i - 1, lo - 1, -1):
        if toks[j] in ".!?":
            lo = j + 1
            break
    for j in range(i + 1, hi):
        if not _is_word(toks[j]):
            hi = j
            break
    return toks[lo:hi], i - lo


def find_slips(text, whole_sentences=True):
    """Mistakes the helper is sure about: [{kind, wrote, better, why, word}]. whole_sentences=False for titles and lists."""
    if not model():
        return []
    text = plain(text)
    toks = tokenise(text)
    out, seen = [], set()
    capitals = {t.lower() for n, t in enumerate(toks) if t[:1].isupper() and n and toks[n - 1] not in '.!?"'}

    def add(kind, wrote, better, why, word=""):
        if (kind, wrote.lower()) not in seen:
            seen.add((kind, wrote.lower()))
            out.append({"kind": kind, "wrote": wrote, "better": better, "why": why, "word": word})

    def swap(i, new):
        bit, at = _around(toks, i)
        better = list(bit)
        better[at] = _like(bit[at], new) if bit[at].lower() != "i" else new
        return " ".join(bit), " ".join(better)

    for i, tok in enumerate(toks):
        low = tok.lower()
        nxt = toks[i + 1].lower() if i + 1 < len(toks) else ""
        if tok == "i":
            add("capital_i", *swap(i, "I"), "'I' is always a capital letter when it means you")
        elif low in _MIX_OF and _MIX_OF[low] in model()["mixups"]:
            p = mix_probs(_MIX_OF[low], mix_features(toks, i))
            best = max(p, key=p.get)
            if best != low and p[best] >= MIX_SURE:
                add("mixup", *swap(i, best), MIX_WHY[best], best)
        elif low in ("could", "should", "would", "must", "might") and nxt == "of":
            add("grammar", f"{tok} of", f"{tok} have", "it sounds like 'of', but the word is 'have'", "have")
        elif low in ("we", "they", "you") and nxt == "was" and (i == 0 or toks[i - 1].lower() not in ("of", "and", "with", "to", "for", "like")):
            add("agreement", f"{tok} was", f"{tok} were", f"we say '{low} were'", "were")
        elif low == "a" and re.match(r"(?!one|once|u[nst][iaeu]|eu|use|ufo|i\b)[aeiou]", nxt) and len(nxt) > 2:
            add("article", f"{tok} {nxt}", f"{_like(tok, 'an')} {nxt}", "use 'an' before a vowel sound", "an")
        elif _is_word(tok) and (tok == low or i == 0 or toks[i - 1] in ".!?") and low not in capitals:
            right = fix_spelling(tok)
            if right:
                add("spelling", tok, _like(tok, right), "check the spelling", right)

    if whole_sentences:
        sents = sentences(text)
        for s in sents:
            first = re.match(r"[\"']?([a-z][a-z']*)", s)
            if first and first.group(1) != "i" and not s[:1].isdigit():
                start = " ".join(s.split()[:4])
                add("capital", start, start.replace(first.group(1), first.group(1).capitalize(), 1), "every sentence starts with a capital letter")
            run = _run_on(s)
            if run:
                add("run_on", *run)
        if sents and len(text.split()) > 3 and sents[-1][-1:] not in ".!?\"')…":
            tail = " ".join(sents[-1].split()[-3:])
            add("end_mark", tail, tail.rstrip(",;:") + ".", "a sentence ends with . ! or ?")
    return out


_NOT_AN_END = {"and", "but", "so", "or", "because", "if", "when", "while", "although", "though", "until", "unless", "since", "that", "as",
               "after", "before", "then", "the", "a", "an", "my", "his", "her", "their", "our", "your", "to", "of", "with"}

_NOT_A_START = {"and", "but", "or", "so", "because", "to", "of", "that", "which", "who", "than", "until", "unless"}


def _likely_stop(toks):
    """(how sure, where) for the likeliest missing full stop in one sentence."""
    if sum(map(_is_word, toks)) < 9 or '"' in toks:
        return 0.0, 0
    low = [t if t == "I" or t.startswith("I'") else ("I" if t == "i" else t.lower()) for t in toks]
    best, at = 0.0, 0
    start = 0
    for i in range(1, len(low) - 1):
        if not _is_word(low[i]):
            start = i + 1
        elif low[i - 1] in _NOT_AN_END or low[i] in _NOT_A_START:
            continue
        elif _is_word(low[i - 1]) and i - start >= 3 and len(low) - i >= 3:
            p = stop_prob_from(stop_features(low, i, start))
            if p > best:
                best, at = p, i
    return best, at


def _run_on(sentence):
    toks = tokenise(sentence)
    best, at = _likely_stop(toks)
    if best < STOP_SURE:
        return None
    left, right = toks[max(0, at - 2):at], toks[at:at + 2]
    if not all(map(_is_word, left + right)):
        return None
    return (" ".join(left + right), " ".join(left) + ". " + " ".join([right[0][:1].upper() + right[0][1:]] + right[1:]),
            "this is two sentences, so it needs a full stop")


def doubtful(text):
    """True if something may be wrong that the helper can't put right itself, so the AI should read it.
    Without this the helper would praise the piece and say nothing about the mistake."""
    toks = tokenise(text)
    known = model()["known"]
    for i, tok in enumerate(toks):
        low = tok.lower()
        if tok.isalpha() and len(tok) > 1 and low not in known and tok == low:
            return True
        if low in _MIX_OF and _MIX_OF[low] in model()["mixups"] and mix_probs(_MIX_OF[low], mix_features(toks, i)).get(low, 1) < MIX_DOUBT:
            return True
    return any(_likely_stop(tokenise(s))[0] >= STOP_DOUBT for s in sentences(text))


# ------------------------------------------------------------------
# What the child did well, and what is still missing
# ------------------------------------------------------------------
FEELINGS = ("happy sad angry scared worried excited nervous proud lonely relieved frightened anxious embarrassed delighted furious "
            "terrified miserable jealous surprised shocked disappointed cheerful brave upset afraid joyful gloomy curious guilty "
            "overjoyed heartbroken trembling smiled cried sobbed grinned").split()
SOUNDS = ("bang crash boom whoosh creak splash thud pop buzz hiss crack rustle snap click clang thump sizzle roar squeak howl "
          "crunch rumble tick drip swish").split()
DESCRIBING = ("dark bright shiny tiny enormous huge gigantic ancient misty gloomy golden silver sparkling shimmering glittering "
              "freezing icy chilly scorching dusty muddy rusty creaky silent noisy quiet gentle fierce mysterious magical enchanted "
              "beautiful delicious smelly sticky soft rough smooth sharp twisted narrow towering crumbling deserted abandoned "
              "peaceful colourful stormy windy snowy sunny damp cosy crowded empty hidden secret delightful dreadful gleaming "
              "glistening jagged velvety hollow crimson emerald dazzling eerie").split()
VERBS = ("whispered shouted raced dashed crept leapt leaped stumbled tumbled scrambled trembled shivered gasped screamed sprinted "
         "galloped wandered glanced stared grabbed snatched exclaimed muttered hurried tiptoed zoomed charged peered wriggled "
         "soared plunged darted trudged strolled gazed shrieked yelled").split()
LINKS_EARLY = ("because", "but", "so", "when")
LINKS_MORE = ("because", "although", "while", "if", "unless", "until", "since", "however", "therefore", "whenever", "as soon as", "even though")
TIME = (r"(?:first|firstly|next|then|later|finally|suddenly|soon|after that|afterwards|one (?:day|morning|night|evening|afternoon)|"
        r"in the end|at last|eventually|before long|meanwhile|last (?:week|weekend|summer|year|night)|yesterday|this morning|on \w+day)\b")


def _any(words, t):
    return re.search(r"\b(" + "|".join(map(re.escape, words)) + r")\b", t, re.I)


def _has(name, text, level):
    """Where a feature shows up in the text (a regex match), or None."""
    if name == "speech":
        return re.search(r'"[^"]{2,}"', text)
    if name == "simile":
        return re.search(r"\b(?:as \w+ as (?:a|an|the) \w+|as \w+ as (?:snow|ice|thunder|lightning|gold|glass|stone|night|day)\b|(?:was|were|looked|sounded|felt|moved|ran|shone) like (?:a|an|the) \w+)", text, re.I)
    if name == "sound":
        return _any(SOUNDS, text)
    if name == "feeling":
        return _any(FEELINGS, text)
    if name == "describing":
        return _any(DESCRIBING, text)
    if name == "verb":
        return _any(VERBS, text)
    if name == "link":
        return _any(LINKS_EARLY if level == "lower" else LINKS_MORE, text)
    if name == "opener":
        return re.search(r"(?:^|[.!?]\s+|\n)" + TIME, text, re.I)
    if name == "number":
        return re.search(r"\b\d[\d,.%]*\b|\b(?:hundred|thousand|million|percent|half)\b", text, re.I)
    if name == "question":
        return re.search(r"[A-Za-z][^.!?\n]{3,}\?", text)
    return None


# name: (what the checklist calls it, praise for younger / older writers, wish for younger / older writers)
FEATURES = {
    "speech": (r"speech|dialogue|quot|someone said|talk", ("You made someone talk", "Your use of speech brings this to life"),
               ("Add something a person says, and put it in speech marks.", "Add one line of speech in speech marks, with a strong verb such as 'whispered' or 'exclaimed'.")),
    "simile": (r"simile|figurative|metaphor", ("You said what it is like", "Your comparison helps the reader picture it"),
               ("Say what something is like, such as 'as big as a bus'.", "Add a simile, such as 'as silent as snow', to help your reader picture it.")),
    "sound": (r"sound|hear\b|4s\b|sensory|senses", ("Your sound word is fun to read", "Your sound word pulls the reader in"),
              ("Add a sound word, like 'Crash!' or 'Creak!'", "Add something your reader can hear, such as a creak or a distant rumble.")),
    "feeling": (r"feel|felt|emotion|emotive|\bfat\b|reaction", ("You told us how someone feels", "You showed feelings clearly"),
                ("Say how someone feels. Are they happy, scared or proud?", "Show how someone feels through what they do, such as 'her hands trembled'.")),
    "describing": (r"describ|adjective|detail|sensory|atmosphere|picture|looks", ("You used a great describing word", "You chose a precise describing word"),
                   ("Add one describing word, like 'shiny' or 'muddy'.", "Add one precise detail your reader can see, hear, smell or touch.")),
    "verb": (r"verb|action|does\b|do\b", ("You used a strong doing word", "You picked a powerful verb"), None),
    "link": (r"because|connective|complex|conjunction|explain|why\b|reason|link", ("You joined your ideas", "You joined your ideas into a longer sentence"),
             ("Make one sentence longer with 'because'.", "Join two of your ideas with 'because', 'although' or 'while'.")),
    "opener": (r"order|first, next|time (?:word|connective|reference|phrase)|when\b|chronolog|day or night", ("You told us when it happened", "You used a time opener to guide your reader"),
               ("Start one sentence with 'First', 'Next' or 'Then'.", "Start one sentence with a time phrase, such as 'Before long,' or 'Later that day,'.")),
    "number": (r"\bfact|number|statistic|amount|measure|evidence|exact", ("You gave us a real number", "You backed it up with a number"),
               ("Add one more true fact about your topic.", "Add one exact fact or number you have checked, so your reader believes you.")),
    "question": (r"question|hook|direct address", ("You asked your reader a question", "Your question hooks the reader"),
                 ("Ask your reader a question.", "Ask your reader a question to hook them.")),
}
_FICTION_ONLY = {"sound", "simile"}
SKIP_PARTS = re.compile(r"title|headline|byline|slogan|date|salutation|header|sign-?off|what you need", re.I)
LIST_PARTS = re.compile(r"steps|what you need|tips", re.I)


def _snippet(text, match, bad):
    """Up to seven of the child's own words around what was found, trimmed so it never praises a mistake ('' if it can't)."""
    lo, hi = match.start(), match.end()
    while lo < hi and text[lo] in " .!?\n":
        lo += 1
    start = max(text.rfind(c, 0, lo) for c in ".!?\n") + 1
    ends = [e for e in (text.find(c, hi) for c in ".!?\n") if e != -1]
    first, last = start, min(ends) if ends else len(text)
    for b in bad:
        for m in re.finditer(r"(?<![A-Za-z])" + re.escape(b) + r"(?![A-Za-z])", text):
            if m.end() <= lo:
                start = max(start, m.end())
            elif m.start() >= hi:
                last = min(last, m.start())
            else:
                return ""
    full_end = min(ends) if ends else len(text)
    before, core, after = text[start:lo].split(), text[lo:hi].split(), text[hi:last].split()
    if len(core) > 9:
        return ""
    lead = before[-3:] if len(core) < 6 else []
    tail = after[:max(0, 7 - len(lead) - len(core))]
    bit = " ".join(lead + core + tail).replace('"', "").strip(" ,;:")
    return (("…" if len(lead) < len(before) or start > first else "") + bit
            + ("…" if len(tail) < len(after) or last < full_end else ""))


def readable(text):
    """False for gibberish, other languages, or writing with so many misspellings that the AI should read it."""
    words = [t.lower() for t in tokenise(text) if t.isalpha()]
    if len(words) < 4:
        return False
    known = model()["known"]
    good = sum(w in known or len(w) == 1 for w in words)
    return good / len(words) >= 0.75 and len(set(words)) / len(words) > 0.35


# Writing about the child's own life, and hard subjects in any writing. The AI reads these, because it can notice that
# a child may be describing something real. It is meant to be wide: a wrong guess only costs one AI request.
REAL_LIFE = re.compile(r"recount|diary|autobiography|letter", re.I)
_HARD = re.compile(
    r"\b(?:hurt\w*|hit|hits|hitting|beat|beats|beaten|beating|punch\w*|slap\w*|smack\w*|kick(?:s|ed|ing)? (?:me|him|her|us|them)|chok\w+|"
    r"strangl\w*|whip\w*|bruis\w*|bleed\w*|blood\w*|kill\w*|die|dies|died|dying|dead|death|suicid\w*|knife|knives|guns?|hat(?:e|es|ed|ing)|"
    r"alone|lonely|cry|cries|cried|crying|sob\w*|afraid|frighten\w*|terrif\w*|scared|unsafe|safe|secrets?|touch\w*|bull(?:y|ies|ied|ying)|drunk|"
    r"drugs?|alcohol|starv\w*|hungry|lock(?:s|ed|ing)?|nobody|no one|worthless|useless|stupid|ugly|disappear\w*|naked|undress\w*|"
    r"clothes off|my bed|police|divorc\w*|hospital|ambulance|step-?(?:mum|mom|dad|mother|father)|foster|miserable|depress\w*|"
    r"(?:run|ran|running) away|give up|go(?:ing)? home|(?:shout|yell|scream)\w* at|threw \w+ at|don't tell|not to tell|tell anyone|"
    r"cut (?:my|me|her|his|him))\b"
    r"|\b(?:mum|mom|mummy|mommy|mother|dad|daddy|father|uncle|aunt|auntie|grandad|grandpa|grandma|nan|brother|sister|cousin|teacher|"
    r"babysitter|nanny|coach|neighbou?r|man|he|she|they)\b[^.!?]{0,60}\b(?:me|my)\b", re.I)


def for_the_ai(text, subgenre):
    """True if the AI should read this part for the child's wellbeing, whatever the helper could say about it."""
    return bool(REAL_LIFE.search(subgenre or "") or _HARD.search(plain(text)))


def feedback(text, level, fiction, block_names, checklist, name="", subgenre=""):
    """Short feedback on one part of a piece, or None when the AI should read it instead.

    level: "lower", "middle" or "upper". checklist: the tick-box lines for this part."""
    text = plain(text).strip()
    parts = [b.split(":", 1)[-1] for b in block_names]
    if not model() or len(text.split()) > MAX_LOCAL_WORDS or not readable(text):
        return None
    if all(SKIP_PARTS.search(p) for p in parts) or for_the_ai(text, subgenre):
        return None
    young = level == "lower"
    is_list = any(LIST_PARTS.search(p) for p in parts)
    slips = find_slips(text, whole_sentences=not is_list)
    if len(slips) > max(5, len(text.split()) // 5):
        return None
    bad = [s["wrote"] for s in slips if s["kind"] in ("spelling", "mixup", "grammar", "agreement", "article", "capital_i")]
    meant = text                                # what the child meant, so "becos" still counts as "because"
    for s in slips:
        if s["kind"] == "spelling":
            meant = re.sub(r"\b" + re.escape(s["wrote"]) + r"\b", s["better"], meant)
    wanted = " ".join(checklist or ()).lower()
    asked = [n for n, f in FEATURES.items() if re.search(f[0], wanted)]
    order = asked + [n for n in ("speech", "simile", "link", "describing", "verb", "feeling", "sound", "question", "opener", "number") if n not in asked]

    star, used = "", ""
    for n in order:
        hit = _has(n, text, level)
        bit = _snippet(text, hit, bad) if hit else ""
        if bit:
            star, used = f"{FEATURES[n][1][0 if young else 1]}: “{bit}”", n
            break
    if not star:
        return None

    first = {"lower": ("capital", "end_mark", "capital_i", "run_on", "spelling", "mixup"),
             "middle": ("run_on", "end_mark", "capital", "mixup", "capital_i", "agreement", "grammar", "spelling"),
             "upper": ("run_on", "mixup", "grammar", "agreement", "capital", "end_mark", "capital_i", "article", "spelling")}[level]
    misspelt = [x["wrote"].lower() for x in slips if x["kind"] == "spelling"]
    known = model()["known"]
    slips = [x for x in slips if x["kind"] == "spelling"      # never show a "better" version that still has a mistake in it
             or all(t in known and t not in misspelt for t in tokenise(x["better"]) if t.isalpha() and t == t.lower() and len(t) > 1)]
    slips.sort(key=lambda s: first.index(s["kind"]) if s["kind"] in first else 99)
    if slips:
        s = slips[0]
        fix = f"Change \"{s['wrote']}\" to \"{s['better']}\"" + (" and check that spelling." if s["kind"] == "spelling" else f", because {s['why']}.")
    elif doubtful(text):
        return None
    else:
        ups = word_upgrades(text, 1)
        if not ups:
            return None
        u = ups[0]
        fix = f"Swap \"{u['wrote']}\" for a stronger word, like \"{u['better'][0]}\" or \"{u['better'][1]}\"."

    options = [n for n in asked if FEATURES[n][2]] + (["describing", "link", "feeling"] if fiction else ["link", "describing"])
    missing = [n for n in dict.fromkeys(options)
               if n != used and not _has(n, meant, level) and (fiction or n not in _FICTION_ONLY | {"speech"} or n in asked and n == "speech")]
    if not missing:
        return None
    wish = FEATURES[missing[len(text) % min(3, len(missing))]][2][0 if young else 1]   # vary it from part to part
    hello = f"Well done, {name.strip()}! " if name.strip() else "Well done! "
    return f"🌟 {hello}{star}\n\n💡 {fix}\n\n✨ {wish}"


# ------------------------------------------------------------------
# Word upgrades and linking phrases
# ------------------------------------------------------------------
# Only swap a weak word where the stronger one still makes sense: {word: (must be followed by, must not be in this)}
_TO = r"(?:to|into|up|down|through|towards|toward|across|along|back|outside|inside|away|past|over|after|around|round|home)\b"
SWAP_RULES = {
    "went": (r"(?:to the|to a|to my|into|up|down|through|towards|across|along|back|outside|inside|home)\b", r"went to the (?:toilet|loo|doctor|dentist)|went (?:up|down) in"),
    "ran": (_TO, r"ran out of|ran away from home"), "walked": (_TO, ""), "looked": (r"(?:at|up|down|around|out|into|over|back)\b", r"looked (?:up to|out for|down on)"),
    "said": (r"", r"(?:it|sign|note|letter|book|which|that) said|said (?:that|to)|said goodbye"),
    "good": (r"", r"(?:too|so) good|good (?:at|for|morning|night|evening|afternoon|luck|bye)|feel good"), "bad": (r"", r"too bad|bad (?:at|for)|feel bad|felt bad"),
    "nice": (r"", r"nice (?:to|and)"), "big": (r"", r"big (?:brother|sister|deal|ben)"), "small": (r"", ""),
    "little": (r"", r"(?:a|too|very|so) little (?:bit|while|more|too|later|of)|little (?:by|brother|sister|red|did)"), "very": (r"", r"the very|very (?:much|well)"),
    "happy": (r"", r"happy (?:birthday|new|ever|ending)"), "sad": (r"", ""), "scary": (r"", ""), "funny": (r"", r"(?:feel|felt|smell\w*|taste\w*) funny"),
    "pretty": (r"", r"pretty (?:good|big|small|cool|bad|much|hard|scary|cold|hot|nice|fast|boring|sure|old|easy|funny|sad|tired)"),
    "old": (r"", r"years? old|year-old|old (?:friend|man|woman|lady|enough|school)|how old"), "fast": (r"[a-z]", r"(?<!a )(?<!the )(?<!very )(?<!so )fast"),
    "cold": (r"", r"a cold\b(?! \w)|cold (?:drink|water)"), "hot": (r"", r"hot (?:chocolate|dog|dogs|air)"), "tired": (r"", r"tired of"),
    "angry": (r"", ""), "great": (r"", r"(?:too|so) great|great (?:at|big|britain|grand\w*|wall|white)"), "loud": (r"", r"out loud"),
}


def _fits(word, sentence):
    rule = SWAP_RULES.get(word)
    if not rule:
        return False
    need, avoid = rule
    if avoid and re.search(r"\b(?:" + avoid + ")", sentence, re.I):
        return False
    return re.search(r"\b" + word + r"\b(?!')" + (r"\s+" + need if need else ""), sentence, re.I) is not None


def _swap_word(sentence, word, new):
    out = re.sub(r"(?<![A-Za-z])" + word + r"(?![A-Za-z])", lambda m: _like(m.group(0), new), sentence, count=1, flags=re.I)
    vowel = new[:1] in "aeiou"
    return re.sub(r"\b([Aa])n?(?= " + re.escape(new) + r"\b)", lambda m: m.group(1) + ("n" if vowel else ""), out, flags=re.I)


def word_upgrades(text, n=2):
    from vocab_coach import WEAK_MEANINGS, WEAK_WORDS

    sents, out, used = sentences(text), [], set()
    meanings = {**WEAK_MEANINGS, "exclaimed": "said loudly with strong feeling", "marched": "walked with strong steps"}
    for word, better in WEAK_WORDS.items():
        hit = next((s for s in sents if s not in used and _fits(word, s)), None)
        if not hit:
            continue
        better = [b for b in better if not (word == "very" and b == "really") and not (word == "got")]
        if word == "said" and "!" in hit:
            better = ["exclaimed"] + [b for b in better if b != "exclaimed"]
        if word == "said" and re.search(r"\b(?:shout|yell|loud)", hit, re.I):
            continue
        used.add(hit)
        wrote = re.search(r"\b" + word + r"\b", hit, re.I).group(0)
        out.append({"wrote": wrote, "better": better[:3], "meaning": meanings.get(better[0], ""),
                    "example": _swap_word(hit, word, better[0])[:170], "sentence": hit})
        if len(out) == n:
            break
    return out


PHRASES = {  # kind of writing: (Grades 1-2, older)
    "story": (("After that,", "Soon,", "Then,"), ("After a while,", "Moments later,", "Before long,")),
    "steps": (("Next,", "After that,", "Then,"), ("Next,", "Once you have done that,", "After that,")),
}
# Only clear actions: "Soon, Sam ran home" works, but "Soon, he knew the answer" might change what the child meant.
_ACTION = re.compile(r"^(?:the |my |a )?[\w']+ (?:then |quickly |slowly )?(?:went|ran|saw|came|found|heard|fell|ate|flew|swam|took|picked|opened|"
                     r"walked|jumped|climbed|looked|grabbed|played|started|arrived|landed|stopped|turned|followed|rushed|raced|crept)\b", re.I)
_COMMAND = re.compile(r"^(?:add|put|mix|cut|pour|stir|take|fold|place|stick|draw|wash|peel|cook|bake|leave|wait|turn|press|fill|water|dig|tie|roll)\b", re.I)


def writing_kind(genre, subgenre):
    t = f"{genre} {subgenre}".lower()
    if re.search(r"instruct|how to|recipe", t):
        return "steps"
    if re.search(r"recount|diary", t) or ("non-fiction" not in t and "fiction" in t):
        return "story"
    return ""


def link_phrases(text, level, kind, n=2):
    sents = sentences(text)
    low = plain(text).lower()
    names = {t for i, t in enumerate(tokenise(text)) if t[:1].isupper()}
    good = []
    for s in sents[1:]:
        words = s.split()
        if not 4 <= len(words) <= 22 or s[:1] in "\"'" or s[-1:] == "?" or s[0].isdigit():
            continue
        if re.match(r"\w+,|" + TIME + r"|(?:and|but|so|because|when|also|however|this|that|after|before|as|if|dear|love)\b", s, re.I):
            continue
        if not (_ACTION if kind == "story" else _COMMAND).search(s):
            continue
        good.append(s)
    picks = good[:1] + ([good[len(good) // 2]] if len(good) > 1 else [])
    free = [p for p in PHRASES[kind][0 if level == "lower" else 1] if p.rstrip(",?").lower() not in low and p.endswith(",")]
    out = []
    for s, p in zip(picks, free):
        head = s.split()[0]
        keep = head in ("I",) or head.startswith("I'") or (head.rstrip("'s") in names and head.lower() not in model().get("common", {}))
        rest = s if keep else s[:1].lower() + s[1:]
        out.append({"phrase": p, "wrote": "", "where": f"before your sentence starting \"{' '.join(s.split()[:5])}\"", "example": f"{p} {rest}"[:170], "sentence": s})
    return out[:n]


def coach(text, level, genre, subgenre):
    """Word upgrades and linking phrases from the child's own sentences, in the shape vocab_coach.py uses, or None.
    Only the backup: the AI goes first, because it can follow the meaning and suggest technical terms."""
    kind = writing_kind(genre, subgenre)
    if not model() or not kind or level == "upper" or not readable(text):
        return None                       # older children, reports and arguments need suggestions that follow the meaning
    out = [{"kind": "word", "wrote": w["wrote"], "better": w["better"], "why": w["meaning"], "sentence": w["sentence"],
            "example": w["example"]} for w in word_upgrades(text, 3)]
    # Links only for instructions, where the steps really do happen in order. In a story the helper can't tell.
    links = link_phrases(text, level, kind, 1) if kind == "steps" else []
    out += [{"kind": "link", "wrote": "", "better": [p["phrase"]], "why": "it shows your reader the order of the steps", "fits": "yes",
             "sentence": p["sentence"], "example": p["example"]} for p in links]
    for item in out:
        item["example"] = re.sub(r"\bi\b(?!\.)", "I", item["example"])
    return {"upgrades": out} if out else None


# ------------------------------------------------------------------
# Next lessons after marking
# ------------------------------------------------------------------
LESSONS = {  # what went wrong: lesson for (Grades 1-2, Grades 3-4, Grades 5-6)
    "stops": ("l_end_marks", "l_end_marks", "u_clear_punctuation"), "capital": ("k1_proper", "k1_proper", "k2_proofreading"),
    "run_on": ("k1_and_but_or", "k2_sentence_types", "u_clauses"), "apostrophe": ("l_apostrophes", "k2_apostrophes", "k2_apostrophes"),
    "mixup": ("k2_proofreading", "k2_proofreading", "k2_proofreading"), "agreement": ("k2_agreement", "k2_agreement", "k2_agreement"),
    "article": ("k1_articles", "k1_articles", "k1_articles"), "grammar": ("k2_modal", "k2_modal", "u_standard_english"),
    "past": ("l_irregular_past", "l_irregular_past", "k2_irregular_past"), "speech": ("l_speech", "k2_direct_speech", "u_speech"),
    "comma": ("k1_commas", "k2_commas", "k2_commas"),
    "Wv": ("k1_story_words", "k2_overused", "uv_word_bank"), "Ws": ("k1_time_openers", "lv_openers", "u_sentence_variety"),
    "Wc": ("k1_story_words", "lv_impact", "uv_detail"), "Wg": ("k1_sentence", "k2_sentence_types", "u_clauses"),
}
_IRREGULAR = {"runned", "goed", "comed", "eated", "buyed", "catched", "teached", "thinked", "swimmed", "finded", "maked", "writed", "taked"}


def _fix_kind(wrote, better):
    """What sort of mistake one of the marker's corrections is."""
    w, b = plain(wrote), plain(better)
    if w.lower() in _IRREGULAR:
        return "past"
    if w.lower() == b.lower():
        return "capital"
    if b.count("'") != w.count("'") and w.replace("'", "").lower() == b.replace("'", "").lower():
        return "apostrophe"
    if b.count('"') > w.count('"'):
        return "speech"
    if sum(b.count(c) for c in ".!?") > sum(w.count(c) for c in ".!?"):
        return "stops"
    if b.count(",") > w.count(","):
        return "comma"
    for s in find_slips(w, whole_sentences=False):
        if s["kind"] in ("agreement", "grammar", "article"):
            return s["kind"]
    a, c = tokenise(w.lower()), tokenise(b.lower())
    diff = [(x, y) for x, y in zip(a, c) if x != y] if len(a) == len(c) else []
    if diff and all(_MIX_OF.get(x) and _MIX_OF.get(x) == _MIX_OF.get(y) for x, y in diff):
        return "apostrophe" if any("'" in x + y for x, y in diff) else "mixup"
    if diff and all(x not in model().get("known", ()) for x, _ in diff):
        return "spelling"
    return "other"


def next_lessons(text, level, scores, maxes, fixes, lesson_ids):
    """1 to 3 lesson ids from lesson_ids, or None when the AI should choose (mostly spelling, or nothing clear)."""
    if not model():
        return None
    col = {"lower": 0, "middle": 1, "upper": 2}[level]
    kinds = []
    for f in fixes or []:
        if isinstance(f, dict):
            kinds += [_fix_kind(f.get("wrote", ""), f.get("better", ""))] * 2       # the marker's own findings count double
    for s in find_slips(text):
        k = {"capital_i": "capital", "end_mark": "stops"}.get(s["kind"], s["kind"])
        if k == "mixup" and "'" in s["word"]:
            k = "apostrophe"
        kinds.append("past" if s["wrote"].lower() in _IRREGULAR else k)
    if kinds and sum(k in ("spelling", "other") for k in kinds) > len(kinds) / 2:
        return None
    votes = {}
    for k in kinds:
        if k in LESSONS:
            votes[k] = votes.get(k, 0) + 1
    picks = [LESSONS[k][col] for k in sorted(votes, key=votes.get, reverse=True)[:2]]
    ratios = sorted((scores.get(k, 0) / maxes[k], k) for k in ("Wv", "Ws", "Wc", "Wg") if maxes.get(k) and k in scores)
    if ratios and ratios[0][0] < 0.75:
        picks.append(LESSONS[ratios[0][1]][col])
    picks = [p for p in dict.fromkeys(picks) if p in lesson_ids][:3]
    return picks or None


# ------------------------------------------------------------------
# Writing prompts and Extra Help (the words live in otis_helper_bank.py)
# ------------------------------------------------------------------
def idea(genre_key, level, seen):
    """A ready-made writing prompt this child hasn't had yet, or None when they have had them all."""
    from otis_helper_bank import IDEAS, TAILS
    import random

    fresh = [i for i in IDEAS.get(genre_key, ()) if i[0] not in seen]
    if not fresh:
        return None
    title, task = random.choice(fresh)
    tail = TAILS.get(genre_key) or TAILS.get("fiction")
    return {"topic": title, "writing_prompt": f"{task} {tail[0 if level == 'lower' else 1]}".strip()}


def part_role(label):
    t = label.lower()
    for role, pattern in (("exposition", "exposition"), ("rising", "rising action"), ("climax", "climax"), ("falling", "falling action"),
                          ("resolution", "resolution"), ("end", r"conclusion|closing|sign-off|call to action"), ("tips", "tips"),
                          ("need", "what you need"), ("start", r"introduction|opening|lead paragraph|why it matters"),
                          ("middle", r"main body|body paragraphs|steps|key sections|main arguments|the solution|the problem")):
        if re.search(pattern, t):
            return role
    return ""


def guide(genre_key, label, level, vault_items):
    """Words and phrases for one part, in the shape render_guide_extras() uses, or None."""
    from otis_helper_bank import PART_PHRASES, WORDS
    import random

    role = part_role(label)
    fiction = role in ("exposition", "rising", "climax", "falling", "resolution")
    family = "fiction" if fiction else "Persuasive Writing" if genre_key.startswith("Persuasive Writing") else genre_key
    phrases = PART_PHRASES.get((family, role))
    if not phrases:
        return None
    names = {genre_key, family, {"Balanced Argument": "Discussion (Balanced Argument)"}.get(genre_key, "")}
    ok = {"lower": ("lower", "both"), "middle": ("lower", "upper", "both"), "upper": ("upper", "both")}[level]
    words = [{"word": i["text"], "meaning": i["meaning"]} for i in vault_items or ()
             if i.get("type") == "word" and i.get("genre") in names and i.get("level", "both") in ok and i.get("meaning")]
    have = {w["word"].lower() for w in words}
    words += [{"word": w, "meaning": m} for w, m, lv in WORDS.get(genre_key, ()) if w not in have and lv in ok]
    if len(words) < 3:
        return None
    random.shuffle(words)
    return {"point_scoring_phrases": list(phrases[0 if level == "lower" else 1]), "suggested_vocabulary": words[:4]}


# ------------------------------------------------------------------
# Today's OpenRouter allowance
# ------------------------------------------------------------------
IMPORTANT = ("mark", "transcribe", "vocab_coach")     # only these may use the last part of the day's allowance
RESERVE = 0.30


class Allowance:
    """Counts OpenRouter requests for the current UTC day (when the allowance resets). Shared by everyone using the app.

    sync() asks OpenRouter for the real figures every few minutes: 50 a day on an account that has never bought 10 credits,
    1,000 after that. In between, or if it can't be reached, this counts for itself."""

    def __init__(self, limit=1000):
        self.limit, self.day, self.used, self.full = limit, None, 0, False
        self.ai, self.own = {}, {}
        self.lock = threading.Lock()
        self.synced = 0.0

    def sync(self, api_key, every=600):
        """Get today's limit and count from OpenRouter (https://openrouter.ai/docs/api-reference/limits). Never raises."""
        with self.lock:
            if not api_key or time.time() - self.synced < every:
                return
            self.synced = time.time()
        try:
            import requests

            r = requests.get("https://openrouter.ai/api/v1/key", headers={"Authorization": f"Bearer {api_key}"}, timeout=4)
            r.raise_for_status()
            day = (r.json().get("data") or {}).get("free_model_daily_requests") or {}
            limit, used = int(day["limit"]), int(day["used"])
        except Exception as exc:
            print(f"[otis] could not read today's OpenRouter allowance, counting here instead: {type(exc).__name__}")
            return
        with self.lock:
            self._today()
            self.limit, self.used = limit, used

    def _today(self):
        today = datetime.now(timezone.utc).date()
        if today != self.day:
            if self.day:
                print("[otis] " + self._line())
            self.day, self.used, self.full, self.ai, self.own = today, 0, False, {}, {}

    def _line(self):
        return f"{self.day}: {self.used} OpenRouter requests, AI jobs {self.ai}, done by Otis's own helper {self.own}"

    def may_use(self, task):
        with self.lock:
            self._today()
            if self.full or self.used >= self.limit:
                return False
            return task in IMPORTANT or self.used < self.limit * (1 - RESERVE)

    def sent(self, task):
        with self.lock:
            self._today()
            self.used += 1

    def job(self, task, own):
        with self.lock:
            self._today()
            box = self.own if own else self.ai
            box[task] = box.get(task, 0) + 1
            if (sum(self.own.values()) + sum(self.ai.values())) % 25 == 0:
                print("[otis] " + self._line())

    def failed(self, exc):
        """True if OpenRouter itself is refusing (day or minute limit), so its other free models would refuse too."""
        text = str(exc).lower()
        if "429" not in text and getattr(exc, "status_code", None) != 429:
            return False
        headers = getattr(getattr(exc, "response", None), "headers", None) or {}
        try:
            top, left = int(headers.get("x-ratelimit-limit")), int(headers.get("x-ratelimit-remaining"))
        except (TypeError, ValueError):
            top, left = 0, 1
        if "per-day" in text or (top >= 50 and left <= 0):
            with self.lock:
                self._today()
                self.full = True
            print("[otis] OpenRouter's daily allowance is used up; not asking it again until midnight UTC")
            return True
        return "per-min" in text or (0 < top < 50 and left <= 0)


allowance = Allowance()

# Prompts and word lists the AI has already written, kept for a day so the same request isn't paid for twice.
_SAVED = {}


def saved(key, seen=()):
    """Something the AI already wrote for exactly this request that this child hasn't had yet, or None."""
    for when, name, value in _SAVED.get(key, ()):
        if time.time() - when < 86400 and name not in seen:
            return value
    return None


def save(key, name, value):
    with _LOCK:
        if len(_SAVED) > 500:
            for old in list(_SAVED)[:100]:
                _SAVED.pop(old, None)
        _SAVED[key] = ([e for e in _SAVED.get(key, []) if time.time() - e[0] < 86400] + [(time.time(), name, value)])[-8:]
