import streamlit as st
st.markdown("""
<b>Model Parameters Explained</b><br>
<b>Temperature Gradient Penalty (alpha):</b><br>
This parameter controls how much the model penalizes rapid changes in temperature between neighboring pixels when building the urban heat network. A higher alpha means the model strongly discourages paths that cross steep temperature gradients, favoring smoother, more gradual transitions. In practice, increasing alpha makes the model prefer routes where temperature changes slowly, highlighting corridors where heat can flow more easily without hitting sharp boundaries.<br><br>
<b>NDVI Bonus (beta):</b><br>
NDVI (Normalized Difference Vegetation Index) measures vegetation density—higher NDVI means more greenery. The beta parameter gives a “bonus” (i.e., reduces resistance) to paths that pass through greener areas. A higher beta means the model strongly favors routes through vegetation, as these areas are more effective at cooling and facilitating heat dissipation. In practice, increasing beta makes the model’s optimal corridors align more with green spaces, parks, and tree-lined streets.<br><br>
<b>Summary:</b><br>
<ul>
<li><b>Alpha</b>: How much the model avoids sharp temperature jumps (higher = prefers smoother, easier heat flow).</li>
<li><b>Beta</b>: How much the model prefers green, vegetated areas for heat dissipation (higher = more weight to green corridors).</li>
</ul>
""", unsafe_allow_html=True)

import streamlit as st
from core.pipeline import run_pipeline

st.title("Model — Graph & Analysis Settings")

if 'lst_path' not in st.session_state:
    st.warning("Go to the Data page first.")
    st.stop()

# UI knobs (currently not threaded through; pipeline uses solid defaults)
connect8 = st.checkbox("8-connected grid", value=True)
alpha = st.slider("Temperature gradient penalty (alpha)", 0.5, 6.0, 3.0, 0.1)
beta  = st.slider("NDVI bonus (beta)", 0.0, 2.0, 0.6, 0.1)

if st.button("Run analysis", type="primary"):
    progress = st.progress(0, text="Starting analysis...")
    def progress_callback(percent, msg):
        progress.progress(percent, text=msg)
    res = run_pipeline(
        st.session_state['lst_path'],
        st.session_state['ndvi_path'],
        out_dir='.',
        progress_callback=progress_callback,
        connect8=connect8,
        alpha=alpha,
        beta=beta,
    )
    progress.progress(100, text="Analysis complete!")
    st.session_state['analysis_ready'] = True
    st.session_state['lambda2_baseline'] = res.lambda2_baseline
    st.session_state['lambda2_opt']      = res.lambda2_opt
    st.session_state['phi_baseline']     = res.phi_baseline
    st.session_state['phi_opt']          = res.phi_opt
    st.session_state['rel_base']         = res.reliab_baseline
    st.session_state['rel_opt']          = res.reliab_opt
    st.success("Analysis complete ✓ Figures generated: fig1.png – fig4.png")
    st.page_link("pages/Results.py", label="See results →", icon="➡️")
