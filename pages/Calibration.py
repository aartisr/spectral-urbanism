from __future__ import annotations

import pandas as pd
import streamlit as st

from core.cities import list_city_profiles
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Calibration — City Defaults", page_icon="🧭")

render_hero(
    "City calibration",
    "Review the built-in city defaults that drive map centers, zoom levels, legends, overlays, and planning multipliers. This makes the app's assumptions visible instead of hidden.",
    kicker="Default settings",
)

profiles = list_city_profiles()
top_cols = st.columns(4, gap="large")
with top_cols[0]:
    render_card("Bundled cities", str(len([p for p in profiles if p.key != "custom"])))
with top_cols[1]:
    render_card("Custom mode", "Available")
with top_cols[2]:
    render_card("Boundary uploads", "Enabled")
with top_cols[3]:
    render_card("Calibration focus", "Map defaults + cost multiplier")

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

rows = []
for profile in profiles:
    rows.append(
        {
            "City": profile.name,
            "Key": profile.key,
            "Boundary required": "yes" if profile.requires_uploaded_boundary else "no",
            "Planning multiplier": profile.planning_cost_multiplier,
            "Default zoom": profile.map_zoom,
            "Map center": f"{profile.map_center_lat:.4f}, {profile.map_center_lon:.4f}",
            "Preferred overlay": profile.preferred_overlay,
            "Legend palette": " / ".join(profile.legend_colors),
            "Intro blurb": profile.intro_blurb,
        }
    )

st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

st.markdown("### How calibration is used")
st.markdown(
    """
- The **map center** and **zoom** set the initial view.
- The **preferred overlay** is selected by default on the Results page.
- The **planning multiplier** adjusts cost scenarios transparently.
- The **boundary requirement** tells the Data page whether upload is needed.
"""
)

st.markdown("### Calibration notes")
for profile in profiles:
    with st.expander(profile.name, expanded=False):
        st.markdown(f"**Key:** `{profile.key}`")
        st.markdown(f"**Planning multiplier:** `{profile.planning_cost_multiplier:.2f}`")
        st.markdown(f"**Default zoom:** `{profile.map_zoom}`")
        st.markdown(f"**Boundary required:** `{'yes' if profile.requires_uploaded_boundary else 'no'}`")
        if profile.demo_notes:
            st.caption(profile.demo_notes)
        if profile.planning_notes:
            st.caption(profile.planning_notes)
        if profile.focus_hint:
            st.info(profile.focus_hint)
