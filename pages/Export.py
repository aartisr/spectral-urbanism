from pathlib import Path

import leafmap.foliumap as leafmap
import streamlit as st

from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Export — PDF / DOCX / ZIP", page_icon="⬇️")

render_hero(
    "Export deliverables",
    "Package the analysis into shareable artifacts: GIS layers, KML overlays, PDFs, DOCX reports, and the mitigation JSON used by the planning flow.",
    kicker="Delivery",
)

st.markdown("### What the report now includes")
st.markdown(
    """
- A spectral summary of the city analysis.
- Verified cost-source anchors.
- Procurement and budget interpretation.
- Figures, overlays, and mitigation outputs.
"""
)

st.markdown("### What you can export")
top_cols = st.columns(2, gap="large")
with top_cols[0]:
    render_card(
        "Google Earth / KML",
        "Use KML overlays to inspect bottlenecks in a familiar 3D GIS environment and share them with collaborators.",
    )
with top_cols[1]:
    render_card(
        "Report bundle",
        "Download the PDF, DOCX, ZIP bundle, or mitigation JSON to hand off results to planners, educators, or researchers.",
    )

left, right = st.columns([1.05, 0.95], gap="large")
with left:
    for kml in ["cheeger_bottleneck.kml", "resistance_proxy.kml"]:
        p = Path(kml)
        if p.exists():
            st.download_button(f"Download {kml}", p.read_bytes(), file_name=kml)
        else:
            st.info(f"{kml} will appear here after you run the analysis.")

    for geojson in ["cheeger_bottleneck.geojson", "low_cooling_access_zones.geojson"]:
        p = Path(geojson)
        if p.exists():
            st.download_button(f"Download {geojson}", p.read_bytes(), file_name=geojson)
        else:
            st.info(f"{geojson} will appear here after you run the analysis.")

with right:
    for name in [
        "Spectral_Urbanism_Analysis_Report.pdf",
        "Spectral_Urbanism_Analysis_Report.docx",
        "Spectral_Urbanism_Analysis_Package.zip",
        "mitigation_recommendations.json",
    ]:
        p = Path(name)
        if p.exists():
            st.download_button(name, p.read_bytes(), file_name=name)
        else:
            st.info(f"{name} will appear here after you generate it in the pipeline.")

st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)

st.subheader("Preview KML overlays in app")
preview_cols = st.columns(2, gap="large")
for idx, kml in enumerate(["cheeger_bottleneck.kml", "resistance_proxy.kml"]):
    with preview_cols[idx % 2]:
        if Path(kml).exists():
            render_card(
                kml,
                "Open the overlay below to inspect the generated geometry in a familiar GIS-style preview.",
            )
            m = leafmap.Map(center=[42.35, -71.06], zoom=11)
            try:
                m.add_kml(kml, layer_name=kml)
                m.to_streamlit(height=360)
            except Exception as exc:
                st.warning(f"Could not display {kml}: {exc}")
        else:
            st.info(f"{kml} will appear here after you run the analysis.")
