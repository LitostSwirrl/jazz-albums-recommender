import json
from pathlib import Path

from scripts.gems.jazz.era import assign_era

ERAS = json.loads(
    (Path(__file__).resolve().parents[4] / "src/sites/jazz/data/eras.json").read_text(encoding="utf-8")
)


def test_single_range():
    assert assign_era(1975, [], ERAS) == "fusion"


def test_overlap_resolved_by_style():
    assert assign_era(1958, ["Free Jazz"], ERAS) == "free-jazz"
    assert assign_era(1958, ["Hard Bop"], ERAS) == "hard-bop"


def test_overlap_without_style_takes_latest_start():
    assert assign_era(1958, [], ERAS) == "free-jazz"


def test_style_outside_year_range_is_ignored():
    assert assign_era(1975, ["Bop"], ERAS) == "fusion"


def test_after_last_range_is_last_era():
    assert assign_era(2026, [], ERAS) == "contemporary"


def test_before_first_range_is_first_era():
    assert assign_era(1895, [], ERAS) == "early-jazz"


def test_every_result_is_a_known_id():
    ids = {e["id"] for e in ERAS}
    for year in range(1890, 2031):
        assert assign_era(year, [], ERAS) in ids
