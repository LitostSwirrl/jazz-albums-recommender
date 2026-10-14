from dataclasses import dataclass
from pathlib import Path

from scripts.recs import common

GEMS = Path(__file__).resolve().parent

FUNK_STYLES = (
    "Funk",
    "Afrobeat",
    "Soul-Jazz",
    "Jazz-Funk",
    "Boogaloo",
    "Samba Soul",
    "Bayou Funk",
    "P.Funk",
)
FUNK_LABELS = (
    "Numero Group",
    "Now-Again Records",
    "Analog Africa",
    "Soundway",
    "Strut",
    "Jazzman",
    "Tramp Records",
    "Mr Bongo",
    "BBE",
    "Be With Records",
    "Luv N' Haight",
    "Soul Jazz Records",
    "Far Out Recordings",
    "Light In The Attic",
    "Habibi Funk",
    "Vampi Soul",
)
FUNK_FAMILY = frozenset(FUNK_STYLES) | {"Boogie"}
JAZZ_STYLES = (
    "Hard Bop",
    "Post Bop",
    "Modal",
    "Free Jazz",
    "Avant-garde Jazz",
    "Soul-Jazz",
    "Cool Jazz",
    "Bop",
    "Fusion",
    "Contemporary Jazz",
    "Latin Jazz",
    "Free Improvisation",
    "Big Band",
)
JAZZ_LABELS = (
    "Strata-East",
    "Black Jazz Records",
    "Tribe",
    "India Navigation",
    "Three Blind Mice",
    "MPS Records",
    "Muse Records",
    "Enja Records",
    "BYG Records",
    "SteepleChase",
    "Blue Note",
    "Prestige",
    "Riverside Records",
    "Impulse!",
    "ECM Records",
    "Criss Cross Jazz",
)
JAZZ_REISSUE_LABELS = ("BBE", "Mr Bongo", "Wewantsounds", "Jazz Is Dead", "Strut")


@dataclass(frozen=True)
class Site:
    id: str
    catalog: Path
    cache: Path
    styles: tuple[str, ...]
    labels: tuple[str, ...]
    genre: str | None
    leads: Path | None
    family: frozenset[str]
    fixed_cutoff: int | None
    out: Path


SITES = {
    "funk": Site(
        "funk",
        common.ROOT / "src" / "sites" / "funk" / "data" / "albums.json",
        GEMS / "cache",
        FUNK_STYLES,
        FUNK_LABELS,
        None,
        None,
        FUNK_FAMILY,
        None,
        GEMS / "out",
    ),
    "jazz": Site(
        "jazz",
        common.ROOT / "src" / "sites" / "jazz" / "data" / "albums.json",
        GEMS / "cache" / "jazz",
        JAZZ_STYLES,
        JAZZ_LABELS + JAZZ_REISSUE_LABELS,
        "Jazz",
        GEMS / "cache" / "jazz" / "leads.json",
        frozenset(JAZZ_STYLES),
        1000,
        GEMS / "out" / "jazz",
    ),
}
