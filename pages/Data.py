import streamlit as st
import leafmap.foliumap as leafmap
from pathlib import Path
import concurrent.futures
from core.cities import city_focus_hint, city_legend_colors, city_map_center, city_onboarding_card, city_map_zoom, list_city_profiles, resolve_boundary_path
from core.ui import configure_premium_page, render_card, render_hero

configure_premium_page("Data — Upload or use demo", page_icon="🛰️")

render_hero(
    "Choose a city and load the thermal inputs",
    "This page is the starting point for the analysis. Pick a bundled city or upload your own boundary, then load LST and NDVI to create the thermal map pipeline.",
    kicker="City onboarding",
)

city_options = {profile.name: profile.key for profile in list_city_profiles()}
selected_city_name = st.selectbox("City profile", list(city_options.keys()), index=0)
st.session_state["city"] = city_options[selected_city_name]
selected_profile_key = st.session_state["city"]
selected_profile = next((profile for profile in list_city_profiles() if profile.key == selected_profile_key), None)
city_card = city_onboarding_card(selected_profile_key, st.session_state.get("boundary_path"))
focus_hint = city_card.get("focus_hint") or city_focus_hint(selected_profile_key)

summary_cols = st.columns([1.15, 0.85])
with summary_cols[0]:
    st.markdown("#### Active city")
    render_card(
        city_card["city_name"],
        f"Boundary loaded: {'yes' if city_card['boundary_available'] else 'no'} · Planning multiplier: {city_card['planning_multiplier']:.2f}",
    )
    if city_card.get("intro_blurb"):
        st.markdown(f"> {city_card['intro_blurb']}")
with summary_cols[1]:
    st.markdown("#### What to look for")
    render_card(
        "Map reading cue",
        focus_hint or "Follow the city profile to understand the key bottlenecks, cooling corridors, and planning opportunities.",
    )
    if city_card.get("boundary_path"):
        st.caption(f"Boundary path: {city_card['boundary_path']}")
    if city_card.get("planning_notes"):
        st.caption(city_card["planning_notes"])
    elif city_card.get("demo_notes"):
        st.caption(city_card["demo_notes"])

boundary_upload = None
if selected_profile is not None and selected_profile.requires_uploaded_boundary:
    boundary_upload = st.file_uploader("City boundary GeoJSON", type=["geojson", "json"])
    if boundary_upload is not None:
        boundary_out = Path("data") / "uploaded_city_boundary.geojson"
        boundary_out.parent.mkdir(parents=True, exist_ok=True)
        with open(boundary_out, "wb") as f:
            f.write(boundary_upload.read())
        st.session_state["boundary_path"] = str(boundary_out)
        st.session_state["boundary_available"] = True
    else:
        st.session_state["boundary_available"] = False
        st.info("Upload a city boundary GeoJSON to fully onboard this city.")
else:
    resolved_boundary = resolve_boundary_path(selected_profile_key, repo_root=Path.cwd())
    if resolved_boundary is not None:
        st.session_state["boundary_path"] = str(resolved_boundary)
        st.session_state["boundary_available"] = True
    elif "boundary_path" not in st.session_state:
        st.session_state["boundary_path"] = None
        st.session_state["boundary_available"] = False

demo = st.toggle("Use bundled demo rasters", value=True)
lst = st.file_uploader("LST (GeoTIFF)", type=["tif","tiff"], disabled=demo)
ndvi = st.file_uploader("NDVI (GeoTIFF)", type=["tif","tiff"], disabled=demo)

if demo:
    st.session_state['lst_path'] = str(Path('data') / 'demo_lst.tif')
    st.session_state['ndvi_path'] = str(Path('data') / 'demo_ndvi.tif')
    if not st.session_state.get("boundary_path"):
        resolved_boundary = resolve_boundary_path(selected_profile_key, repo_root=Path.cwd())
        if resolved_boundary is not None:
            st.session_state["boundary_path"] = str(resolved_boundary)
            st.session_state["boundary_available"] = True
    st.caption("The bundled demo rasters are included with the repo, and the active city profile can still be changed or uploaded.")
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

if selected_profile is not None:
    st.caption(f"Boundary required: {'yes' if selected_profile.requires_uploaded_boundary else 'no'}")

ready = all(k in st.session_state for k in ['lst_path','ndvi_path'])
if ready:
    st.success("Data ready ✓")
    st.markdown("#### Quick preview")
    center_lat, center_lon = city_map_center(selected_profile_key)
    m = leafmap.Map(center=[center_lat, center_lon], zoom=city_map_zoom(selected_profile_key))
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
    legend_colors = list(city_legend_colors(selected_profile_key))
    m.add_legend(
        title=f"{city_card['city_name']} Preview Legend",
        labels=["Cooler", "Balanced", "Hotter"],
        colors=legend_colors,
        position="bottomright",
    )
    st.subheader(f"{city_card['city_name']} quick preview map (LST/NDVI overlays if available)")
    if focus_hint:
        st.markdown(f"**Map focus:** {focus_hint}")
    try:
        m.to_streamlit(height=500)
    except AttributeError:
        st.components.v1.html(m.to_html(), height=500)
