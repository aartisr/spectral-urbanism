import streamlit as st

from core.history import load_run_history
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Spectral Urbanism Demo", page_icon="🌡️")

render_hero(
    "Spectral Urbanism",
    "An interactive atlas for reading urban heat as a connected system, not just a hot surface. Explore city-scale thermal structure, Cheeger bottlenecks, cooling access, and mitigation planning in one coherent workflow.",
    kicker="Urban Heat Intelligence",
)

headline_cols = st.columns([1.15, 0.85], gap="large")
with headline_cols[0]:
    st.markdown("### What this does")
    st.markdown(
        """
- Reads heat as a network rather than a single raster.
- Highlights where cooling corridors pinch or break.
- Turns the analysis into planning-ready recommendations and exports.
"""
    )
with headline_cols[1]:
    render_card(
        "Start here",
        "Use the sidebar to move from Data to Model to Results, then finish in Export once the workflow is complete.",
    )

st.markdown("### Workflow")
start_cols = st.columns(3, gap="large")
with start_cols[0]:
    render_card(
        "1. Load a city",
        "Choose a bundled city or upload your own boundary so the same analysis framework can work anywhere.",
    )
with start_cols[1]:
    render_card(
        "2. Model the network",
        "Convert rasters into a weighted graph, then run spectral analysis, bottleneck detection, and cooling-access scoring.",
    )
with start_cols[2]:
    render_card(
        "3. Plan mitigation",
        "Review recommendations, budget scenarios, and source-anchored cost estimates before exporting a report.",
    )

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

info_cols = st.columns([1.2, 1])
with info_cols[0]:
    st.markdown("#### What this app demonstrates")
    st.markdown(
        """
- **Cooling corridors** that connect people, parks, shade, and water.
- **Spectral metrics** such as the bottleneck cut and the connectivity gap.
- **Planning intelligence** that turns technical analysis into actionable next steps.
"""
    )
with info_cols[1]:
    st.markdown("#### Where to go next")
    st.page_link("pages/Data.py", label="Upload data or choose a city", icon="➡️")
    st.page_link("pages/Calibration.py", label="Review city calibration", icon="🧭")
    st.page_link("pages/Procurement.py", label="Review procurement costs", icon="💸")
    st.page_link("pages/Model.py", label="Run the spectral analysis", icon="➡️")
    st.page_link("pages/Results.py", label="Inspect maps and mitigation", icon="➡️")
    st.page_link("pages/Export.py", label="Export deliverables", icon="⬇️")
    st.page_link("pages/History.py", label="View run history", icon="🕘")

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)
footer_cols = st.columns(2, gap="large")
with footer_cols[0]:
    render_card(
        "Why this is different",
        "This is not just a heat map viewer. It is a city-aware planning workflow that connects data, graph theory, maps, and mitigation into a single story.",
    )
with footer_cols[1]:
    render_card(
        "Best use case",
        "Use it when you need to explain what the heat means, where the leverage points are, how the city is calibrated, and how much mitigation might cost.",
    )

recent_runs = load_run_history(limit=3)
st.markdown("### Recent runs")
if recent_runs:
    recent_cols = st.columns(min(3, len(recent_runs)), gap="large")
    for idx, run in enumerate(recent_runs):
        with recent_cols[idx]:
            render_card(
                run.get("city_name") or run.get("city") or "Unknown city",
                f"Actions: {run.get('selected_action_count', 0)} · Budget: ${float(run.get('budget_usd') or 0):,.0f} · Runtime: {float(run.get('runtime_seconds') or 0):.1f}s",
            )
else:
    st.info("Run the Model page once to start building a visible history of analyses.")

st.info(
    "Use the sidebar to move through the workflow. The app is designed to stay city-aware, visually calm, and mathematically rigorous."
)
