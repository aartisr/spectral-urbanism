from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def _repo_root() -> Path:
    return Path(__file__).resolve().parents[1]


def history_path() -> Path:
    return _repo_root() / "data" / "run_history.jsonl"


def _safe_float(value: Any) -> float | None:
    try:
        if value is None:
            return None
        return float(value)
    except Exception:
        return None


def append_run_history(payload: dict[str, Any]) -> Path:
    path = history_path()
    path.parent.mkdir(parents=True, exist_ok=True)

    entry = {
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "city": payload.get("city"),
        "city_name": payload.get("city_name"),
        "boundary_available": bool(payload.get("boundary_available")),
        "boundary_path": payload.get("boundary_path"),
        "planning_multiplier": _safe_float(payload.get("planning_multiplier")),
        "lambda2_baseline": _safe_float(payload.get("lambda2_baseline")),
        "lambda2_opt": _safe_float(payload.get("lambda2_opt")),
        "phi_baseline": _safe_float(payload.get("phi_baseline")),
        "phi_opt": _safe_float(payload.get("phi_opt")),
        "reliability_baseline": _safe_float(payload.get("reliability_baseline")),
        "reliability_opt": _safe_float(payload.get("reliability_opt")),
        "recommendation_count": int(payload.get("recommendation_count") or 0),
        "budget_usd": _safe_float(payload.get("budget_usd")),
        "selected_action_count": int(payload.get("selected_action_count") or 0),
        "estimated_total_cost_usd": _safe_float(payload.get("estimated_total_cost_usd")),
        "runtime_seconds": _safe_float(payload.get("runtime_seconds")),
        "outputs": payload.get("outputs", {}),
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")
    return path


def load_run_history(limit: int = 25) -> list[dict[str, Any]]:
    path = history_path()
    if not path.exists():
        return []

    entries: list[dict[str, Any]] = []
    try:
        with path.open(encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line:
                    continue
                try:
                    item = json.loads(line)
                except Exception:
                    continue
                if isinstance(item, dict):
                    entries.append(item)
    except Exception:
        return []
    return entries[-limit:][::-1]
