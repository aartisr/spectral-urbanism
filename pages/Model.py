import streamlit as st

from core.pipeline import run_pipeline
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Model — Graph & Analysis Settings", page_icon="🧠")

if "lst_path" not in st.session_state:
    st.warning("Go to the Data page first.")
    st.stop()

render_hero(
    "Build the thermal graph",
    "These controls shape how the app turns heat and vegetation into a weighted urban network. The defaults are chosen to be conservative, explainable, and reproducible.",
    kicker="Spectral Analysis",
)

control_cols = st.columns([1.1, 0.9])
with control_cols[0]:
    st.markdown("#### Analysis controls")
    connect8 = st.toggle("Use 8-connected grid", value=True)
    alpha = st.slider("Temperature gradient penalty (alpha)", 0.5, 6.0, 3.0, 0.1)
    beta = st.slider("NDVI bonus (beta)", 0.0, 2.0, 0.6, 0.1)
with control_cols[1]:
    render_card(
        "How to read this page",
        "Higher alpha penalizes abrupt temperature jumps. Higher beta rewards greener paths. Together they control how aggressively the network prefers cool, connected corridors.",
    )
    st.markdown("#### What happens next")
    st.markdown(
        """
- Build the graph from the raster pair.
- Compute baseline and optimized spectral metrics.
- Generate the figure set, recommendations, and cost-aware planning outputs.
"""
    )

if st.button("Run analysis", type="primary"):
    progress = st.progress(0, text="Starting analysis...")

    def progress_callback(percent, msg):
        progress.progress(percent, text=msg)

    res = run_pipeline(
        st.session_state["lst_path"],
        st.session_state["ndvi_path"],
        out_dir=".",
        progress_callback=progress_callback,
        connect8=connect8,
        alpha=alpha,
        beta=beta,
        city=st.session_state.get("city"),
        boundary_path=st.session_state.get("boundary_path"),
    )
    progress.progress(100, text="Analysis complete!")
    st.session_state["analysis_ready"] = True
    st.session_state["lambda2_baseline"] = res.lambda2_baseline
    st.session_state["lambda2_opt"] = res.lambda2_opt
    st.session_state["phi_baseline"] = res.phi_baseline
    st.session_state["phi_opt"] = res.phi_opt
    st.session_state["rel_base"] = res.reliab_baseline
    st.session_state["rel_opt"] = res.reliab_opt
    st.success("Analysis complete ✓ Figures generated: fig1.png – fig4.png")
    st.page_link("pages/Results.py", label="See results →", icon="➡️")
