"""Levels and badges, in one place: the ranks a child climbs with XP, and every badge they can earn.

To add a rank, add a line to TITLE_TIERS. To add a badge, add a line to BADGES: nothing else needs changing.
Never rename a badge id or raise the target of an existing one. Badges already in a child's account are never removed.

Nothing here talks to the database or draws widgets: auth_progress.py saves the results, app.py shows them.
"""
import html
from collections import namedtuple
from datetime import datetime, timedelta

# XP needed, rank. The original five ranks (0, 100, 250, 450, 700) keep their names and their XP, so nobody drops back.
TITLE_TIERS = [
    (0, "Novice Scribbler"), (50, "Ink Explorer"), (100, "Word Explorer"), (175, "Sentence Sprinter"),
    (250, "Paragraph Builder"), (350, "Scene Painter"), (450, "Story & Fact Crafter"), (575, "Plot Twister"),
    (700, "Master Pen-Wielder"), (900, "Dialogue Dynamo"), (1150, "Chapter Champion"), (1450, "Suspense Spinner"),
    (1800, "Genre Explorer"), (2200, "Fact Detective"), (2700, "Metaphor Magician"), (3300, "World Weaver"),
    (4000, "Legend Scribe"), (5000, "Golden Quill"), (6500, "Story Sage"), (8000, "Grand Author"),
]

Badge = namedtuple("Badge", "id icon name how metric target group")

BADGES = [
    # Writing
    Badge("first_step", "🌱", "First Ink Drop", "Finish your first activity", "activities", 1, "Writing"),
    Badge("marker_pro", "🏟️", "Arena Contender", "Get 3 pieces marked", "marked", 3, "Writing"),
    Badge("marked_10", "📝", "Story Stacker", "Get 10 pieces marked", "marked", 10, "Writing"),
    Badge("marked_25", "🎖️", "Seasoned Writer", "Get 25 pieces marked", "marked", 25, "Writing"),
    Badge("marked_50", "👑", "Arena Legend", "Get 50 pieces marked", "marked", 50, "Writing"),
    Badge("words_500", "📄", "Page Filler", "Write 500 words in marked pieces", "words", 500, "Writing"),
    Badge("words_2000", "📗", "Chapter Writer", "Write 2,000 words in marked pieces", "words", 2000, "Writing"),
    Badge("words_5000", "📚", "Book Builder", "Write 5,000 words in marked pieces", "words", 5000, "Writing"),
    Badge("words_10000", "🏰", "Ten Thousand Words", "Write 10,000 words in marked pieces", "words", 10000, "Writing"),
    Badge("styles_3", "🎨", "Style Sampler", "Get 3 different kinds of writing marked", "styles", 3, "Writing"),
    Badge("styles_6", "🧭", "Genre Hopper", "Get 6 different kinds of writing marked", "styles", 6, "Writing"),
    Badge("styles_10", "🌍", "Writer of All Trades", "Get 10 different kinds of writing marked", "styles", 10, "Writing"),
    # Words, lessons and reading
    Badge("vocab_collector", "💎", "Vault Keeper", "Collect 10 words or phrases", "vocab", 10, "Learning"),
    Badge("vocab_25", "💰", "Word Hoarder", "Collect 25 words or phrases", "vocab", 25, "Learning"),
    Badge("vocab_50", "🗝️", "Vault Master", "Collect 50 words or phrases", "vocab", 50, "Learning"),
    Badge("vocab_100", "🐲", "Word Dragon", "Collect 100 words or phrases", "vocab", 100, "Learning"),
    Badge("quiz_ace", "🧠", "Quiz Challenger", "Finish 3 quizzes or drills", "quizzes", 3, "Learning"),
    Badge("quiz_10", "🎯", "Sharp Shooter", "Finish 10 quizzes or drills", "quizzes", 10, "Learning"),
    Badge("quiz_25", "⚡", "Quiz Whizz", "Finish 25 quizzes or drills", "quizzes", 25, "Learning"),
    Badge("quiz_75", "🚀", "Quiz Rocket", "Finish 75 quizzes or drills", "quizzes", 75, "Learning"),
    Badge("read_1", "📖", "Page Turner", "Finish a reading activity", "reading", 1, "Learning"),
    Badge("read_5", "🔍", "Story Detective", "Finish 5 reading activities", "reading", 5, "Learning"),
    Badge("read_15", "🦉", "Wise Reader", "Finish 15 reading activities", "reading", 15, "Learning"),
    Badge("spell_3", "🐝", "Spelling Bee", "Finish 3 spelling drills", "spelling", 3, "Learning"),
    Badge("spell_10", "🍯", "Queen Bee", "Finish 10 spelling drills", "spelling", 10, "Learning"),
    # Keeping going
    Badge("streak_3", "🔥", "On a Roll", "Practise 3 days in a row", "streak", 3, "Adventure"),
    Badge("streak_7", "☄️", "Week of Wonder", "Practise 7 days in a row", "streak", 7, "Adventure"),
    Badge("streak_14", "🌋", "Unstoppable", "Practise 14 days in a row", "streak", 14, "Adventure"),
    Badge("streak_30", "🌞", "Month Master", "Practise 30 days in a row", "streak", 30, "Adventure"),
    Badge("places_3", "🗺️", "Explorer", "Try 3 places on the map", "places", 3, "Adventure"),
    Badge("places_6", "⛵", "Island Hopper", "Try 6 places on the map", "places", 6, "Adventure"),
    Badge("games_5", "🎮", "Player One", "Win XP in games 5 times", "games", 5, "Adventure"),
    Badge("games_20", "🕹️", "Game Champion", "Win XP in games 20 times", "games", 20, "Adventure"),
    # XP
    Badge("rising_author", "⭐", "Rising Author", "Reach 100 XP", "xp", 100, "XP"),
    Badge("rising_star", "✨", "Rising Quill", "Reach 250 XP", "xp", 250, "XP"),
    Badge("master_storyteller", "🏆", "Master Storyteller", "Reach 500 XP", "xp", 500, "XP"),
    Badge("xp_1000", "💫", "Shooting Star", "Reach 1,000 XP", "xp", 1000, "XP"),
    Badge("xp_2500", "🪐", "Out of This World", "Reach 2,500 XP", "xp", 2500, "XP"),
    Badge("xp_5000", "🌌", "Galaxy of Words", "Reach 5,000 XP", "xp", 5000, "XP"),
]
BADGE_BY_ID = {b.id: b for b in BADGES}
GROUPS = (("Writing", "✍️ Writing"), ("Learning", "🧠 Learning"), ("Adventure", "🗺️ Adventure"), ("XP", "⭐ XP"))

# Badges for doing one special thing (given by auth_progress.grant_badge). The label is what the app passes in.
EVENT_BADGE_INFO = {
    "🏅 First Arena Score": "Get a piece of writing marked in the Marking Arena",
    "🌟 High Flyer (20+/25)": "Score 20 or more out of 25",
    "🧱 Block Builder": "Get Otis's feedback on a part of your writing",
    "📈 Rewriter": "Beat your best score on a piece you wrote before",
    "🧩 Gap Filler": "Finish a Fill the Gaps text",
    "🎲 Story Dice Star": "Use your Story Dice words in a marked story",
    "📚 Word Wizard": "Score 5 or more out of 6 on a Vocabulary Vault quiz",
    "🎭 Language Legend": "Practise 5 Language Arts lessons",
    "✏️ Grammar Guardian": "Practise 8 Grammar & Punctuation lessons",
}


# ------------------------------------------------------------------
# Levels
# ------------------------------------------------------------------
def level_number(xp):
    """1 for the first rank, 2 for the next, and so on."""
    return sum(1 for need, _ in TITLE_TIERS if int(xp or 0) >= need) or 1


def rank_for(xp):
    return TITLE_TIERS[level_number(xp) - 1][1]


def level_info(xp):
    """(rank, % of the way to the next rank, XP needed for it or None at the top)."""
    n = level_number(xp)
    floor, rank = TITLE_TIERS[n - 1]
    if n == len(TITLE_TIERS):
        return rank, 100, None
    ceiling = TITLE_TIERS[n][0]
    return rank, int((int(xp or 0) - floor) / (ceiling - floor) * 100), ceiling


# ------------------------------------------------------------------
# Badges
# ------------------------------------------------------------------
def _best_streak(days):
    best = run = 0
    last = None
    for day in sorted(days):
        run = run + 1 if last and day - last == timedelta(days=1) else 1
        best, last = max(best, run), day
    return best


def _words_in(row):
    value = row.get("word_count")
    if value is None and isinstance(row.get("details"), dict):
        value = row["details"].get("word_count")
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def measure(logs, vocab_count, xp):
    """What the badges count, from the activity log. Care notes are kept in the same log and never count."""
    logs = [r for r in logs or [] if r.get("activity_type") != "wellbeing_flag"]
    marked = [r for r in logs if r.get("activity_type") == "marked_item"]
    days = set()
    for r in logs:
        try:
            days.add(datetime.fromisoformat(str(r.get("created_at") or "").replace("Z", "+00:00")).date())
        except ValueError:
            pass

    def section(word):
        return sum(1 for r in logs if word in str(r.get("section_name") or "").lower())

    return {
        "activities": len(logs),
        "marked": len(marked),
        "words": sum(_words_in(r) for r in marked),
        "styles": len({str(r.get("item_title")).strip().lower() for r in marked if r.get("item_title")}),
        "vocab": int(vocab_count or 0),
        "quizzes": sum(1 for r in logs if r.get("activity_type") == "quiz"),
        "reading": section("reading"),
        "spelling": section("spell"),
        "streak": _best_streak(days),
        "places": len({r.get("section_name") for r in logs if r.get("section_name")}),
        "games": sum(1 for r in logs if r.get("activity_type") == "game"),
        "xp": int(xp or 0),
    }


def new_badges(counts, have, today):
    """Badges now earned but not in `have` (a set of badge ids), ready to save. Only looks at what is in `counts`."""
    return [
        {"id": b.id, "name": b.name, "icon": b.icon, "description": b.how, "earned_on": today}
        for b in BADGES if b.id not in have and b.metric in counts and counts[b.metric] >= b.target
    ]


def next_up(counts, have, limit=3):
    """The badges the child is closest to, one for each thing we count."""
    best = {}
    for b in BADGES:
        if b.id not in have and b.metric not in best and b.metric in counts:
            best[b.metric] = b
    return sorted(best.values(), key=lambda b: -counts[b.metric] / b.target)[:limit]


# ------------------------------------------------------------------
# Pictures of them (HTML)
# ------------------------------------------------------------------
REWARDS_CSS = """
<style>
.rw-level { display:flex; align-items:center; gap:1.2rem; padding:1.1rem 1.4rem; border-radius:22px; color:#fff; margin-bottom:1rem;
  background:linear-gradient(120deg,var(--hero-a),var(--hero-b)); box-shadow:0 10px 24px rgba(20,16,60,.2); }
.rw-level * { color:#fff !important; }
.rw-num { flex:none; width:84px; height:84px; border-radius:50%; display:grid; place-content:center; text-align:center; line-height:1;
  background:rgba(255,255,255,.18); border:3px solid rgba(255,255,255,.75); font-family:'Baloo 2',cursive; font-weight:800; font-size:2rem; }
.rw-num small { display:block; font-size:.72rem !important; letter-spacing:.06em; }
.rw-main { flex:1; min-width:0; } .rw-rank { font-family:'Baloo 2',cursive; font-weight:800; font-size:1.6rem; line-height:1.15; }
.rw-bar { background:rgba(255,255,255,.28); border-radius:999px; height:16px; overflow:hidden; margin:.45rem 0 .3rem; }
.rw-bar > div { height:100%; border-radius:999px; background:linear-gradient(90deg,#ffd45c,#ff9a3c); }
.rw-grid { display:grid; grid-template-columns:repeat(auto-fill,minmax(150px,1fr)); gap:.7rem; margin:.3rem 0 1rem; }
.rw-badge { background:#fff; border:2px solid var(--accent); border-radius:18px; padding:.75rem .6rem; text-align:center; box-shadow:0 4px 12px rgba(40,34,90,.08); }
.rw-badge.locked { background:#f6f5fb; border:2px dashed #cfcae2; box-shadow:none; }
.rw-icon { font-size:2rem; line-height:1.2; } .rw-badge.locked .rw-icon { filter:grayscale(1); opacity:.45; }
.rw-name { font-family:'Baloo 2',cursive; font-weight:800; font-size:1rem; line-height:1.2; color:var(--ink); }
.rw-how { font-size:.84rem; line-height:1.3; color:var(--muted); margin-top:.15rem; }
.rw-mini { background:#dedaec; border-radius:999px; height:8px; overflow:hidden; margin:.45rem .3rem .2rem; }
.rw-mini > div { height:100%; background:var(--accent); border-radius:999px; }
.rw-count { font-size:.8rem; font-weight:800; color:var(--accent-dark); }
.rw-ranks { display:grid; grid-template-columns:repeat(auto-fill,minmax(190px,1fr)); gap:.45rem; }
.rw-step { border-radius:12px; padding:.4rem .7rem; background:#f6f5fb; color:var(--muted); font-size:.92rem; }
.rw-step.done { background:var(--accent-soft); color:var(--ink); font-weight:700; }
.rw-step.now { background:var(--accent); color:#fff; font-weight:800; }
@media (max-width:700px) { .rw-level { gap:.8rem; padding:1rem; } .rw-num { width:66px; height:66px; font-size:1.5rem; }
  .rw-rank { font-size:1.25rem; } .rw-grid { grid-template-columns:repeat(2,1fr); } }
</style>
"""


def level_card_html(xp):
    rank, pct, need = level_info(xp)
    n = level_number(xp)
    line = f"{xp:,} XP. Only {need - xp:,} more to reach {TITLE_TIERS[n][1]}!" if need else f"{xp:,} XP. You have reached the very top!"
    return (f'<div class="rw-level"><div class="rw-num"><small>LEVEL</small>{n}</div><div class="rw-main">'
            f'<div class="rw-rank">{html.escape(rank)}</div><div class="rw-bar"><div style="width:{max(pct, 3)}%"></div></div>'
            f'<div>{html.escape(line)}</div></div></div>')


def ranks_html(xp):
    now = level_number(xp)
    steps = "".join(
        f'<div class="rw-step {"now" if n == now else "done" if n < now else ""}">{n}. {html.escape(rank)}<br>'
        f'<small>{need:,} XP</small></div>' for n, (need, rank) in enumerate(TITLE_TIERS, start=1))
    return f'<div class="rw-ranks">{steps}</div>'


def _tile(icon, name, how, earned, count=None, target=None):
    extra = ""
    if not earned and target and target > 1:
        pct = min(100, int(100 * count / target))
        extra = f'<div class="rw-mini"><div style="width:{pct}%"></div></div><div class="rw-count">{min(count, target):,} of {target:,}</div>'
    return (f'<div class="rw-badge{"" if earned else " locked"}"><div class="rw-icon">{icon}</div>'
            f'<div class="rw-name">{html.escape(name)}</div><div class="rw-how">{html.escape(how)}</div>{extra}</div>')


def badge_grid_html(badges, counts, have):
    return '<div class="rw-grid">' + "".join(
        _tile(b.icon, b.name, b.how, b.id in have, counts.get(b.metric, 0), b.target) for b in badges) + "</div>"


def event_grid_html(names):
    """The one-off badges. names: the names (without icon) the child already has."""
    tiles = []
    for label, how in EVENT_BADGE_INFO.items():
        icon, name = label.split(" ", 1)
        tiles.append(_tile(icon, name, how, name in names))
    return f'<div class="rw-grid">{"".join(tiles)}</div>'
