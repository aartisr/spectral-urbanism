
import streamlit as st
st.set_page_config(page_title="Spectral Urbanism Demo")
st.title("Spectral Urbanism — Interactive Demonstration")
st.markdown(
    """
Welcome! This app demonstrates **cooling corridors** and **spectral analysis** on urban rasters/networks.
- Upload your **LST/NDVI** (GeoTIFF) or try a demo.
- Explore **Cheeger bottlenecks**, **effective resistance**, **percolation**, and **Pareto** curves.
- Export **figures**, **PDF/DOCX**, and a **reviewer ZIP** in one click.
"""
)
st.info("To get started, select '01_Data' from the sidebar on the left.\n\nIf you do not see the sidebar, click the ≡ (three lines) menu at the top left of the page to open it.")
