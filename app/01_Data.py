
import streamlit as st
import leafmap.foliumap as leafmap
from pathlib import Path

st.title("Data — Upload or use demo")
demo = st.toggle("Use demo data (Boston)", value=True)
lst = st.file_uploader("LST (GeoTIFF)", type=["tif","tiff"], disabled=demo)
ndvi = st.file_uploader("NDVI (GeoTIFF)", type=["tif","tiff"], disabled=demo)

if demo:
    # Expect demo rasters to be placed by the user
    st.session_state['lst_path'] = str(Path('data') / 'demo_lst.tif')
    st.session_state['ndvi_path'] = str(Path('data') / 'demo_ndvi.tif')
else:
    if lst and ndvi:
        lst_out = Path('data')/ 'uploaded_lst.tif'
        ndvi_out = Path('data')/ 'uploaded_ndvi.tif'
        lst_out.parent.mkdir(parents=True, exist_ok=True)
        with open(lst_out, 'wb') as f: f.write(lst.read())
        with open(ndvi_out, 'wb') as f: f.write(ndvi.read())
        st.session_state['lst_path'] = str(lst_out)
        st.session_state['ndvi_path'] = str(ndvi_out)

ready = all(k in st.session_state for k in ['lst_path','ndvi_path'])
if ready:
    st.success("Data ready ✓")
    m = leafmap.Map(center=[42.35, -71.06], zoom=11)
    m.add_basemap("CartoDB.Positron")
    st.subheader("Quick preview map (basemap only in scaffold)")
    m.to_streamlit(height=500)
    st.page_link("02_Model.py", label="Next: Model →", icon="➡️")
else:
    st.info("Upload both LST and NDVI rasters, or toggle demo mode.")
