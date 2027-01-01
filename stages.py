"""The three school stages, in one place. Change a stage here and every section follows.

    stage label (sidebar)   content level   built-in lists and question banks used
    Grades 1-2              lower           rows marked "lower"
    Grades 3-4              middle          rows marked "lower" AND "upper" (the old split was 1-3 / 4-6)
    Grades 5-6              upper           rows marked "upper"

The database still marks its content "lower" / "upper", so no table needs changing.
"""

AGE_BANDS = ("Grades 1-2", "Grades 3-4", "Grades 5-6")
DEFAULT_BAND = "Grades 3-4"
LEVEL_LABELS = {"lower": "Grades 1-2", "middle": "Grades 3-4", "upper": "Grades 5-6"}
GRADES = {"lower": (1, 2), "middle": (3, 4), "upper": (5, 6)}
_LEVELS_IN = {"lower": ("lower",), "middle": ("lower", "upper"), "upper": ("upper",)}

# Students saved before the change only had "Grades 1-3" or "Grades 4-6", which doesn't say which new
# stage they belong to. They start on the closest one and the sidebar asks them to confirm it.
_OLD_BANDS = {"lower": "Grades 1-2", "upper": "Grades 5-6"}


def normalise_band(value):
    """Any saved stage (new label, old label or nothing) -> one of AGE_BANDS."""
    if value in AGE_BANDS:
        return value
    text = str(value or "").strip().lower()
    for word, band in _OLD_BANDS.items():
        if text.startswith(word):
            return band
    return DEFAULT_BAND


def content_level(age_band):
    """'lower', 'middle' or 'upper' for a stage label."""
    band = normalise_band(age_band)
    return next(level for level, label in LEVEL_LABELS.items() if label == band)


def levels_in(level):
    """Which content markings a student on this level sees."""
    return _LEVELS_IN.get(str(level or "").lower(), (str(level or "").lower(),))
