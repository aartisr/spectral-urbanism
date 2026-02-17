import json
import streamlit as st
from pathlib import Path
import leafmap.foliumap as leafmap
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import numpy as np
import streamlit_folium
import uuid

# --- Overlay and Boundary Config ---
TIFF_FILES = [
    ("cheeger_bottleneck.tif", "Cheeger Bottleneck (Critical Connectivity)", "plasma", "Critical corridors for heat flow. Target for cooling interventions."),
    ("resistance_proxy.tif", "Resistance Proxy (Ease of Cooling Path)", "magma", "Areas where cooling can easily reach. Brighter = easier cooling.")
]

# --- Utility Functions ---
def infer_city_from_overlay(tiff_files, key_prefix=None):
    for tiff_tuple in tiff_files:
        tiff = tiff_tuple[0]
        name = Path(tiff).stem.lower()
        for city in ["boston", "nyc", "chicago", "la", "houston"]:
            if city in name:
                return city
    if "city" in st.session_state:
        return st.session_state["city"].lower()
    # If key_prefix is None, use a truly unique key (e.g., id of tiff_files)
    if key_prefix is None:
        key_prefix = str(id(tiff_files))
    unique_key = f"city_boundary_overlay_input_{key_prefix}_{np.random.randint(0, 1e9)}"
    return st.text_input("Enter city name for boundary overlay:", value="boston", key=unique_key).lower()

def get_city_boundary_path(city):
    candidates = [
        f"data/{city}_boundary_precise.geojson",
        f"{city}_boundary.geojson",
        f"data/{city}_boundary.geojson",
        f"../{city}_boundary.geojson"
    ]
    for candidate in candidates:
        if Path(candidate).exists():
            return candidate
    return None

def load_city_boundary_geojson(city):
    path = get_city_boundary_path(city)
    if not path:
        return None
    with open(path) as f:
        gj = json.load(f)
    valid_polys = []
    if gj.get("type") == "FeatureCollection":
        for feature in gj["features"]:
            geom_type = feature["geometry"]["type"].lower()
            coords = feature["geometry"]["coordinates"]
            if geom_type == "multipolygon":
                for poly in coords:
                    shell = poly[0]
                    if isinstance(shell, list) and len(shell) >= 4:
                        holes = poly[1:] if len(poly) > 1 else None
                        try:
                            p = Polygon(shell, holes) if holes else Polygon(shell)
                            if p.is_valid:
                                valid_polys.append(p)
                        except Exception:
                            continue
            elif geom_type == "polygon":
                shell = coords[0]
                if isinstance(shell, list) and len(shell) >= 4:
                    holes = coords[1:] if len(coords) > 1 else None
                    try:
                        p = Polygon(shell, holes) if holes else Polygon(shell)
                        if p.is_valid:
                            valid_polys.append(p)
                    except Exception:
                        continue
            else:
                try:
                    g = shape(feature["geometry"])
                    if g.is_valid:
                        valid_polys.append(g)
                except Exception:
                    continue
        if valid_polys:
            geom = MultiPolygon(valid_polys) if len(valid_polys) > 1 else valid_polys[0]
        else:
            return None
    elif gj.get("type") == "Feature":
        geom = shape(gj["geometry"])
    else:
        geom = shape(gj)
    return {
        "type": "FeatureCollection",
        "features": [
            {"type": "Feature", "geometry": geom.__geo_interface__, "properties": {"name": city.title()}}
        ]
    }

def reproject_to_wgs84(src_path, dst_path):
    with rasterio.open(src_path) as src:
        dst_crs = 'EPSG:4326'
        # Use nearest neighbor for Cheeger overlays, bilinear for others
        resampling = Resampling.nearest if 'cheeger' in Path(src_path).stem.lower() else Resampling.bilinear
        transform, width, height = calculate_default_transform(
            src.crs or dst_crs, dst_crs, src.width, src.height, *src.bounds)
        kwargs = src.meta.copy()
        kwargs.update({
            'crs': dst_crs,
            'transform': transform,
            'width': width,
            'height': height
        })
        with rasterio.open(dst_path, 'w', **kwargs) as dst:
            for i in range(1, src.count + 1):
                reproject(
                    source=rasterio.band(src, i),
                    destination=rasterio.band(dst, i),
                    src_transform=src.transform,
                    src_crs=src.crs or dst_crs,
                    dst_transform=transform,
                    dst_crs=dst_crs,
                    resampling=resampling
                )

def add_overlay(map_obj, tiff, label, cmap, description):
    tiff_path = Path(tiff)
    if not tiff_path.exists():
        return False
    reproj_path = f"data/reproj_{tiff_path.name}"
    reproject_to_wgs84(str(tiff_path), reproj_path)
    # Set lower opacity for cheeger overlays to reveal streets
    opacity = 0.4 if "cheeger" in tiff_path.stem.lower() else 0.7
    map_obj.add_raster(
        reproj_path,
        layer_name=label,
        colormap=cmap,
        opacity=opacity,
        nodata=0,
        tooltip=True
    )
    map_obj.add_legend(
        title=label,
        labels=["Low", "Medium", "High"],
        colors=["#440154", "#21918c", "#fde725"],
        position="bottomright"
    )
    st.markdown(f"<b>{label}:</b> {description}", unsafe_allow_html=True)
    return True

def add_city_boundary(map_obj, city):
    boundary_geojson = load_city_boundary_geojson(city)
    if boundary_geojson:
        map_obj.add_geojson(
            boundary_geojson,
            layer_name="City Boundary",
            style_function=lambda x: {
                'color': '#0074D9',  # bright blue
                'weight': 5,
                'fillOpacity': 0.0,
                'fillColor': 'none'
            }
        )

# --- Main Page Logic ---
def main():
    st.subheader("Interactive Urban Heat Overlays")
    city = infer_city_from_overlay(TIFF_FILES, key_prefix="results")
    m = leafmap.Map(center=[42.35, -71.06], zoom=12, basemap="OpenStreetMap", backend="folium")
    overlays_added = []
    overlay_paths = {}
    for tiff, label, cmap, description in TIFF_FILES:
        if add_overlay(m, tiff, label, cmap, description):
            overlays_added.append(label)
            overlay_paths[label] = f"data/reproj_{Path(tiff).name}"
    add_city_boundary(m, city)
    # Use a truly unique key for the selectbox to avoid duplicate element errors
    selectbox_key = f"select_overlay_{uuid.uuid4()}"
    selected_overlay = st.selectbox(
        "Select overlay to view:", [label for _, label, _, _ in TIFF_FILES], index=0, key=selectbox_key
    )
    for tiff, label, cmap, description in TIFF_FILES:
        if label == selected_overlay:
            st.markdown(f"<b>{label}:</b> {description}", unsafe_allow_html=True)
    m.add_legend(
        title="Overlay Legend",
        labels=["Low", "Medium", "High"],
        colors=["#440154", "#21918c", "#fde725"],
        position="bottomright"
    )
    st.markdown("**Click on the map to get heat island info and mitigation suggestions (feature may be limited by folium/leafmap version).**")
    streamlit_folium.folium_static(m, height=800, width=900)
    st.info("To get mitigation suggestions at a specific location, please contact the project team for a custom implementation or use a vector overlay.")

if __name__ == "__main__" or True:
    main()

# --- Display Figures with Explanations ---
def display_figures():
    import streamlit as st
    import os
    fig_info = [
        ("fig1.png", "Figure 1: Urban Heat Island Intensity Map", "This map visualizes the spatial distribution of urban heat islands across the city. Areas with higher intensity indicate regions with elevated land surface temperatures, often corresponding to dense built-up zones with less vegetation."),
        ("fig2.png", "Figure 2: Land Cover Classification", "This figure shows the classification of land cover types, such as vegetation, water, and impervious surfaces. Understanding land cover is crucial for identifying the drivers of urban heat and targeting mitigation strategies."),
        ("fig3.png", "Figure 3: Cooling Potential Zones", "This map highlights areas with high potential for cooling interventions, such as tree planting or green infrastructure. These zones are identified based on current land use, accessibility, and proximity to heat-vulnerable populations."),
        ("fig4.png", "Figure 4: Mitigation Scenario Simulation", "This figure presents the results of a simulated mitigation scenario, demonstrating the projected reduction in urban heat following the implementation of targeted interventions. The map helps stakeholders visualize the impact of proposed strategies.")
    ]
    for fname, title, explanation in fig_info:
        img_path = os.path.join("data", fname)
        if os.path.exists(img_path):
            st.markdown(f"#### {title}")
            st.image(img_path, width=900)
            st.caption(explanation)
        else:
            st.warning(f"Could not load {title}: {img_path} not found.")

if __name__ == "__main__" or True:
    main()
    display_figures()
