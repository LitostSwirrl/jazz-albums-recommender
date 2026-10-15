STYLE_ERA = {
    "Dixieland": "early-jazz",
    "Ragtime": "early-jazz",
    "Swing": "swing",
    "Big Band": "swing",
    "Bop": "bebop",
    "Cool Jazz": "cool-jazz",
    "Hard Bop": "hard-bop",
    "Post Bop": "hard-bop",
    "Modal": "hard-bop",
    "Soul-Jazz": "hard-bop",
    "Free Jazz": "free-jazz",
    "Avant-garde Jazz": "free-jazz",
    "Free Improvisation": "free-jazz",
    "Fusion": "fusion",
    "Jazz-Funk": "fusion",
    "Jazz-Rock": "fusion",
    "Contemporary Jazz": "contemporary",
    "Smooth Jazz": "contemporary",
}

STYLE_DEFINED_ERAS = frozenset({"free-jazz", "fusion"})
STYLE_REACH_YEARS = 5


def distance_to(year: int, era: dict) -> int:
    return max(era["years"][0] - year, year - era["years"][1], 0)


def assign_era(year: int, styles: list[str], eras: list[dict]) -> str:
    first = min(eras, key=lambda e: e["years"][0])
    last = max(eras, key=lambda e: e["years"][1])
    if year < first["years"][0]:
        return first["id"]
    if year > last["years"][1]:
        return last["id"]
    containing = [e for e in eras if e["years"][0] <= year <= e["years"][1]]
    if not containing:
        return max((e for e in eras if e["years"][1] < year), key=lambda e: e["years"][1])["id"]
    ids = {e["id"] for e in containing}
    for style in styles:
        era = STYLE_ERA.get(style)
        if era in ids:
            return era
    by_id = {e["id"]: e for e in eras}
    for style in styles:
        era = by_id.get(STYLE_ERA.get(style, ""))
        if era and distance_to(year, era) <= STYLE_REACH_YEARS:
            return era["id"]
    neutral = [e for e in containing if e["id"] not in STYLE_DEFINED_ERAS] or containing
    return max(neutral, key=lambda e: e["years"][0])["id"]
