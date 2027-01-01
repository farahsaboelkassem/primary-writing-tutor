"""Makes otis_helper_model.json.gz, the trained part of Otis's built-in helper (otis_helper.py).

The app never runs this. Run it only to retrain the helper:

    pip install "scikit-learn>=1.10"
    python train_otis_helper.py --books FOLDER --words FILE [FILE ...] --common-words FILE

  --books         a folder of public domain books as .txt files. The current model used the "gutenberg" package from
                  https://www.nltk.org/nltk_data/ (Alice, Bryant, Burgess, Edgeworth, Chesterton and Austen)
  --words         word lists, one word per line, of correct spellings (Ubuntu's wbritish and wamerican packages)
  --common-words  a shorter list of everyday words (Ubuntu's wbritish-small package)

It learns three things, from those books and this app's own reading passages and example pieces, never from
children's writing:
  mixups   which of there / their / they're (and so on) fits the words around it
  stops    where one sentence ends and the next begins
  common   how common each word is, used to pick the likeliest spelling

The word lists come from SCOWL, Copyright 2000-2011 by Kevin Atkinson: "Permission to use, copy, modify, distribute and sell
these word lists, the associated scripts, the output created from the scripts, and its documentation for any purpose is
hereby granted without fee, provided that the above copyright notice appears in all copies and that both that copyright
notice and this permission notice appear in supporting documentation. Kevin Atkinson makes no representations about the
suitability of this array for any purpose. It is provided "as is" without express or implied warranty."

It keeps every tenth block of text back, and prints how often the helper would wrongly correct that text.
"""
import argparse
import ast
import collections
import gzip
import json
import os
import random
import re

import otis_helper as oh

HERE = os.path.dirname(os.path.abspath(__file__))
BOOKS = {"carroll-alice": 3, "bryant-stories": 3, "burgess-busterbrown": 3, "edgeworth-parents": 2, "chesterton-brown": 1,
         "chesterton-thursday": 1, "chesterton-ball": 1, "austen-emma": 1, "austen-sense": 1, "austen-persuasion": 1}
APP_FILES = {"reading_content.py": 6, "stage_content.py": 6, "writing_tutor.py": 3, "otis_helper_bank.py": 3}
EVERYDAY_FLOOR = 20        # uses per million words given to everyday words the (old) books hardly use


def app_text(name):
    """Whole sentences from one of the app's own content files. Files with deliberate mistakes in them are not used."""
    with open(os.path.join(HERE, name), encoding="utf-8") as f:
        tree = ast.parse(f.read())
    out = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            t = node.value
            if len(t.split()) >= 6 and not re.search(r"[{}<>_\[\]=]|\n\s*-", t) and re.match(r"[\"'A-Z]", t) and t.rstrip()[-1:] in ".!?\"'":
                out.append(" ".join(t.split()))
    return out


def book_text(path):
    with open(path, encoding="utf-8", errors="ignore") as f:
        t = f.read()
    t = re.sub(r"\[[^\]]*\]", " ", t).replace("--", ", ").replace("_", "")
    t = re.sub(r"(?<!\w)'(?=\w)|(?<=[.,!?])'(?!\w)", '"', t)      # old books use ' for speech
    return [" ".join(p.split()) for p in re.split(r"\n\s*\n", t) if len(p.split()) > 5 and not p.isupper()]


def load(folder):
    """[(sentence, weight)] to learn from, and the same kept back for checking."""
    train, check = [], []
    sources = [(app_text(n), w) for n, w in APP_FILES.items()]
    for name, w in BOOKS.items():
        path = os.path.join(folder, name + ".txt")
        if os.path.exists(path):
            sources.append((book_text(path), w))
        else:
            print("missing book:", name)
    for paras, w in sources:
        for n, p in enumerate(paras):
            (check if n % 10 == 9 else train).append(([s for s in oh.sentences(p)], w))
    return train, check


def fit(rows, labels, weights, c):
    from sklearn.feature_extraction import DictVectorizer
    from sklearn.linear_model import LogisticRegression

    count = collections.Counter(f for r in rows for f in r)
    vec = DictVectorizer()
    x = vec.fit_transform([{f: 1 for f in r if count[f] >= 2} for r in rows])
    lr = LogisticRegression(alpha=1 / c, max_iter=400)
    lr.fit(x, labels, sample_weight=weights)
    return vec.get_feature_names_out(), lr


def weights_of(names, coef, small):
    return {n: round(float(v), 2) for n, v in zip(names, coef) if abs(v) >= small}


SHORT = {("they", "are"): "they're", ("we", "are"): "we're", ("you", "are"): "you're", ("it", "is"): "it's"}


def shorten(toks):
    """The same text with "they are" as "they're" (and so on), because old books hardly use the short forms."""
    out, i = [], 0
    while i < len(toks):
        pair = tuple(t.lower() for t in toks[i:i + 2])
        if pair in SHORT and i + 2 < len(toks) and oh._is_word(toks[i + 2]):
            out.append(SHORT[pair])
            i += 2
        else:
            out.append(toks[i])
            i += 1
    return out


def learn_mixups(train):
    data = {k: ([], [], []) for k in oh.MIXUPS}
    for sents, w in train:
        toks = shorten(oh.tokenise(" ".join(sents)))
        for i, t in enumerate(toks):
            k = oh._MIX_OF.get(t.lower())
            if k:
                for box, v in zip(data[k], (oh.mix_features(toks, i), t.lower(), w)):
                    box.append(v)
    out = {}
    for k, (rows, labels, weights) in data.items():
        seen = collections.Counter(labels)
        if any(seen[w] < 25 for w in oh.MIXUPS[k]):
            print(f"  {k}: not enough examples of every word, left to the AI {dict(seen)}")
            continue
        names, lr = fit(rows, labels, weights, 1.0)
        coefs, bases = lr.coef_, lr.intercept_
        if len(lr.classes_) == 2:
            coefs, bases = [-coefs[0] / 2, coefs[0] / 2], [-bases[0] / 2, bases[0] / 2]
        out[k] = {str(c): {"b": round(float(b), 3), "w": weights_of(names, co, 0.05)} for c, co, b in zip(lr.classes_, coefs, bases)}
        print(f"  {k}: {dict(seen)}")
    return out


def low(toks):
    return [t if t == "I" or t.startswith("I'") else t.lower() for t in toks]


def learn_stops(train, rng):
    rows, labels, weights = [], [], []

    def read(toks, joins, w):
        start = 0
        for i in range(1, len(toks) - 1):
            if not oh._is_word(toks[i]):
                start = i + 1
            elif oh._is_word(toks[i - 1]) and i - start >= 3 and len(toks) - i >= 3:
                if i in joins or rng.random() < 0.35:
                    rows.append(oh.stop_features(toks, i, start))
                    labels.append(int(i in joins))
                    weights.append(w if i in joins else w / 0.35)

    for sents, w in train:
        for n, s in enumerate(sents):
            a = low(oh.tokenise(s))
            if '"' in a or len(a) < 4:
                continue
            read(a, (), w)
            b = low(oh.tokenise(sents[n + 1])) if n + 1 < len(sents) else []
            if len(b) >= 4 and '"' not in b and a[-1] in ".!?":
                read(a[:-1] + b, (len(a) - 1,), w)
    print(f"  {len(rows)} places looked at, {sum(labels)} of them sentence ends")
    names, lr = fit(rows, labels, weights, 0.5)
    return {"b": round(float(lr.intercept_[0]), 3), "w": weights_of(names, lr.coef_[0], 0.08)}


def read_words(paths, names=True):
    """names=False leaves out words that are only ever written with a capital, such as Sam."""
    out = set()
    for p in paths:
        with open(p, encoding="utf-8", errors="ignore") as f:
            out |= {w.strip().lower() for w in f if re.fullmatch(r"[A-Za-z]+" if names else r"[a-z]+", w.strip())}
    return out


def learn_words(train, lists, plain, everyday):
    count = collections.Counter()
    for sents, w in train:
        for s in sents:
            for t in oh.tokenise(s):
                if t.isalpha():
                    count[t.lower()] += w
    total = sum(count.values()) / 1e6
    known = lists | {w for w, n in count.items() if n >= 6}
    known -= set(oh.KNOWN_SLIPS)
    common = {}
    for w in known:
        n = max(count[w] / total, EVERYDAY_FLOOR if w in everyday and len(w) > 2 else 0)
        if n >= 5 and w in plain and w not in oh.NEVER_SUGGEST:
            common[w] = int(round(n))
    return " ".join(sorted(known)), common


def report(check):
    """How often the helper corrects text that was already right."""
    words, wrong = 0, collections.defaultdict(list)
    for sents, _ in check:
        text = " ".join(sents)
        words += len(text.split())
        for s in oh.find_slips(text):
            wrong[s["kind"]].append(f"{s['wrote']} -> {s['better']}")
    found, total = 0, 0
    for sents, _ in check:                      # put one mix-up into each block and see if it is found
        toks = oh.tokenise(" ".join(sents))
        spots = [i for i, t in enumerate(toks) if t.lower() in oh._MIX_OF and oh._MIX_OF[t.lower()] in oh.model()["mixups"]]
        if spots:
            i = spots[len(spots) // 2]
            p = oh.mix_probs(oh._MIX_OF[toks[i].lower()], oh.mix_features(toks, i))
            total += 1
            found += p.get(toks[i].lower(), 0) >= oh.MIX_SURE
    print(f"Mix-ups it would be sure enough to correct: {found} of {total}")
    print(f"Kept-back text: {words} words")
    for k, v in wrong.items():
        print(f"  {k}: {len(v)} wrong corrections, e.g. {v[:12]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--books", required=True)
    ap.add_argument("--words", nargs="+", required=True)
    ap.add_argument("--common-words", required=True)
    a = ap.parse_args()
    train, check = load(a.books)
    print("Mix-ups")
    mixups = learn_mixups(train)
    print("Sentence ends")
    stops = learn_stops(train, random.Random(7))
    known, common = learn_words(train, read_words(a.words + [a.common_words]), read_words(a.words, names=False),
                                read_words([a.common_words], names=False))
    data = json.dumps({"mixups": mixups, "stops": stops, "known": known, "common": common}, separators=(",", ":"), sort_keys=True)
    with open(oh.MODEL_FILE, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as f:
        f.write(data.encode("utf-8"))
    print(f"Saved {oh.MODEL_FILE}: {os.path.getsize(oh.MODEL_FILE) // 1024} KB, {len(common)} spelling suggestions")
    report(check)


if __name__ == "__main__":
    main()
