from core.benchmark import (
    benchmark_city_profiles,
    benchmark_budget_options,
    benchmark_executive_summary,
    benchmark_report_lines,
    benchmark_manifest,
    benchmark_strategies,
    build_benchmark_suite,
    choose_best_value_row,
)


def _sample_recommendations():
    return [
        {
            "rank": 1,
            "latitude": 42.36,
            "longitude": -71.06,
            "pixel_count": 120,
            "priority": 0.82,
            "heat_intensity": 0.81,
            "cooling_access": 0.31,
            "ndvi": 0.22,
            "area_sq_m": 48000.0,
            "action_items": [
                {
                    "action_id": "street-tree-canopy",
                    "label": "Add street trees and canopy infill because vegetation is low here.",
                    "priority_multiplier": 1.3,
                    "category": "vegetation",
                },
                {
                    "action_id": "cool-pavement",
                    "label": "Use cool pavement on adjacent hardscape because local heat intensity is high.",
                    "priority_multiplier": 1.25,
                    "category": "surface",
                },
                {
                    "action_id": "shade-structure",
                    "label": "Install a shade structure near the hottest pedestrian corridor.",
                    "priority_multiplier": 1.15,
                    "category": "shade",
                },
            ],
        }
    ]


def test_strategy_benchmark_ranks_multiple_families():
    rows = benchmark_strategies(_sample_recommendations(), city="boston", budget_usd=500000.0)

    assert len(rows) >= 3
    assert rows[0]["strategy_key"] in {"balanced", "tree-first", "shade-first", "corridor-first", "surface-first"}
    assert any(row["strategy_key"] == "surface-first" for row in rows)
    assert any(row["strategy_key"] == "tree-first" for row in rows)


def test_city_benchmark_uses_city_multipliers():
    rows = benchmark_city_profiles(_sample_recommendations(), budget_usd=500000.0)

    assert len(rows) >= 3
    assert rows[0]["planning_multiplier"] >= 0.95
    assert any(row["city_key"] == "boston" for row in rows)
    assert any(row["city_key"] == "new-york-city" for row in rows)


def test_benchmark_suite_packages_city_and_strategy_ranking():
    suite = build_benchmark_suite(_sample_recommendations(), city="boston", budget_usd=500000.0)

    assert suite["strategy_rows"]
    assert suite["city_rows"]
    assert suite["best_strategy"] is not None
    assert suite["best_city"] is not None


def test_report_lines_and_best_value_helpers_are_populated():
    suite = build_benchmark_suite(_sample_recommendations(), city="boston", budget_usd=500000.0)
    report_lines = benchmark_report_lines(suite)
    best = choose_best_value_row(suite["strategy_rows"], 500000.0)

    assert report_lines["summary"]
    assert report_lines["strategy"]
    assert report_lines["city"]
    assert best is not None


def test_budget_options_and_city_subset_are_supported():
    tiers = benchmark_budget_options(500000.0)
    suite = build_benchmark_suite(_sample_recommendations(), city="boston", budget_usd=500000.0, city_keys=["boston", "chicago"])

    assert [tier["label"] for tier in tiers] == ["Lean", "Standard", "Bold", "Exhaustive"]
    assert suite["city_count"] == 2


def test_manifest_and_executive_summary_are_populated():
    suite = build_benchmark_suite(_sample_recommendations(), city="boston", budget_usd=500000.0, city_keys=["boston", "chicago"])
    manifest = benchmark_manifest(suite, budget_tier_label="Standard", selected_city_keys=["boston", "chicago"])
    summary = benchmark_executive_summary(suite, budget_tier_label="Standard")

    assert manifest["budget_tier_label"] == "Standard"
    assert manifest["selected_city_keys"] == ["boston", "chicago"]
    assert "benchmark" in summary.lower()
