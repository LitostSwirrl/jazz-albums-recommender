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


def test_overlap_without_style_takes_latest_start_among_non_style_eras():
    assert assign_era(1958, [], ERAS) == "hard-bop"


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


def test_nearby_style_era_wins_when_no_style_era_contains_the_year():
    assert assign_era(1959, ["Bop"], ERAS) == "bebop"


def test_no_style_in_1959_is_hard_bop_not_free_jazz():
    assert assign_era(1959, [], ERAS) == "hard-bop"


def test_style_defined_eras_keep_their_styles():
    assert assign_era(1965, ["Free Jazz"], ERAS) == "free-jazz"
    assert assign_era(1975, ["Fusion"], ERAS) == "fusion"


def test_year_only_contained_by_fusion_is_fusion_without_a_style():
    assert assign_era(1975, [], ERAS) == "fusion"


def test_after_last_range_with_a_style_is_still_last_era():
    assert assign_era(2030, [], ERAS) == "contemporary"
    assert assign_era(2030, ["Hard Bop"], ERAS) == "contemporary"


def test_post_bop_and_modal_map_to_hard_bop():
    assert assign_era(1962, ["Post Bop"], ERAS) == "hard-bop"
    assert assign_era(1964, ["Modal"], ERAS) == "hard-bop"


def test_contemporary_styles_map_to_contemporary():
    assert assign_era(1990, ["Contemporary Jazz"], ERAS) == "contemporary"
    assert assign_era(1985, ["Smooth Jazz"], ERAS) == "contemporary"


def test_style_era_more_than_five_years_away_is_ignored():
    assert assign_era(1962, ["Bop"], ERAS) == "hard-bop"
    assert assign_era(1990, ["Hard Bop"], ERAS) == "contemporary"


def test_five_years_is_within_reach():
    assert assign_era(1960, ["Bop"], ERAS) == "bebop"
    assert assign_era(1961, ["Bop"], ERAS) == "hard-bop"
