from __future__ import annotations

from datetime import datetime

import pandas as pd
import streamlit as st

from core.history import load_run_history
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("History — Recent Analysis Runs", page_icon="🕘")

render_hero(
    "Run history",
    "Review the most recent analyses, compare city settings, and verify that the app is keeping a real record of what was run.",
    kicker="Persistence",
)

runs = load_run_history(limit=25)
if not runs:
    st.info("No saved runs yet. Run the Model page once and the history will appear here automatically.")
    st.stop()

latest = runs[0]
top_cols = st.columns(4, gap="large")
with top_cols[0]:
    render_card("Latest city", latest.get("city_name") or latest.get("city") or "Unknown",)
with top_cols[1]:
    render_card("Recent runs", str(len(runs)))
with top_cols[2]:
    runtime = latest.get("runtime_seconds")
    render_card("Latest runtime", "n/a" if runtime is None else f"{float(runtime):.1f} s")
with top_cols[3]:
    render_card("Latest budget", "n/a" if latest.get("budget_usd") is None else f"${float(latest['budget_usd']):,.0f}")

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

table_rows = []
for item in runs:
    ts = item.get("timestamp_utc")
    try:
        ts_display = datetime.fromisoformat(ts.replace("Z", "+00:00")).strftime("%Y-%m-%d %H:%M UTC") if ts else "n/a"
    except Exception:
        ts_display = ts or "n/a"
    table_rows.append(
        {
            "Timestamp": ts_display,
            "City": item.get("city_name") or item.get("city") or "Unknown",
            "Boundary": "yes" if item.get("boundary_available") else "no",
            "Multiplier": item.get("planning_multiplier"),
            "Lambda2": item.get("lambda2_baseline"),
            "Lambda2 Opt": item.get("lambda2_opt"),
            "Actions": item.get("selected_action_count"),
            "Budget": item.get("budget_usd"),
            "Runtime (s)": item.get("runtime_seconds"),
        }
    )

st.dataframe(pd.DataFrame(table_rows), use_container_width=True, hide_index=True)

st.markdown("### Latest run details")
st.json(latest)
