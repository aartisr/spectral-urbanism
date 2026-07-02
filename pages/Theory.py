import streamlit as st

from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Theory — Probability, Combinatorics & Spectral Urbanism", page_icon="📐")

render_hero(
    "Why spectral urbanism works",
    "This framework treats the city as a network. That lets us ask not only where it is hot, but where the cooling system is fragile, how heat can move, and which interventions create the biggest structural improvement.",
    kicker="Mathematical Story",
)

st.markdown("## Core ideas")
core_cols = st.columns(3, gap="large")
with core_cols[0]:
    render_card(
        "Probability",
        "We test how the network behaves under random loss or stress, which tells us where resilience breaks first.",
    )
with core_cols[1]:
    render_card(
        "Combinatorics",
        "We count and compare possible routes through the city so the analysis understands structure, not just averages.",
    )
with core_cols[2]:
    render_card(
        "Spectral theory",
        "The spectral gap and Cheeger cut reveal whether the city behaves like one connected cooling system or many fragile pieces.",
    )

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

shift_cols = st.columns([1.05, 0.95], gap="large")
with shift_cols[0]:
    st.markdown("## Paradigm shift")
    st.markdown(
        """
        Traditional heat maps show temperature. Spectral urbanism shows *connectivity*.

        - **Cheeger bottleneck** identifies where the cooling network pinches.
        - **Resistance proxy** estimates how easily cooling reaches a location.
        - **Reliability** estimates whether those cooling connections survive stress.
        """
    )
with shift_cols[1]:
    render_card(
        "Why it matters",
        "If two neighborhoods are equally hot, the one with weaker cooling connectivity is the more urgent design problem. That is the difference between seeing heat and understanding heat as a system.",
    )

st.markdown("## In one sentence")
render_card(
    "The core idea",
    "Spectral urbanism turns heat from a static surface map into a network problem we can reason about, test, and design around.",
)

st.success("Explore the Results page to see the theory rendered as maps, layers, and mitigation guidance.")
