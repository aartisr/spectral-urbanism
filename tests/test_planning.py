from core.planning import build_budget_plan, exhaustive_cost_estimate, load_unit_cost_catalog
from core.cities import city_planning_multiplier


def _sample_recommendation():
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
                },
                {
                    "action_id": "cool-pavement",
                    "label": "Use cool pavement on adjacent hardscape because local heat intensity is high.",
                    "priority_multiplier": 1.25,
                },
            ],
        }
    ]


def test_unit_cost_catalog_is_loaded():
    catalog = load_unit_cost_catalog()
    assert catalog
    assert any(item.id == "street-tree-canopy" for item in catalog)


def test_budget_plan_selects_actions_within_budget():
    recommendations = _sample_recommendation()
    plan = build_budget_plan(recommendations, 500000.0)

    assert plan["selected_action_count"] >= 1
    assert plan["estimated_total_cost_usd"] <= 500000.0
    assert plan["selected_actions"]
    assert plan["unit_cost_catalog"]


def test_exhaustive_estimate_is_not_smaller_than_selected_plan():
    recommendations = _sample_recommendation()
    plan = build_budget_plan(recommendations, 500000.0)
    exhaustive = exhaustive_cost_estimate(recommendations)

    assert exhaustive["estimated_total_cost_usd"] >= plan["estimated_total_cost_usd"]


def test_city_multiplier_varies_by_profile():
    assert city_planning_multiplier("boston") == 1.0
    assert city_planning_multiplier("new-york-city") > city_planning_multiplier("boston")
