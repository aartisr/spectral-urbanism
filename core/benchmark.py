from __future__ import annotations

import json
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .cities import list_city_profiles
from .planning import build_budget_plan, exhaustive_cost_estimate


_STRATEGY_LIBRARY: dict[str, dict[str, object]] = {
    "balanced": {
        "label": "Balanced portfolio",
        "description": "Keeps all source-anchored action types in play and lets the planner pick the best marginal value.",
        "boosted_action_ids": {},
        "allowed_categories": None,
    },
    "tree-first": {
        "label": "Tree-first canopy",
        "description": "Prioritizes street trees, planting strips, and pocket parks where shade continuity matters most.",
        "boosted_action_ids": {
            "street-tree-canopy": 1.35,
            "planting-strip": 1.25,
            "pocket-park": 1.20,
            "shade-structure": 1.05,
        },
        "allowed_categories": {"vegetation", "open_space", "shade"},
    },
    "surface-first": {
        "label": "Surface-first retrofit",
        "description": "Prioritizes cool roofs and cool pavement where fast reflective cooling is the main lever.",
        "boosted_action_ids": {
            "cool-roof": 1.35,
            "cool-pavement": 1.30,
        },
        "allowed_categories": {"surface"},
    },
    "shade-first": {
        "label": "Shade-first access",
        "description": "Centers shade structures and tree cover for bus stops, sidewalks, and public gathering space.",
        "boosted_action_ids": {
            "shade-structure": 1.40,
            "street-tree-canopy": 1.15,
            "planting-strip": 1.10,
        },
        "allowed_categories": {"shade", "vegetation"},
    },
    "corridor-first": {
        "label": "Corridor stitch-up",
        "description": "Focuses on connected cooling corridors that link bottlenecks to stronger green anchors.",
        "boosted_action_ids": {
            "street-tree-canopy": 1.30,
            "planting-strip": 1.35,
            "shade-structure": 1.20,
            "pocket-park": 1.10,
        },
        "allowed_categories": {"vegetation", "shade", "open_space"},
    },
}


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def load_latest_planning_payload(path: str | Path = "mitigation_recommendations.json") -> dict[str, Any]:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = (_repo_root() / candidate).resolve()
    if not candidate.exists():
        return {}
    try:
        with candidate.open(encoding="utf-8") as f:
            payload = json.load(f)
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


def _strategy_definitions() -> list[dict[str, object]]:
    return [{**{"key": key}, **value} for key, value in _STRATEGY_LIBRARY.items()]


def _transform_recommendations_for_strategy(
    recommendations: list[dict[str, object]],
    strategy_key: str,
) -> list[dict[str, object]]:
    definition = _STRATEGY_LIBRARY.get(strategy_key, _STRATEGY_LIBRARY["balanced"])
    boosted_action_ids = definition.get("boosted_action_ids") or {}
    allowed_categories = definition.get("allowed_categories")

    transformed: list[dict[str, object]] = []
    for rec in recommendations:
        actions = rec.get("action_items")
        if not isinstance(actions, list):
            continue
        filtered_actions: list[dict[str, object]] = []
        for action in actions:
            if not isinstance(action, dict):
                continue
            action_id = str(action.get("action_id") or "")
            category = str(action.get("category") or "")
            if allowed_categories is not None and category not in allowed_categories and action_id not in boosted_action_ids:
                continue
            cloned_action = deepcopy(action)
            boost = float(boosted_action_ids.get(action_id, 1.0))
            current_multiplier = float(cloned_action.get("priority_multiplier") or 1.0)
            cloned_action["priority_multiplier"] = current_multiplier * boost
            filtered_actions.append(cloned_action)
        if not filtered_actions:
            continue
        cloned_rec = deepcopy(rec)
        cloned_rec["action_items"] = filtered_actions
        transformed.append(cloned_rec)
    return transformed


def benchmark_strategies(
    recommendations: list[dict[str, object]],
    *,
    city: str | None = None,
    budget_usd: float | None = None,
) -> list[dict[str, object]]:
    if budget_usd is None:
        budget_usd = max(25000.0, float(len(recommendations)) * 50000.0)

    rows: list[dict[str, object]] = []
    for definition in _strategy_definitions():
        strategy_key = str(definition["key"])
        transformed = _transform_recommendations_for_strategy(recommendations, strategy_key)
        budget_plan = build_budget_plan(transformed, budget_usd, city=city)
        exhaustive_plan = exhaustive_cost_estimate(transformed, city=city)
        rows.append(
            {
                "strategy_key": strategy_key,
                "strategy_label": definition["label"],
                "description": definition["description"],
                "recommendation_count": len(transformed),
                "selected_action_count": budget_plan["selected_action_count"],
                "estimated_total_cost_usd": budget_plan["estimated_total_cost_usd"],
                "remaining_budget_usd": budget_plan["remaining_budget_usd"],
                "estimated_total_benefit": budget_plan["estimated_total_benefit"],
                "benefit_per_dollar": (
                    budget_plan["estimated_total_benefit"] / budget_plan["estimated_total_cost_usd"]
                    if budget_plan["estimated_total_cost_usd"]
                    else 0.0
                ),
                "coverage_label": ", ".join(str(item) for item in budget_plan["coverage_recommendations"]) or "none",
                "exhaustive_estimated_cost_usd": exhaustive_plan["estimated_total_cost_usd"],
                "coverage_recommendations": budget_plan["coverage_recommendations"],
            }
        )
    rows.sort(key=lambda item: (item["benefit_per_dollar"], item["estimated_total_benefit"]), reverse=True)
    return rows


def benchmark_city_profiles(
    recommendations: list[dict[str, object]],
    *,
    city_keys: list[str] | None = None,
    budget_usd: float | None = None,
) -> list[dict[str, object]]:
    if budget_usd is None:
        budget_usd = max(25000.0, float(len(recommendations)) * 50000.0)

    wanted = set(city_keys or [])
    rows: list[dict[str, object]] = []
    for profile in list_city_profiles():
        if profile.key == "custom":
            continue
        if wanted and profile.key not in wanted:
            continue
        budget_plan = build_budget_plan(recommendations, budget_usd, city=profile.key)
        exhaustive_plan = exhaustive_cost_estimate(recommendations, city=profile.key)
        rows.append(
            {
                "city_key": profile.key,
                "city_name": profile.name,
                "planning_multiplier": profile.planning_cost_multiplier,
                "preferred_overlay": profile.preferred_overlay,
                "selected_action_count": budget_plan["selected_action_count"],
                "estimated_total_cost_usd": budget_plan["estimated_total_cost_usd"],
                "remaining_budget_usd": budget_plan["remaining_budget_usd"],
                "estimated_total_benefit": budget_plan["estimated_total_benefit"],
                "benefit_per_dollar": (
                    budget_plan["estimated_total_benefit"] / budget_plan["estimated_total_cost_usd"]
                    if budget_plan["estimated_total_cost_usd"]
                    else 0.0
                ),
                "exhaustive_estimated_cost_usd": exhaustive_plan["estimated_total_cost_usd"],
                "intro_blurb": profile.intro_blurb,
                "focus_hint": profile.focus_hint,
            }
        )
    rows.sort(key=lambda item: (item["benefit_per_dollar"], item["estimated_total_benefit"]), reverse=True)
    return rows


def build_benchmark_suite(
    recommendations: list[dict[str, object]],
    *,
    city: str | None = None,
    budget_usd: float | None = None,
    city_keys: list[str] | None = None,
) -> dict[str, object]:
    if budget_usd is None:
        budget_usd = max(25000.0, float(len(recommendations)) * 50000.0)

    strategy_rows = benchmark_strategies(recommendations, city=city, budget_usd=budget_usd)
    city_rows = benchmark_city_profiles(recommendations, city_keys=city_keys, budget_usd=budget_usd)
    return {
        "city": city,
        "budget_usd": float(budget_usd),
        "strategy_rows": strategy_rows,
        "city_rows": city_rows,
        "best_strategy": strategy_rows[0] if strategy_rows else None,
        "best_city": city_rows[0] if city_rows else None,
        "strategy_count": len(strategy_rows),
        "city_count": len(city_rows),
    }


def benchmark_budget_options(base_budget_usd: float) -> list[dict[str, object]]:
    base_budget_usd = float(base_budget_usd)
    tiers = [
        ("Lean", 0.5),
        ("Standard", 1.0),
        ("Bold", 1.5),
        ("Exhaustive", 2.5),
    ]
    return [
        {
            "label": label,
            "multiplier": multiplier,
            "budget_usd": base_budget_usd * multiplier,
        }
        for label, multiplier in tiers
    ]


def choose_best_value_row(rows: list[dict[str, object]], budget_usd: float | None = None) -> dict[str, object] | None:
    if not rows:
        return None
    eligible = []
    for row in rows:
        cost = float(row.get("estimated_total_cost_usd") or 0.0)
        if budget_usd is None or cost <= budget_usd:
            eligible.append(row)
    if not eligible:
        eligible = rows
    return max(
        eligible,
        key=lambda item: (
            float(item.get("benefit_per_dollar") or 0.0),
            float(item.get("estimated_total_benefit") or 0.0),
            -float(item.get("estimated_total_cost_usd") or 0.0),
        ),
    )


def benchmark_report_lines(benchmark: dict[str, object]) -> dict[str, list[str]]:
    strategy_rows = benchmark.get("strategy_rows", [])
    city_rows = benchmark.get("city_rows", [])
    budget_usd = float(benchmark.get("budget_usd") or 0.0)
    best_strategy = benchmark.get("best_strategy") or choose_best_value_row(strategy_rows, budget_usd)
    best_city = benchmark.get("best_city") or choose_best_value_row(city_rows, budget_usd)

    strategy_lines = [
        f"{idx + 1}. {row.get('strategy_label')} | benefit/$ {float(row.get('benefit_per_dollar') or 0.0):.6f} | cost ${float(row.get('estimated_total_cost_usd') or 0.0):,.0f} | actions {int(row.get('selected_action_count') or 0)}"
        for idx, row in enumerate(strategy_rows[:8])
    ]
    city_lines = [
        f"{idx + 1}. {row.get('city_name')} | multiplier {float(row.get('planning_multiplier') or 1.0):.2f} | benefit/$ {float(row.get('benefit_per_dollar') or 0.0):.6f} | cost ${float(row.get('estimated_total_cost_usd') or 0.0):,.0f}"
        for idx, row in enumerate(city_rows[:8])
    ]
    summary_lines = [
        f"Budget modeled: ${budget_usd:,.0f}",
        f"Strategies compared: {len(strategy_rows)}",
        f"Cities compared: {len(city_rows)}",
        f"Best strategy: {best_strategy.get('strategy_label') if best_strategy else 'n/a'}",
        f"Best city: {best_city.get('city_name') if best_city else 'n/a'}",
    ]
    return {
        "summary": summary_lines,
        "strategy": strategy_lines or ["No strategy rows available."],
        "city": city_lines or ["No city rows available."],
    }


def benchmark_executive_summary(benchmark: dict[str, object], *, budget_tier_label: str | None = None) -> str:
    best_strategy = benchmark.get("best_strategy") or {}
    best_city = benchmark.get("best_city") or {}
    budget_usd = float(benchmark.get("budget_usd") or 0.0)
    strategy_name = best_strategy.get("strategy_label") or "the leading strategy"
    city_name = best_city.get("city_name") or "the leading bundled city"
    tier_text = f" under the {budget_tier_label.lower()} budget tier" if budget_tier_label else ""
    return (
        f"This benchmark compares {benchmark.get('strategy_count', 0)} mitigation strategies across "
        f"{benchmark.get('city_count', 0)} bundled cities{tier_text}. "
        f"At a modeled budget of ${budget_usd:,.0f}, the strongest strategy is {strategy_name}, "
        f"and the strongest bundled city profile is {city_name}. "
        "Use the charts to balance modeled benefit, cost, and intervention count before moving into planning."
    )


def benchmark_manifest(
    benchmark: dict[str, object],
    *,
    budget_tier_label: str | None = None,
    selected_city_keys: list[str] | None = None,
) -> dict[str, object]:
    best_strategy = benchmark.get("best_strategy") or {}
    best_city = benchmark.get("best_city") or {}
    city_rows = benchmark.get("city_rows", [])
    return {
        "generated_utc": datetime.now(timezone.utc).isoformat(),
        "report_title": "Spectral Urbanism Benchmark Report",
        "budget_usd": float(benchmark.get("budget_usd") or 0.0),
        "budget_tier_label": budget_tier_label,
        "strategy_count": int(benchmark.get("strategy_count") or 0),
        "city_count": int(benchmark.get("city_count") or 0),
        "selected_city_keys": selected_city_keys or [str(row.get("city_key")) for row in city_rows if row.get("city_key") is not None],
        "best_strategy": {
            "strategy_key": best_strategy.get("strategy_key"),
            "strategy_label": best_strategy.get("strategy_label"),
            "benefit_per_dollar": best_strategy.get("benefit_per_dollar"),
            "estimated_total_cost_usd": best_strategy.get("estimated_total_cost_usd"),
        },
        "best_city": {
            "city_key": best_city.get("city_key"),
            "city_name": best_city.get("city_name"),
            "planning_multiplier": best_city.get("planning_multiplier"),
            "benefit_per_dollar": best_city.get("benefit_per_dollar"),
            "estimated_total_cost_usd": best_city.get("estimated_total_cost_usd"),
        },
        "notes": [
            "Source-anchored estimates are for scenario ranking and early budgeting, not final procurement bids.",
            "The benchmark compares the latest recommendation payload against strategy families and bundled city profiles.",
        ],
    }
