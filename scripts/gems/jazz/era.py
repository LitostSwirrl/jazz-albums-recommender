STYLE_ERA = {
    "Dixieland": "early-jazz",
    "Ragtime": "early-jazz",
    "Swing": "swing",
    "Big Band": "swing",
    "Bop": "bebop",
    "Cool Jazz": "cool-jazz",
    "Hard Bop": "hard-bop",
    "Soul-Jazz": "hard-bop",
    "Free Jazz": "free-jazz",
    "Avant-garde Jazz": "free-jazz",
    "Free Improvisation": "free-jazz",
    "Fusion": "fusion",
    "Jazz-Funk": "fusion",
    "Jazz-Rock": "fusion",
}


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
    return max(containing, key=lambda e: e["years"][0])["id"]
