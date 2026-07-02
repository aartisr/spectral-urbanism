from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np


@dataclass(frozen=True)
class UnitCost:
    id: str
    name: str
    category: str
    unit: str
    unit_cost_usd: float
    source_id: str | None = None
    source_url: str | None = None
    notes: str = ""


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _load_json(path: Path) -> Any:
    if not path.exists():
        return None
    with path.open() as f:
        return json.load(f)


def load_cost_sources() -> list[dict[str, object]]:
    payload = _load_json(_repo_root() / "data" / "cost_sources.json")
    if not isinstance(payload, dict):
        return []
    return [item for item in payload.get("sources", []) if isinstance(item, dict)]


def city_planning_multiplier(city: str | None) -> float:
    try:
        from .cities import city_planning_multiplier as _city_planning_multiplier

        return float(_city_planning_multiplier(city))
    except Exception:
        return 1.0


def load_unit_cost_catalog() -> list[UnitCost]:
    payload = _load_json(_repo_root() / "data" / "intervention_unit_costs.json")
    if not isinstance(payload, dict):
        return []
    catalog: list[UnitCost] = []
    for item in payload.get("interventions", []):
        if not isinstance(item, dict):
            continue
        try:
            catalog.append(
                UnitCost(
                    id=str(item["id"]),
                    name=str(item["name"]),
                    category=str(item.get("category", "general")),
                    unit=str(item["unit"]),
                    unit_cost_usd=float(item["unitCostUsd"]),
                    source_id=str(item.get("sourceId")) if item.get("sourceId") is not None else None,
                    source_url=str(item.get("sourceUrl")) if item.get("sourceUrl") is not None else None,
                    notes=str(item.get("notes", "")),
                )
            )
        except Exception:
            continue
    return catalog


def _recommendation_area_sq_m(recommendation: dict[str, object]) -> float:
    if recommendation.get("area_sq_m") is not None:
        try:
            return max(float(recommendation["area_sq_m"]), 0.0)
        except Exception:
            pass
    pixel_count = float(recommendation.get("pixel_count") or 0.0)
    return max(pixel_count * 400.0, 0.0)


def _priority_weight(recommendation: dict[str, object]) -> float:
    priority = float(recommendation.get("priority") or 0.0)
    heat = float(recommendation.get("heat_intensity") or 0.0)
    access = float(recommendation.get("cooling_access") or 0.0)
    ndvi = recommendation.get("ndvi")
    ndvi_value = float(ndvi) if ndvi is not None else 0.5
    return (0.45 * priority) + (0.25 * heat) + (0.20 * (1.0 - access)) + (0.10 * (1.0 - ndvi_value))


def _estimated_quantity(recommendation: dict[str, object], intervention_id: str, unit: str) -> float:
    area_sq_m = _recommendation_area_sq_m(recommendation)
    area_sq_ft = area_sq_m * 10.7639
    area_acres = area_sq_m / 4046.8564224 if area_sq_m > 0 else 0.0
    if intervention_id == "street-tree-canopy":
        return max(1.0, round(max(area_acres * 16.0, 1.0), 0))
    if intervention_id == "planting-strip":
        return max(25.0, round(max(area_sq_ft / 12.0, 25.0), 0))
    if intervention_id == "cool-roof":
        return max(500.0, round(max(area_sq_ft * 0.30, 500.0), 0))
    if intervention_id == "cool-pavement":
        return max(500.0, round(max(area_sq_ft * 0.35, 500.0), 0))
    if intervention_id == "shade-structure":
        return max(100.0, round(max(area_sq_ft * 0.10, 100.0), 0))
    if intervention_id == "pocket-park":
        return max(1000.0, round(max(area_sq_ft * 0.20, 1000.0), 0))
    return max(1.0, round(area_sq_m, 0))


def _catalog_by_id() -> dict[str, UnitCost]:
    return {item.id: item for item in load_unit_cost_catalog()}


def recommended_action_candidates(recommendation: dict[str, object]) -> list[dict[str, object]]:
    area_sq_m = _recommendation_area_sq_m(recommendation)
    candidates: list[dict[str, object]] = []
    action_items = recommendation.get("action_items")
    if not isinstance(action_items, list):
        return candidates

    catalog = _catalog_by_id()
    for action in action_items:
        if not isinstance(action, dict):
            continue
        action_id = str(action.get("action_id") or "")
        catalog_entry = catalog.get(action_id)
        if catalog_entry is None:
            continue
        quantity = action.get("target_quantity")
        if quantity is None:
            quantity = _estimated_quantity(recommendation, action_id, catalog_entry.unit)
        try:
            quantity_value = max(float(quantity), 0.0)
        except Exception:
            quantity_value = _estimated_quantity(recommendation, action_id, catalog_entry.unit)
        total_cost = quantity_value * catalog_entry.unit_cost_usd
        if total_cost <= 0:
            continue
        priority_weight = _priority_weight(recommendation)
        action_multiplier = float(action.get("priority_multiplier") or 1.0)
        benefit = max(priority_weight * action_multiplier, 0.0)
        candidates.append(
            {
                "recommendation_rank": recommendation.get("rank"),
                "recommendation_latitude": recommendation.get("latitude"),
                "recommendation_longitude": recommendation.get("longitude"),
                "recommendation_area_sq_m": area_sq_m,
                "action_id": action_id,
                "action_name": action.get("label") or catalog_entry.name,
                "action_category": catalog_entry.category,
                "unit": catalog_entry.unit,
                "quantity": quantity_value,
                "unit_cost_usd": catalog_entry.unit_cost_usd,
                "estimated_total_cost_usd": total_cost,
                "benefit_score": benefit,
                "benefit_per_dollar": benefit / total_cost,
                "source_id": catalog_entry.source_id,
                "source_url": catalog_entry.source_url,
                "notes": catalog_entry.notes or str(action.get("notes", "")),
            }
        )
    candidates.sort(key=lambda item: (item["benefit_per_dollar"], item["benefit_score"]), reverse=True)
    return candidates


def build_budget_plan(
    recommendations: list[dict[str, object]],
    budget_usd: float,
    *,
    city: str | None = None,
    max_actions: int = 12,
) -> dict[str, object]:
    remaining = float(budget_usd)
    plan: list[dict[str, object]] = []
    all_candidates: list[dict[str, object]] = []
    multiplier = city_planning_multiplier(city)
    for rec in recommendations:
        rec_candidates = recommended_action_candidates(rec)
        for candidate in rec_candidates:
            candidate["city_cost_multiplier"] = multiplier
            candidate["adjusted_unit_cost_usd"] = float(candidate["unit_cost_usd"]) * multiplier
            candidate["adjusted_estimated_total_cost_usd"] = float(candidate["estimated_total_cost_usd"]) * multiplier
            candidate["benefit_per_dollar"] = candidate["benefit_score"] / max(candidate["adjusted_estimated_total_cost_usd"], 1e-9)
        all_candidates.extend(rec_candidates)

    all_candidates.sort(key=lambda item: (item["benefit_per_dollar"], item["benefit_score"]), reverse=True)

    covered_recommendations: set[object] = set()
    for candidate in all_candidates:
        if len(plan) >= max_actions:
            break
        rec_rank = candidate.get("recommendation_rank")
        if rec_rank in covered_recommendations:
            continue
        adjusted_total = float(candidate["adjusted_estimated_total_cost_usd"])
        if adjusted_total > remaining:
            continue
        plan.append(candidate)
        remaining -= adjusted_total
        covered_recommendations.add(rec_rank)

    total_cost = sum(float(item["adjusted_estimated_total_cost_usd"]) for item in plan)
    total_benefit = sum(float(item["benefit_score"]) for item in plan)
    return {
        "budget_usd": float(budget_usd),
        "city": city,
        "city_cost_multiplier": multiplier,
        "selected_actions": plan,
        "selected_action_count": len(plan),
        "estimated_total_cost_usd": total_cost,
        "remaining_budget_usd": remaining,
        "estimated_total_benefit": total_benefit,
        "coverage_recommendations": sorted({item.get("recommendation_rank") for item in plan if item.get("recommendation_rank") is not None}),
        "unit_cost_catalog": [
            {
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "unit": item.unit,
                "unitCostUsd": item.unit_cost_usd,
                "sourceId": item.source_id,
                "sourceUrl": item.source_url,
                "notes": item.notes,
            }
            for item in load_unit_cost_catalog()
        ],
        "cost_sources": load_cost_sources(),
    }


def exhaustive_cost_estimate(
    recommendations: list[dict[str, object]],
    *,
    city: str | None = None,
    max_actions_per_recommendation: int = 5,
) -> dict[str, object]:
    candidates: list[dict[str, object]] = []
    multiplier = city_planning_multiplier(city)
    for rec in recommendations:
        rec_candidates = recommended_action_candidates(rec)[:max_actions_per_recommendation]
        for candidate in rec_candidates:
            candidate["city_cost_multiplier"] = multiplier
            candidate["adjusted_unit_cost_usd"] = float(candidate["unit_cost_usd"]) * multiplier
            candidate["adjusted_estimated_total_cost_usd"] = float(candidate["estimated_total_cost_usd"]) * multiplier
        candidates.extend(rec_candidates)
    total_cost = sum(float(item["adjusted_estimated_total_cost_usd"]) for item in candidates)
    return {
        "selected_actions": candidates,
        "selected_action_count": len(candidates),
        "estimated_total_cost_usd": total_cost,
        "city": city,
        "city_cost_multiplier": multiplier,
        "recommendation_count": len(recommendations),
        "unit_cost_catalog": [
            {
                "id": item.id,
                "name": item.name,
                "category": item.category,
                "unit": item.unit,
                "unitCostUsd": item.unit_cost_usd,
                "sourceId": item.source_id,
                "sourceUrl": item.source_url,
                "notes": item.notes,
            }
            for item in load_unit_cost_catalog()
        ],
        "cost_sources": load_cost_sources(),
    }


def format_currency(value: float | int | None) -> str:
    if value is None:
        return "n/a"
    return f"${float(value):,.0f}"
