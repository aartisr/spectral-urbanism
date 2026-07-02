from __future__ import annotations

from collections import defaultdict

import pandas as pd
import streamlit as st

from core.cities import list_city_profiles
from core.planning import load_cost_sources, load_unit_cost_catalog
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Procurement — Costs & Interpretation", page_icon="💸")

render_hero(
    "Procurement and cost interpretation",
    "This page explains how the app turns source-anchored cost data into planning scenarios. It is intentionally conservative: the numbers are useful for ranking and early budgeting, not for binding procurement.",
    kicker="Cost story",
)

top_cols = st.columns(4, gap="large")
with top_cols[0]:
    render_card("Interventions", str(len(load_unit_cost_catalog())))
with top_cols[1]:
    render_card("Source anchors", str(len(load_cost_sources())))
with top_cols[2]:
    render_card("Bundled cities", str(len([p for p in list_city_profiles() if p.key != "custom"])))
with top_cols[3]:
    render_card("Interpretation", "Order-of-magnitude")

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

st.markdown("### How to read the numbers")
st.markdown(
    """
- **Unit costs** are planning estimates for early-stage comparison.
- **City multipliers** adjust the catalog to reflect local delivery conditions.
- **Source anchors** show where the estimate came from, even when the source is a cost range or qualitative benchmark.
- **Budget plans** rank actions by benefit per dollar, not by cheapest line item alone.
"""
)

st.markdown("### Budget logic")
logic_cols = st.columns(2, gap="large")
with logic_cols[0]:
    render_card(
        "Best for",
        "Comparing mitigation mixes, sizing a pilot package, and explaining tradeoffs across streets, parcels, and public-space treatments.",
    )
with logic_cols[1]:
    render_card(
        "Not for",
        "Final bids, contract award, or a substitute for local procurement review. Those still need city-specific confirmation.",
    )

st.markdown("### Intervention catalog")
catalog = load_unit_cost_catalog()
rows = []
for item in catalog:
    rows.append(
        {
            "Intervention": item.name,
            "Category": item.category,
            "Unit": item.unit,
            "Unit cost (USD)": item.unit_cost_usd,
            "Source": item.source_id or "n/a",
            "Notes": item.notes,
        }
    )
st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.markdown("### Source anchors")
source_groups: dict[str, list[dict[str, object]]] = defaultdict(list)
for source in load_cost_sources():
    source_groups[str(source.get("category", "other"))].append(source)

for category, sources in source_groups.items():
    with st.expander(category.title(), expanded=False):
        for source in sources:
            estimated = source.get("estimatedCostUsd")
            cost_text = "No exact unit price in the source" if estimated is None else f"Anchor: ${estimated:,.0f}"
            render_card(
                source.get("name", "Unknown source"),
                f"{source.get('summary', '')} {cost_text}",
            )
            if source.get("sourceNote"):
                st.caption(source["sourceNote"])
            if source.get("evidenceUrl"):
                st.markdown(f"[Open source]({source['evidenceUrl']})")

st.markdown("### City multipliers")
st.markdown(
    "The multiplier is a transparent planning adjustment. It keeps the catalog comparable while acknowledging that not all cities have the same delivery cost, labor conditions, or maintenance burden."
)

city_rows = []
for profile in list_city_profiles():
    city_rows.append(
        {
            "City": profile.name,
            "Multiplier": profile.planning_cost_multiplier,
            "Boundary required": "yes" if profile.requires_uploaded_boundary else "no",
            "Preferred overlay": profile.preferred_overlay,
        }
    )
st.dataframe(pd.DataFrame(city_rows), use_container_width=True, hide_index=True)

st.info(
    "Use this page together with the Results page budget planner: the catalog tells you what the actions cost, while the planner tells you which actions best fit a given budget."
)
