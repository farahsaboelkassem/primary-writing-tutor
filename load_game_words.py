"""Upload (or re-upload) a words CSV into the game_words table.

Usage:  python load_game_words.py game_words.csv
Needs SUPABASE_URL and SUPABASE_SERVICE_KEY in the environment (the service key, not the public one).
Existing word+category pairs are updated and new ones added, so you can keep growing the CSV.
"""
import csv
import os
import sys

from supabase import create_client

path = sys.argv[1] if len(sys.argv) > 1 else "game_words.csv"
client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])

rows = []
with open(path, newline="", encoding="utf-8") as f:
    for r in csv.DictReader(f):
        word = (r.get("word") or "").strip()
        if not word:
            continue
        band = (r.get("band") or "both").strip().lower()
        rows.append({
            "word": word.lower(),
            "category": (r.get("category") or "General").strip(),
            "band": band if band in ("lower", "upper", "both") else "both",
            "level": int(r.get("level") or 1),
            "points": int(r.get("points") or 10),
            "hint": (r.get("hint") or "").strip() or None,
        })

for i in range(0, len(rows), 500):
    client.table("game_words").upsert(rows[i:i + 500], on_conflict="word,category").execute()
print(f"Loaded {len(rows)} words.")
