import streamlit as st
from pathlib import Path
import leafmap.foliumap as leafmap
st.subheader("Preview KML Overlays in App")
kml_files = ["cheeger_bottleneck.kml", "resistance_proxy.kml"]
for kml in kml_files:
    if Path(kml).exists():
        st.markdown(f"**{kml}**")
        m = leafmap.Map(center=[42.35, -71.06], zoom=11)
        try:
            m.add_kml(kml, layer_name=kml)
            m.to_streamlit(height=400)
        except Exception as e:
            st.warning(f"Could not display {kml}: {e}")

import streamlit as st
from pathlib import Path
st.title("Export — PDF / DOCX / ZIP")

st.markdown("""
### How to View Overlays in Google Earth

1. **Download Google Earth Pro**: [Download here](https://www.google.com/earth/versions/#earth-pro)
2. **Run Analysis**: Use the app to generate KML overlays (e.g., cheeger_bottleneck.kml, resistance_proxy.kml).
3. **Download KML Files**: Use the buttons below to download the overlays.
4. **Open Google Earth Pro**.
5. **Import KML**: Go to File → Open, or drag and drop the KML file into Google Earth.
6. **Explore**: Toggle overlay visibility, zoom, and compare with satellite imagery.

*You can provide these instructions to your users for easy interactive exploration!*
""")

for kml in ["cheeger_bottleneck.kml", "resistance_proxy.kml"]:
    p = Path(kml)
    if p.exists():
        st.download_button(f"Download {kml}", p.read_bytes(), file_name=kml)
    else:
        st.info(f"{kml} will appear here after you run the analysis.")

geojson = Path("cheeger_bottleneck.geojson")
if geojson.exists():
    st.download_button("Download cheeger_bottleneck.geojson", geojson.read_bytes(), file_name=geojson.name)
else:
    st.info("cheeger_bottleneck.geojson will appear here after you run the analysis.")

zones_geojson = Path("low_cooling_access_zones.geojson")
if zones_geojson.exists():
    st.download_button("Download low_cooling_access_zones.geojson", zones_geojson.read_bytes(), file_name=zones_geojson.name)
else:
    st.info("low_cooling_access_zones.geojson will appear here after you run the analysis.")

file_names = [
    "Spectral_Urbanism_Analysis_Report.pdf",
    "Spectral_Urbanism_Analysis_Report.docx",
    "Spectral_Urbanism_Analysis_Package.zip",
    "mitigation_recommendations.json",
]

for name in file_names:
    p = Path(name)
    if p.exists():
        st.download_button(name, p.read_bytes(), file_name=name)
    else:
        st.info(f"{name} will appear here after you generate it in the pipeline.")
