import json
import streamlit as st
from pathlib import Path
import leafmap.foliumap as leafmap
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
import numpy as np
import streamlit_folium
import uuid
from shapely.geometry import MultiPolygon, Polygon, shape
import requests
import folium
from core.ui import configure_premium_page, render_card, render_hero
from core.cities import city_focus_hint, city_legend_colors, city_map_center, city_map_zoom, city_onboarding_card, city_preferred_overlay

configure_premium_page("Results — Urban Heat Overlays", page_icon="🗺️")

# --- Overlay and Boundary Config ---
TIFF_FILES = [
    ("cheeger_bottleneck.tif", "Cheeger Bottleneck Priority", "plasma", "Critical thermal bottleneck regions. Brighter = higher mitigation priority inside the bottleneck."),
    ("resistance_proxy.tif", "Resistance Proxy (Ease of Cooling Path)", "magma", "Areas where cooling can easily reach. Brighter = easier cooling."),
    ("low_cooling_access_zones.geojson", "Low Cooling Access Zones", "vector", "Vector zones where modeled cooling access is weakest. These are stable, clickable planning areas.")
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
    return "custom"

def get_city_boundary_path(city):
    boundary_path = st.session_state.get("boundary_path")
    if boundary_path and Path(boundary_path).exists():
        return boundary_path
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
    if "cheeger" in Path(tiff).stem.lower() and Path("cheeger_bottleneck.geojson").exists():
        add_cheeger_vector(map_obj, "cheeger_bottleneck.geojson", label)
        st.markdown(f"<b>{label}:</b> {description}", unsafe_allow_html=True)
        return True
    if Path(tiff).name == "low_cooling_access_zones.geojson":
        if Path(tiff).exists():
            add_resistance_zones_vector(map_obj, tiff, label)
            st.markdown(f"<b>{label}:</b> {description}", unsafe_allow_html=True)
            return True
        return False

    tiff_path = Path(tiff)
    if not tiff_path.exists():
        return False
    reproj_path = f"data/reproj_{tiff_path.name}"
    reproject_to_wgs84(str(tiff_path), reproj_path)
    is_cheeger = "cheeger" in tiff_path.stem.lower()
    opacity = 0.82 if is_cheeger else 0.68
    vmin = 1 if is_cheeger else 0
    vmax = 100
    try:
        map_obj.add_raster(
            reproj_path,
            layer_name=label,
            colormap=cmap,
            vmin=vmin,
            vmax=vmax,
            opacity=opacity,
            nodata=0,
            tooltip=True
        )
    except ImportError as exc:
        st.warning(
            f"Interactive raster overlay requires an optional map dependency: {exc}. "
            "The generated figures below are still available."
        )
        return False
    except Exception as exc:
        st.warning(f"Could not add {label} to the interactive map: {exc}")
        return False
    map_obj.add_legend(
        title=label,
        labels=["Low", "Medium", "High"],
        colors=["#440154", "#21918c", "#fde725"],
        position="bottomright"
    )
    st.markdown(f"<b>{label}:</b> {description}", unsafe_allow_html=True)
    return True

def cheeger_style(feature):
    priority = feature.get("properties", {}).get("priority", 0)
    if priority >= 70:
        color = "#f59e0b"
        fill = "#fbbf24"
        opacity = 0.72
    elif priority >= 40:
        color = "#e11d48"
        fill = "#fb7185"
        opacity = 0.58
    else:
        color = "#7c3aed"
        fill = "#a78bfa"
        opacity = 0.46
    return {
        "color": color,
        "weight": 2,
        "fillColor": fill,
        "fillOpacity": opacity,
    }

def add_cheeger_vector(map_obj, geojson_path, label):
    with open(geojson_path) as f:
        geojson = json.load(f)
    folium.GeoJson(
        geojson,
        name=label,
        style_function=cheeger_style,
        tooltip=folium.GeoJsonTooltip(fields=["priority", "priority_class"]),
    ).add_to(map_obj)

def resistance_zone_style(feature):
    access = feature.get("properties", {}).get("cooling_access", 100)
    if access <= 20:
        return {
            "color": "#991b1b",
            "weight": 2,
            "fillColor": "#ef4444",
            "fillOpacity": 0.62,
        }
    return {
        "color": "#c2410c",
        "weight": 2,
        "fillColor": "#fb923c",
        "fillOpacity": 0.48,
    }

def add_resistance_zones_vector(map_obj, geojson_path, label):
    with open(geojson_path) as f:
        geojson = json.load(f)
    folium.GeoJson(
        geojson,
        name=label,
        style_function=resistance_zone_style,
        tooltip=folium.GeoJsonTooltip(fields=["cooling_access", "access_class"]),
    ).add_to(map_obj)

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

def load_recommendations():
    path = Path("mitigation_recommendations.json")
    if not path.exists():
        return []
    try:
        with open(path) as f:
            payload = json.load(f)
        return payload.get("recommendations", [])
    except Exception as exc:
        st.warning(f"Could not read mitigation recommendations: {exc}")
        return []

def load_cost_sources():
    path = Path("mitigation_recommendations.json")
    if not path.exists():
        return []
    try:
        with open(path) as f:
            payload = json.load(f)
        return payload.get("cost_sources", [])
    except Exception as exc:
        st.warning(f"Could not read cost sources: {exc}")
        return []

def load_planning_payload():
    path = Path("mitigation_recommendations.json")
    if not path.exists():
        return {}
    try:
        with open(path) as f:
            return json.load(f)
    except Exception as exc:
        st.warning(f"Could not read planning payload: {exc}")
        return {}

def display_city_context():
    planning_payload = load_planning_payload()
    if not isinstance(planning_payload, dict):
        return
    city_onboarding = planning_payload.get("city_onboarding", {})
    budget_plan = planning_payload.get("budget_plan", {})
    if not isinstance(city_onboarding, dict) or not city_onboarding.get("city"):
        return

    city = city_onboarding.get("city", {})
    city_key = city.get("key")
    card = city_onboarding_card(city_key, city_onboarding.get("boundary_path"))
    if budget_plan and budget_plan.get("city_cost_multiplier") is not None:
        card["planning_multiplier"] = float(budget_plan.get("city_cost_multiplier"))

    st.info(
        f"Active city: {card['city_name']} · Boundary loaded: {'yes' if card['boundary_available'] else 'no'} · "
        f"Planning multiplier: {card['planning_multiplier']:.2f}"
    )
    if card.get("boundary_path"):
        st.caption(f"Boundary path: {card['boundary_path']}")
    if card.get("planning_notes"):
        st.caption(card["planning_notes"])
    elif card.get("demo_notes"):
        st.caption(card["demo_notes"])

@st.cache_data(show_spinner=False)
def geocode_osm(query):
    params = {
        "q": query,
        "format": "jsonv2",
        "limit": 5,
        "addressdetails": 1,
        "bounded": 0,
    }
    headers = {"User-Agent": "spectral-urbanism-local-app/1.0"}
    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params=params,
        headers=headers,
        timeout=15,
    )
    response.raise_for_status()
    return response.json()

def raster_value_at_latlon(path, lat, lon, normalize_values=False):
    if not Path(path).exists():
        return None
    try:
        with rasterio.open(path) as src:
            if src.crs and str(src.crs).upper() not in {"EPSG:4326", "OGC:CRS84"}:
                from rasterio.warp import transform

                xs, ys = transform("EPSG:4326", src.crs, [lon], [lat])
                x, y = xs[0], ys[0]
            else:
                x, y = lon, lat
            if not (src.bounds.left <= x <= src.bounds.right and src.bounds.bottom <= y <= src.bounds.top):
                return None
            row, col = src.index(x, y)
            value = src.read(1)[row, col]
            if src.nodata is not None and value == src.nodata:
                return None
            if not np.isfinite(value):
                return None
            if not normalize_values:
                return float(value)

            arr = src.read(1).astype("float32")
            if src.nodata is not None:
                arr = np.where(arr == src.nodata, np.nan, arr)
            valid = arr[np.isfinite(arr)]
            if valid.size == 0:
                return None
            lo, hi = np.nanpercentile(valid, [2, 98])
            if hi <= lo:
                return 0.0
            return float(np.clip((value - lo) / (hi - lo), 0, 1))
    except Exception:
        return None

def classify_location(cheeger, resistance, heat, ndvi):
    heat = heat if heat is not None else 0.0
    ndvi = ndvi if ndvi is not None else 0.5
    resistance = resistance if resistance is not None else 50.0
    cheeger = cheeger if cheeger is not None else 0.0

    in_bottleneck = cheeger >= 10
    poor_access = resistance < 45
    hot = heat >= 0.65
    low_green = ndvi < 0.35

    if in_bottleneck and (poor_access or hot):
        priority = "High"
    elif in_bottleneck or poor_access or hot:
        priority = "Medium"
    else:
        priority = "Lower"

    actions = []
    if in_bottleneck:
        actions.append("Treat this as part of a critical cooling corridor; preserve right-of-way space for shade and green infrastructure.")
    if poor_access:
        actions.append("Create a stronger connection from this block toward nearby cooling sinks such as parks, waterfront edges, or canopy-rich streets.")
    if hot:
        actions.append("Reduce surface heat with street trees, shade structures, cool pavement, and high-albedo roofs on nearby hardscape.")
    if low_green:
        actions.append("Prioritize new canopy, planting strips, soil-volume improvements, and pocket greening because vegetation is low.")
    if not actions:
        actions.append("Maintain existing cooling access; prioritize canopy protection, watering, and avoiding new impervious surface.")

    return priority, actions

def address_heat_lookup():
    st.subheader("Street or Address Heat Check")
    active_city_key = st.session_state.get("city", "custom")
    active_city_card = city_onboarding_card(active_city_key, st.session_state.get("boundary_path"))
    active_city_name = active_city_card.get("city_name", "Selected city")
    st.markdown(
        """
Use OpenStreetMap to look up a street or address in the active city, then sample the generated heat-analysis layers at that location. This answers: is this place in a Cheeger bottleneck, does it have weak cooling access, and what should be done nearby?
"""
    )
    with st.form("address_heat_lookup_form"):
        query = st.text_input("Street or address", value="", placeholder=f"Example: 700 Boylston St, {active_city_name}")
        address_layer = st.selectbox(
            "Map layer for this address",
            ["Cheeger Bottleneck Priority", "Resistance Proxy (Ease of Cooling Path)", "Low Cooling Access Zones"],
            index=0,
        )
        submitted = st.form_submit_button("Check location", type="primary")
    if not submitted:
        return
    if not query.strip():
        st.warning("Enter a street or address first.")
        return

    try:
        matches = geocode_osm(f"{query}, {active_city_name}")
    except Exception as exc:
        st.error(f"OpenStreetMap lookup failed: {exc}")
        return
    if not matches:
        st.warning(f"No OpenStreetMap match found. Try a more specific {active_city_name} address or nearby landmark.")
        return

    match = matches[0]
    lat = float(match["lat"])
    lon = float(match["lon"])
    display_name = match.get("display_name", query)

    cheeger = raster_value_at_latlon("cheeger_bottleneck.tif", lat, lon)
    resistance = raster_value_at_latlon("resistance_proxy.tif", lat, lon)
    heat = raster_value_at_latlon("data/demo_lst.tif", lat, lon, normalize_values=True)
    ndvi = raster_value_at_latlon("data/demo_ndvi.tif", lat, lon, normalize_values=True)

    priority, actions = classify_location(cheeger, resistance, heat, ndvi)

    st.markdown(f"**Matched location:** {display_name}")
    st.markdown(f"[Open this location in OpenStreetMap](https://www.openstreetmap.org/?mlat={lat:.6f}&mlon={lon:.6f}#map=18/{lat:.6f}/{lon:.6f})")

    st.markdown("#### Address map")
    address_map = leafmap.Map(center=[lat, lon], zoom=16, basemap="OpenStreetMap", backend="folium")
    add_city_boundary(address_map, active_city_key)
    for tiff, label, cmap, description in TIFF_FILES:
        if label == address_layer:
            add_overlay(address_map, tiff, label, cmap, description)
            break
    folium.Marker(
        [lat, lon],
        popup=display_name,
        tooltip="Looked-up address",
        icon=folium.Icon(color="red", icon="map-marker"),
    ).add_to(address_map)
    streamlit_folium.folium_static(address_map, height=520, width=900)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Priority", priority)
    c2.metric("Cheeger priority", "n/a" if cheeger is None else f"{cheeger:.1f}/100")
    c3.metric("Cooling access", "n/a" if resistance is None else f"{resistance:.1f}/100")
    c4.metric("Heat intensity", "n/a" if heat is None else f"{heat:.2f}")

    ndvi_text = "n/a" if ndvi is None else f"{ndvi:.2f}"
    st.markdown(f"**NDVI / greenery signal:** `{ndvi_text}`")

    if cheeger is None and resistance is None and heat is None:
        st.warning("This point is outside the generated raster extent or the analysis has not been regenerated yet.")
        return

    st.markdown("#### Location-specific mitigation")
    for action in actions:
        st.markdown(f"- {action}")

    st.markdown(
        """
For street design, start within one or two blocks of the matched point. Look for sidewalks, bus stops, school edges, parking lots, medians, wide curb lanes, or publicly controlled parcels where shade and planting can form a continuous path toward the nearest park, waterfront edge, or canopy-rich corridor.
"""
    )

def explain_cheeger_and_mitigation():
    st.subheader("How to Read These Results")
    st.markdown(
        """
This page shows two complementary planning signals. The **Cheeger Bottleneck Priority** identifies where the cooling network is structurally fragile. The **Cooling Sink Resistance Proxy** shows where cooling is easy or hard to reach from existing cooling sinks. Read them together: the strongest mitigation candidates are places that are both part of a bottleneck and poorly connected to cooling sinks.
"""
    )

    st.markdown("#### Cheeger Bottleneck Priority")
    st.markdown(
        """
The Cheeger bottleneck is the cut corridor where the urban heat graph is easiest to separate. In this model, nearby raster cells are connected by stronger edges when heat/cooling can move easily between them, and weaker edges where steep temperature changes or low vegetation make movement harder.

The highlighted bottleneck cells are the corridor around edges that cross the Cheeger cut. These are the places where a targeted intervention should have the most leverage: strengthening these corridors should make cooling paths less fragile, improve connectivity to cooling sinks, and raise the intervention scenario's spectral/reliability scores.
"""
    )

    st.markdown("#### Cooling Sink Resistance Proxy")
    st.markdown(
        """
The cooling sink resistance proxy estimates how easily each location can connect to a cooling source through the weighted urban graph. In this app, cooling sinks are inferred from the coolest or greenest raster cells, usually high-NDVI areas such as parks, canopy-rich streets, waterfront edges, or other vegetation-heavy zones.

The proxy is computed as a graph-distance measure to those sinks. Edges are easier to cross when thermal conductance is high and harder to cross when steep heat gradients or weak vegetation make cooling movement less favorable. This is not a literal physical heat-flow simulation; it is a planning metric for **cooling access**.

Use this map to find underserved hot areas. A dark area on the resistance proxy is not well connected to cooling sinks. If that same area is hot or overlaps the Cheeger bottleneck, it is a strong candidate for intervention.
"""
    )

    st.markdown("#### What the colors mean")
    st.markdown(
        """
- **Blue boundary**: Active city boundary used for clipping and visual reference.
- **Cheeger Bottleneck Priority overlay**: only highlighted cut-corridor cells are meaningful. Darker/purple cells are lower priority inside the bottleneck; brighter orange/yellow cells are higher priority.
- **Priority intensity**: combines normalized heat intensity and poor cooling access. Brighter bottleneck cells are hotter and/or farther from effective cooling sinks.
- **Resistance Proxy overlay**: brighter areas have easier modeled access to cooling sinks; darker areas are harder to cool through the current network and may need new connections to parks, tree canopy, waterfront cooling, or other green infrastructure.
- **Low Cooling Access Zones**: vector polygons extracted from the darkest part of the resistance proxy. Red zones have very weak cooling access; orange zones have low cooling access.
- **Figure 3 base heat map**: darker inferno colors are cooler relative LST; orange/yellow/white areas are hotter relative LST.
"""
    )

    st.markdown("#### How to use both maps together")
    st.markdown(
        """
Use the Cheeger map to find **where the network breaks or pinches**, and use the resistance map to find **where cooling does not reach well**.

- **High Cheeger priority + dark resistance proxy**: highest-priority intervention zone. Add connected shade, trees, green corridors, cool pavement, or pocket parks to bridge the bottleneck.
- **High Cheeger priority + bright resistance proxy**: protect and reinforce an already important cooling corridor. Avoid removing canopy or increasing impervious surface.
- **Low Cheeger priority + dark resistance proxy**: underserved area, but not necessarily a network-wide bottleneck. Consider local cooling improvements such as shade, bus-stop shelters, or small green spaces.
- **Bright resistance proxy outside bottlenecks**: existing cooling access is comparatively good. Maintain vegetation and use these areas as anchors for nearby corridor expansion.
"""
    )

    st.markdown("#### Street-level use")
    st.markdown(
        """
The ranked recommendations below are intended to be used at street or block scale. Each priority point marks the center of a Cheeger bottleneck region after combining bottleneck structure with cooling-sink access. Use the coordinate as a starting location, then inspect nearby streets, sidewalks, parcels, bus stops, school edges, parking lots, and public rights-of-way.

The practical design move is to build a connected cooling path from the priority point toward the nearest cooling sink. In street terms, that means choosing the blocks that can most realistically carry shade, trees, planting beds, cool pavement, or small public-space improvements between the bottleneck and the closest park/canopy/waterfront cooling asset.
"""
    )

    st.markdown("#### What should be done in Cheeger bottleneck regions")
    st.markdown(
        """
Treat the highlighted bottleneck as a priority cooling corridor, not just an isolated hot spot. The practical mitigation goal is to increase thermal conductance through the bottleneck and connect it to existing cooling sinks such as parks, waterfront edges, high-canopy streets, or other high-NDVI areas.

Recommended actions include adding continuous street-tree canopy, planting strips with adequate soil volume, pocket parks on vacant or underused parcels, shaded bus stops and walking routes, cool pavement, high-albedo roofs on adjacent hardscape, and protected green links that bridge gaps between cooler areas. Where vegetation is already present, protect it and fill canopy gaps; where vegetation is low, prioritize new canopy and permeable/green infrastructure.
"""
    )

def display_recommendations():
    recommendations = load_recommendations()
    cost_sources = load_cost_sources()
    planning_payload = load_planning_payload()
    budget_plan = planning_payload.get("budget_plan", {}) if isinstance(planning_payload, dict) else {}
    exhaustive_estimate = planning_payload.get("exhaustive_estimate", {}) if isinstance(planning_payload, dict) else {}
    city_onboarding = planning_payload.get("city_onboarding", {}) if isinstance(planning_payload, dict) else {}
    st.subheader("Mitigation Recommendations")
    if not recommendations:
        st.info("Run the Model analysis again to generate ranked bottleneck recommendations.")
        return

    if budget_plan:
        st.subheader("Budget planning")
        st.markdown(
            f"""
**Modeled budget:** `${budget_plan.get('budget_usd', 0):,.0f}`  
**City multiplier:** `{budget_plan.get('city_cost_multiplier', 1.0):.2f}`  
**Selected actions:** `{budget_plan.get('selected_action_count', 0)}`  
**Estimated spend:** `${budget_plan.get('estimated_total_cost_usd', 0):,.0f}`  
**Remaining budget:** `${budget_plan.get('remaining_budget_usd', 0):,.0f}`
"""
        )
        if isinstance(city_onboarding, dict) and city_onboarding.get("city"):
            city_name = city_onboarding["city"].get("name", "Unknown city")
            boundary_available = city_onboarding.get("boundary_available")
            st.caption(
                f"Planning profile: {city_name} · Boundary available: {'yes' if boundary_available else 'no'}"
            )
        for item in budget_plan.get("selected_actions", []):
            st.markdown(
                f"- **{item.get('action_name', 'Action')}** on recommendation `{item.get('recommendation_rank', 'n/a')}` "
                f"at `{item.get('recommendation_latitude', 0):.5f}, {item.get('recommendation_longitude', 0):.5f}` "
                f"for `{item.get('quantity', 0):,.0f}` {item.get('unit', 'unit')} "
                f"at approximately `${item.get('estimated_total_cost_usd', 0):,.0f}`"
            )

    if exhaustive_estimate:
        st.info(
            f"Exhaustive planning estimate across the current recommendation set: "
            f"${exhaustive_estimate.get('estimated_total_cost_usd', 0):,.0f}"
        )

    for rec in recommendations:
        ndvi = rec.get("ndvi")
        ndvi_text = "not available" if ndvi is None else f"{ndvi:.2f}"
        sink = rec.get("nearest_cooling_sink")
        sink_text = ""
        if sink:
            sink_text = f" · Nearest cooling sink: `{sink['latitude']:.5f}, {sink['longitude']:.5f}`"
        st.markdown(
            f"""
**Priority {rec['rank']} ({rec.get('priority_class', 'Priority')})** — near `{rec['latitude']:.5f}, {rec['longitude']:.5f}`

Priority score: `{rec['priority']:.2f}` · Heat intensity: `{rec['heat_intensity']:.2f}` · Cooling access: `{rec['cooling_access']:.2f}` · NDVI: `{ndvi_text}` · Area pixels: `{rec['pixel_count']}`{sink_text}
"""
        )
        if rec.get("map_url"):
            st.markdown(f"[Open priority location in Google Maps]({rec['map_url']})")
        if rec.get("street_level_guidance"):
            st.markdown(f"**Street-level guidance:** {rec['street_level_guidance']}")
        if rec.get("area_sq_m") is not None:
            st.caption(f"Approximate bottleneck area: {rec['area_sq_m']:,.0f} m²")
        for action in rec.get("actions", []):
            st.markdown(f"- {action}")
        for action in rec.get("action_items", []):
            if isinstance(action, dict):
                qty = action.get("target_quantity")
                qty_text = "n/a" if qty is None else f"{qty:,.0f}"
                st.markdown(
                    f"  - `{action.get('action_id', 'action')}`: {action.get('label', 'Action')} "
                    f"(target quantity: {qty_text})"
                )

    path = Path("mitigation_recommendations.json")
    if path.exists():
        st.download_button(
            "Download mitigation recommendations JSON",
            path.read_bytes(),
            file_name=path.name,
            mime="application/json",
        )

    if cost_sources:
        st.subheader("Verified Cost Sources")
        for source in cost_sources:
            estimated = source.get("estimatedCostUsd")
            cost_text = "No exact unit price in the source" if estimated is None else f"Estimated anchor: ${estimated:,.0f}"
            st.markdown(
                f"""
**{source.get('name', 'Unknown source')}**  
Category: {source.get('category', 'n/a')}  
{source.get('summary', '')}

{cost_text}
"""
            )
            if source.get("sourceNote"):
                st.caption(source["sourceNote"])
            if source.get("evidenceUrl"):
                st.markdown(f"[Open source]({source['evidenceUrl']})")

# --- Main Page Logic ---
def main():
    city = infer_city_from_overlay(TIFF_FILES, key_prefix="results")
    city_card = city_onboarding_card(city, st.session_state.get("boundary_path"))
    city_name = city_card.get("city_name", "City")
    preferred_overlay = city_preferred_overlay(city)

    render_hero(
        f"{city_name} urban heat overlays",
        "This page brings the city-specific thermal story together: active boundary, spectral overlays, map cue, address lookup, and mitigation recommendations in one place.",
        kicker="Results dashboard",
    )
    display_city_context()
    intro_cols = st.columns([1.15, 0.85])
    with intro_cols[0]:
        if city_card.get("intro_blurb"):
            st.markdown(f"> {city_card['intro_blurb']}")
    focus_hint = city_card.get("focus_hint") or city_focus_hint(city)
    with intro_cols[1]:
        if focus_hint:
            render_card("Map focus", focus_hint)

    labels = [label for _, label, _, _ in TIFF_FILES]
    selected_index = next((idx for idx, label in enumerate(labels) if label == preferred_overlay), 0)
    pane_cols = st.columns([0.72, 1.28], gap="large")
    with pane_cols[0]:
        st.markdown("#### Layer controls")
        selected_overlay = st.selectbox(
            "Select overlay to view:", labels, index=selected_index, key="selected_results_overlay"
        )
        selected_description = next(
            (description for _, label, _, description in TIFF_FILES if label == selected_overlay),
            "",
        )
        st.markdown(f"**Active layer:** {selected_overlay}")
        if selected_description:
            st.caption(selected_description)
        if focus_hint:
            render_card("Map focus", focus_hint)
        render_card(
            "City context",
            f"{city_name} is driving the map center, zoom, preferred layer, and legend palette for this view.",
        )
        st.caption("The map uses the active city boundary and a lightweight legend so the right side stays visually calm.")

    with pane_cols[1]:
        center_lat, center_lon = city_map_center(city)
        m = leafmap.Map(center=[center_lat, center_lon], zoom=city_map_zoom(city), basemap="OpenStreetMap", backend="folium")
        add_city_boundary(m, city)
        for tiff, label, cmap, description in TIFF_FILES:
            if label == selected_overlay:
                add_overlay(m, tiff, label, cmap, description)
                st.markdown(f"### {city_name}: {label}")
                st.markdown(f"<b>{label}:</b> {description}", unsafe_allow_html=True)
                break
        m.add_legend(
            title=f"{city_name} Overlay Legend",
            labels=["Low", "Medium", "High"],
            colors=list(city_legend_colors(city)),
            position="bottomright"
        )
        st.markdown("<div class='premium-divider'></div>", unsafe_allow_html=True)
        try:
            m.to_streamlit(height=760)
        except AttributeError:
            streamlit_folium.folium_static(m, height=760)
    explain_cheeger_and_mitigation()
    address_heat_lookup()
    display_recommendations()

# --- Display Figures with Explanations ---
def display_figures():
    import streamlit as st
    import os
    fig_info = [
        ("fig1.png", "Figure 1: Spectral Gap vs Reliability", "Baseline and intervention scenarios compared on the paper's two operational metrics: diffusion connectivity and cooling-sink reliability."),
        ("fig2.png", "Figure 2: Percolation Phase Scan", "Bond-retention scans show how quickly the raster graph forms a giant connected component under random corridor availability."),
        ("fig3.png", "Figure 3: Cheeger Thermal Bottleneck Priority", "The Fiedler/Cheeger sweep highlights the bottleneck region; brighter overlay intensity means higher priority from heat plus weak cooling access."),
        ("fig4.png", "Figure 4: Cooling Sink Resistance Proxy", "Shortest thermal impedance to cooling sinks is mapped as an effective-resistance-inspired access proxy.")
    ]
    st.markdown("## Figures")
    figure_cols = st.columns(2, gap="large")
    for idx, (fname, title, explanation) in enumerate(fig_info):
        col = figure_cols[idx % 2]
        with col:
            if os.path.exists(fname):
                st.markdown(
                    f"""
                    <div class="premium-card">
                      <h3>{title}</h3>
                      <p>{explanation}</p>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                st.image(fname, use_container_width=True)
            else:
                st.warning(f"Could not load {title}: {fname} not found.")

if __name__ == "__main__" or True:
    main()
    display_figures()
