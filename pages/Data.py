import streamlit as st
import leafmap.foliumap as leafmap
from pathlib import Path
import concurrent.futures

st.title("Data — Upload or use demo")
demo = st.toggle("Use demo data (Boston)", value=True)
lst = st.file_uploader("LST (GeoTIFF)", type=["tif","tiff"], disabled=demo)
ndvi = st.file_uploader("NDVI (GeoTIFF)", type=["tif","tiff"], disabled=demo)

if demo:
    st.session_state['lst_path'] = str(Path('data') / 'demo_lst.tif')
    st.session_state['ndvi_path'] = str(Path('data') / 'demo_ndvi.tif')
else:
    if lst and ndvi:
        lst_out = Path('data')/ 'uploaded_lst.tif'
        ndvi_out = Path('data')/ 'uploaded_ndvi.tif'
        lst_out.parent.mkdir(parents=True, exist_ok=True)
        def write_file(path, fileobj):
            with open(path, 'wb') as f:
                f.write(fileobj.read())
        with concurrent.futures.ThreadPoolExecutor() as executor:
            executor.submit(write_file, lst_out, lst)
            executor.submit(write_file, ndvi_out, ndvi)
        st.session_state['lst_path'] = str(lst_out)
        st.session_state['ndvi_path'] = str(ndvi_out)

ready = all(k in st.session_state for k in ['lst_path','ndvi_path'])
if ready:
    st.success("Data ready ✓")
    m = leafmap.Map(center=[42.35, -71.06], zoom=11)
    m.add_basemap("CartoDB.Positron")
    # Add rasters if files exist (vectorized check)
    import os
    raster_paths = [(st.session_state.get('lst_path'), "LST"), (st.session_state.get('ndvi_path'), "NDVI")]
    def add_raster_if_exists(path, layer_name):
        if path and os.path.exists(path):
            try:
                m.add_raster(path, layer_name=layer_name)
            except Exception as e:
                st.warning(f"Could not add {layer_name} raster: {e}")
    with concurrent.futures.ThreadPoolExecutor() as executor:
        executor.map(lambda args: add_raster_if_exists(*args), raster_paths)
    st.subheader("Quick preview map (LST/NDVI overlays if available)")
    try:
        m.to_streamlit(height=500)
    except AttributeError:
        st.components.v1.html(m.to_html(), height=500)
