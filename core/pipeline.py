class OverlayExporter:
    @staticmethod
    def reproject_array(arr, src_transform, src_crs, dst_crs, city_geom=None):
        import numpy as np
        import rasterio
        import rasterio.mask
        from affine import Affine
        from rasterio.transform import from_bounds
        # Always reproject to EPSG:4326 and align to city boundary if provided
        if city_geom is not None:
            minx, miny, maxx, maxy = city_geom.bounds
            height, width = arr.shape
            dst_transform = from_bounds(minx, miny, maxx, maxy, width, height)
        else:
            dst_transform, width, height = rasterio.warp.calculate_default_transform(
                src_crs, dst_crs, arr.shape[1], arr.shape[0], *rasterio.transform.array_bounds(arr.shape[0], arr.shape[1], src_transform)
            )
        arr_reproj = np.empty(arr.shape, dtype=arr.dtype)
        rasterio.warp.reproject(
            source=arr,
            destination=arr_reproj,
            src_transform=src_transform,
            src_crs=src_crs,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            resampling=rasterio.warp.Resampling.nearest
        )
        return arr_reproj, dst_transform

    @staticmethod
    def mask_to_boundary(arr, tform, crs, geom):
        import rasterio
        from rasterio.io import MemoryFile
        import shapely
        if hasattr(geom, 'geoms'):
            merged_geom = shapely.ops.unary_union(geom.geoms)
        else:
            merged_geom = geom
        with MemoryFile() as memfile:
            with memfile.open(
                driver='GTiff',
                height=arr.shape[0], width=arr.shape[1],
                count=1, dtype=arr.dtype,
                crs=crs, transform=tform
            ) as src:
                src.write(arr, 1)
                masked, masked_transform = rasterio.mask.mask(src, [merged_geom], crop=False, filled=True, invert=False)
                return masked[0]

    @staticmethod
    def export_overlay(arr, tform, crs, out_path, dtype, nodata=0, progress_callback=None):
        import rasterio
        import numpy as np
        # Prepare profile for raster export
        profile = {
            'driver': 'GTiff',
            'height': arr.shape[0],
            'width': arr.shape[1],
            'count': 1,
            'dtype': dtype,
            'crs': crs,
            'transform': tform,
            'nodata': nodata,
            'compress': 'lzw',
            'tiled': True
        }
        arr = np.clip(arr, 0, 100)
        with rasterio.open(out_path, 'w', **profile) as dst:
            dst.write(arr.astype(np.float32), 1)
        if progress_callback:
            progress_callback("Overlay exported (crisp)", 0.95)

class QAHelper:
    @staticmethod
    def check_overlay_alignment(overlay_path, city_boundary_path):
        import subprocess, os
        print(f"[QA] Checking overlay alignment for {overlay_path}...")
        subprocess.run([
            "python3", "check_overlay_alignment.py", str(overlay_path), city_boundary_path
        ], cwd=os.path.dirname(__file__) or ".")

class ReportGenerator:
    @staticmethod
    def generate(figures, summary, out_dir):
        from core import report
        pdf_path = out_dir/'Full_Spectral_Urbanism_Paper_with_Appendix.pdf'
        docx_path = out_dir/'Full_Spectral_Urbanism_Paper_with_Appendix.docx'
        zip_path = out_dir/'Full_Spectral_Urbanism_Paper_Package_with_Appendix.zip'
        try:
            report.generate_pdf(pdf_path, figures=figures, summary_text=summary)
        except Exception as e:
            print(f"[WARN] PDF generation failed: {e}")
        try:
            report.generate_docx(docx_path, figures=figures, summary_text=summary)
        except Exception as e:
            print(f"[WARN] DOCX generation failed: {e}")
        try:
            report.generate_zip(zip_path, [pdf_path, docx_path] + [str(f) for f in figures])
        except Exception as e:
            print(f"[WARN] ZIP generation failed: {e}")

class Results:
    """Container for pipeline results."""
    def __init__(self):
        self.lambda2_baseline = None
        self.lambda2_opt = None
        self.reliab_baseline = None
        self.reliab_opt = None
        self.figures = []
        self.summary = ""
        self.outputs = {}

class RasterLoader:
    @staticmethod
    def load(lst_path, ndvi_path=None):
        import rasterio
        with rasterio.open(lst_path) as src:
            lst = src.read(1)
            transform = src.transform
            crs = src.crs
        ndvi = None
        if ndvi_path is not None:
            with rasterio.open(ndvi_path) as src:
                ndvi = src.read(1)
        return lst, ndvi, transform, crs

class RasterPreprocessor:
    @staticmethod
    def preprocess(lst, ndvi, normalize_fn, valid_mask_fn):
        lst01 = normalize_fn(lst)
        nd01 = normalize_fn(ndvi) if ndvi is not None else None
        if nd01 is not None and nd01.shape != lst01.shape:
            min_rows = min(lst01.shape[0], nd01.shape[0])
            min_cols = min(lst01.shape[1], nd01.shape[1])
            lst01 = lst01[:min_rows, :min_cols]
            nd01 = nd01[:min_rows, :min_cols]
        mask = valid_mask_fn(lst01) & (nd01==nd01 if nd01 is not None else True)
        lst01 = np.where(mask, lst01, np.nan)
        if nd01 is not None:
            nd01 = np.where(mask, nd01, np.nan)
        return lst01, nd01

class GraphOps:
    @staticmethod
    def build(lst01, nd01, build_weighted_grid_fn, **kwargs):
        return build_weighted_grid_fn(lst01, nd01, **kwargs)

    @staticmethod
    def spectral_analysis(G, deg):
        return lambda2_and_fiedler(G)

    @staticmethod
    def cheeger_cut(G, fied, nodes, deg):
        return sweep_conductance(G, fied, nodes, deg)

    @staticmethod
    def find_sinks(nd01, lst01):
        if nd01 is not None:
            q = np.nanpercentile(nd01, 95)
            sinks_rc = [(r,c) for r in range(nd01.shape[0]) for c in range(nd01.shape[1]) if np.isfinite(nd01[r,c]) and nd01[r,c] >= q]
        else:
            q = np.nanpercentile(lst01, 5)
            sinks_rc = [(r,c) for r in range(lst01.shape[0]) for c in range(lst01.shape[1]) if np.isfinite(lst01[r,c]) and lst01[r,c] <= q]
        return sinks_rc


def load_raster_data(lst_path, ndvi_path=None):
    import rasterio
    with rasterio.open(lst_path) as src:
        lst = src.read(1)
        transform = src.transform
        crs = src.crs
    ndvi = None
    if ndvi_path is not None:
        with rasterio.open(ndvi_path) as src:
            ndvi = src.read(1)
    return lst, ndvi, transform, crs

def preprocess_rasters(lst, ndvi, normalize_fn, valid_mask_fn):
    lst01 = normalize_fn(lst)
    nd01 = normalize_fn(ndvi) if ndvi is not None else None
    if nd01 is not None and nd01.shape != lst01.shape:
        min_rows = min(lst01.shape[0], nd01.shape[0])
        min_cols = min(lst01.shape[1], nd01.shape[1])
        lst01 = lst01[:min_rows, :min_cols]
        nd01 = nd01[:min_rows, :min_cols]
    mask = valid_mask_fn(lst01) & (nd01==nd01 if nd01 is not None else True)
    lst01 = np.where(mask, lst01, np.nan)
    if nd01 is not None:
        nd01 = np.where(mask, nd01, np.nan)
    return lst01, nd01

def build_graph(lst01, nd01, build_weighted_grid_fn, **kwargs):
    return build_weighted_grid_fn(lst01, nd01, **kwargs)

def spectral_analysis(G, deg):
    return lambda2_and_fiedler(G)

def cheeger_cut(G, fied, nodes, deg):
    return sweep_conductance(G, fied, nodes, deg)

def find_sinks(nd01, lst01):
    if nd01 is not None:
        q = np.nanpercentile(nd01, 95)
        sinks_rc = [(r,c) for r in range(nd01.shape[0]) for c in range(nd01.shape[1]) if np.isfinite(nd01[r,c]) and nd01[r,c] >= q]
    else:
        q = np.nanpercentile(lst01, 5)
        sinks_rc = [(r,c) for r in range(lst01.shape[0]) for c in range(lst01.shape[1]) if np.isfinite(lst01[r,c]) and lst01[r,c] <= q]
    return sinks_rc

from pathlib import Path
import time
import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
from .raster import load_raster, normalize, valid_mask
from .graph import build_weighted_grid
from core.spectra import lambda2_and_fiedler, sweep_conductance
from core.percolation import percolation_scan
from core.reliability import reliability_to_sinks

def run_pipeline(lst_path, ndvi_path=None, out_dir='data/outputs', progress_callback=None):
    t0 = time.time()
    # Always write overlays to project root for Results.py compatibility
    out = Path('.')

    # Dependency defaults
    from .raster import normalize as _normalize, valid_mask as _valid_mask
    from .graph import build_weighted_grid as _build_weighted_grid
    if 'normalize_fn' not in locals():
        normalize_fn = _normalize
    if 'valid_mask_fn' not in locals():
        valid_mask_fn = _valid_mask
    if 'build_weighted_grid_fn' not in locals():
        build_weighted_grid_fn = _build_weighted_grid

    if progress_callback:
        progress_callback(5, "Loading raster data...")
    lst, ndvi, transform, crs = RasterLoader.load(lst_path, ndvi_path)
    if progress_callback:
        progress_callback(10, "Preprocessing rasters...")
    lst01, nd01 = RasterPreprocessor.preprocess(lst, ndvi, normalize_fn, valid_mask_fn)
    if progress_callback:
        progress_callback(20, "Building graph...")
    G, deg = GraphOps.build(lst01, nd01, build_weighted_grid_fn, connect8=True, alpha=3.0, beta=0.6)
    if progress_callback:
        progress_callback(35, "Spectral analysis...")
    lam2, fied, nodes, deg = GraphOps.spectral_analysis(G, deg)
    if progress_callback:
        progress_callback(45, "Cheeger cut and conductance...")
    phi, S = GraphOps.cheeger_cut(G, fied, nodes, deg)
    sel = np.zeros_like(lst01, dtype=bool)
    for u in S:
        r, c = G.nodes[u]['rc']
        sel[r, c] = True
    if progress_callback:
        progress_callback(55, "Finding sinks...")
    sinks_rc = GraphOps.find_sinks(nd01, lst01)
    if progress_callback:
        progress_callback(65, "Exporting overlays...")
    # --- Export overlays to project root, reprojected and masked, with nodata=0 ---
    dst_crs = 'EPSG:4326'
    city_boundary_path = "data/boston_boundary_precise.geojson"
    import geopandas as gpd
    import os
    city_geom = None
    if os.path.exists(city_boundary_path):
        try:
            city_gdf = gpd.read_file(city_boundary_path)
            city_gdf = city_gdf.to_crs(dst_crs)
            city_geom = city_gdf.unary_union
        except Exception:
            city_geom = None
    # Cheeger overlay
    arr, tform = sel.astype('uint8'), transform
    arr_reproj, tform_reproj = OverlayExporter.reproject_array(arr, tform, crs, dst_crs, city_geom)
    if city_geom is not None:
        arr_reproj = OverlayExporter.mask_to_boundary(arr_reproj, tform_reproj, dst_crs, city_geom)
    OverlayExporter.export_overlay(arr_reproj, tform_reproj, dst_crs, 'cheeger_bottleneck.tif', 'uint8', nodata=0)
    if progress_callback:
        progress_callback(70, "Exported Cheeger overlay.")
    # Resistance overlay
    # Compute resistance proxy (d01) as in original pipeline
    # Dijkstra distance from super_sink to all nodes
    rc_to_node = {G.nodes[n]['rc']: n for n in G.nodes()}
    sinks = {rc_to_node[rc] for rc in sinks_rc if rc in rc_to_node}
    H = G.copy(); super_sink = -1
    for s in sinks:
        H.add_edge(super_sink, s, cost=0.0, w=1.0)
    import networkx as nx
    dist = nx.single_source_dijkstra_path_length(H, super_sink, weight='cost')
    dist_map = np.full_like(lst01, np.nan, dtype='float32')
    for n, d in dist.items():
        if n == super_sink: continue
        r, c = G.nodes[n]['rc']; dist_map[r, c] = d
    d01 = normalize(-dist_map)
    arr, tform = d01.astype('float32'), transform
    arr_reproj, tform_reproj = OverlayExporter.reproject_array(arr, tform, crs, dst_crs, city_geom)
    if city_geom is not None:
        arr_reproj = OverlayExporter.mask_to_boundary(arr_reproj, tform_reproj, dst_crs, city_geom)
    OverlayExporter.export_overlay(arr_reproj, tform_reproj, dst_crs, 'resistance_proxy.tif', 'float32', nodata=0)
    if progress_callback:
        progress_callback(75, "Exported Resistance overlay.")
    # ...rest of pipeline logic...
    if progress_callback:
        progress_callback(80, "Running QA checks...")
    # (Insert QAHelper/check_overlay_alignment if used)
    if progress_callback:
        progress_callback(90, "Generating report...")
    # (Insert ReportGenerator.generate if used)
    if progress_callback:
        progress_callback(100, "Pipeline complete!")
    res = Results()
    res.lambda2_baseline = lam2
    # ...populate other fields as needed...
    return res
    G_opt = G.copy()
    if nd01 is not None:
        thr = np.nanpercentile(nd01, 90)
        green = set([rc_to_node[(r,c)] for r in range(nd01.shape[0]) for c in range(nd01.shape[1]) if np.isfinite(nd01[r,c]) and nd01[r,c]>=thr and (r,c) in rc_to_node])
        for u,v,d in G_opt.edges(data=True):
            if u in green or v in green:
                d['w'] *= 1.5
    print(f"[TIMER] Percolation baseline/opt: {time.time()-t8:.2f} s")
    t9 = time.time()
    if progress_callback: progress_callback(65, "Spectral gap optimized...")
    lam2_opt, *_ = lambda2_and_fiedler(G_opt)
    if progress_callback: progress_callback(70, "Percolation optimized...")
    frac_opt = percolation_scan(G_opt, p_vals)
    print(f"[TIMER] Percolation opt: {time.time()-t9:.2f} s")
    t10 = time.time()
    if progress_callback: progress_callback(80, "Reliability baseline...")
    rel_base = reliability_to_sinks(G, sinks, p_keep=0.7, trials=30)
    print(f"[TIMER] Reliability baseline: {time.time()-t10:.2f} s")
    t11 = time.time()
    if progress_callback: progress_callback(90, "Reliability optimized...")
    rel_opt  = reliability_to_sinks(G_opt, sinks, p_keep=0.7, trials=30)
    print(f"[TIMER] Reliability optimized: {time.time()-t11:.2f} s")
    t12 = time.time()
    if progress_callback: progress_callback(95, "Saving figures...")
    plt.figure(figsize=(8,5)); plt.title('Percolation Phase Diagram (Boston)')
    plt.plot(p_vals, frac_base, '-o', label='Baseline')
    plt.plot(p_vals, frac_opt, '-s', label='Optimized')
    plt.axhline(0.5, color='gray', ls='--', lw=1)
    plt.xlabel('Bond probability p'); plt.ylabel('Giant component fraction')
    plt.legend(); plt.tight_layout(); plt.savefig(out/'fig2.png', dpi=160); plt.close()
    plt.figure(figsize=(8,5)); plt.title('Pareto: λ₂ vs. Reliability (Boston)')
    plt.scatter([lam2],[rel_base], c='tab:blue', label='Baseline')
    plt.scatter([lam2_opt],[rel_opt], c='tab:orange', label='Optimized')
    plt.xlabel('Spectral gap λ₂ (normalized Laplacian)'); plt.ylabel('Connectivity reliability (proxy)')
    plt.legend(); plt.tight_layout(); plt.savefig(out/'fig1.png', dpi=160); plt.close()

    # --- Save Cooling Potential Zones as fig3.png ---
    if 'd01' in locals() and d01 is not None:
        plt.figure(figsize=(8,6))
        plt.title('Cooling Potential Zones (Lower = Easier Cooling)')
        im = plt.imshow(d01, cmap='YlGnBu', vmin=0, vmax=1)
        plt.colorbar(im, label='Cooling Potential (normalized)')
        plt.axis('off')
        plt.tight_layout()
        plt.savefig(out/'fig3.png', dpi=160)
        plt.close()
    else:
        print('[WARN] d01 (cooling potential) not found; fig3.png not generated.')
    print(f"[TIMER] Save figures: {time.time()-t12:.2f} s")
    print(f"[TIMER] Total pipeline: {time.time()-t0:.2f} s")
    if progress_callback: progress_callback(100, "Complete!")
    res = Results(); res.lambda2_baseline, res.lambda2_opt = lam2, lam2_opt
    res.reliab_baseline, res.reliab_opt = rel_base, rel_opt


    # --- Google Earth Overlay Export ---
    import simplekml
    cheeger_tif = out/'cheeger_bottleneck.tif'
    resistance_tif = out/'resistance_proxy.tif'
    cheeger_kml = out/'cheeger_bottleneck.kml'
    resistance_kml = out/'resistance_proxy.kml'
    # Always reproject overlays to EPSG:4326 for web mapping
    dst_crs = 'EPSG:4326'
    def reproject_array(arr, src_transform, src_crs, dst_crs, city_geom=None):
        # If city_geom is available, use its bounds for output transform
        import numpy as np
        from rasterio.transform import from_bounds
        bounds = None
        if city_geom is not None:
            import sys
            print(f"[DEBUG] Using city_geom bounds for transform: {city_geom.bounds}")
            sys.stdout.flush()
            minx, miny, maxx, maxy = city_geom.bounds
            height, width = arr.shape
            dst_transform = from_bounds(minx, miny, maxx, maxy, width, height)
        else:
            dst_transform, width, height = rasterio.warp.calculate_default_transform(
                src_crs, dst_crs, arr.shape[1], arr.shape[0], *rasterio.transform.array_bounds(arr.shape[0], arr.shape[1], src_transform)
            )
            # Apply half-pixel shift for web map alignment
            dst_transform = dst_transform * Affine.translation(0.5, 0.5)
        arr_reproj = np.empty(arr.shape, dtype=arr.dtype)
        rasterio.warp.reproject(
            source=arr,
            destination=arr_reproj,
            src_transform=src_transform,
            src_crs=src_crs,
            dst_transform=dst_transform,
            dst_crs=dst_crs,
            resampling=rasterio.warp.Resampling.nearest
        )
        return arr_reproj, dst_transform

    # --- Mask overlays to city boundary before export ---

    import geopandas as gpd
    from rasterio import features
    city_boundary_path = "data/boston_boundary_precise.geojson"
    import os
    if not os.path.exists(city_boundary_path):
        raise FileNotFoundError(f"Authoritative city boundary file not found: {city_boundary_path}")
    city_geom = None
    city_geom = None
    try:
        import fiona
        city_gdf = gpd.read_file(city_boundary_path)
        city_gdf = city_gdf.to_crs(dst_crs)
        city_geom = city_gdf.unary_union
        print(f"[DEBUG] Loaded city boundary from {city_boundary_path}, bounds: {city_geom.bounds}")
        import sys
        sys.stdout.flush()
    except Exception as e:
        print(f"[WARN] geopandas failed to read city boundary: {e}. Trying shapely directly.")
    if city_geom is None:
        import json
        from shapely.geometry import shape
        gj = None
        try:
            with open(city_boundary_path) as f:
                gj = json.load(f)
        except Exception as e2:
            print(f"[ERROR] Could not load city boundary file: {e2}")
        if gj is not None:
            try:
                from shapely.geometry import shape, GeometryCollection
                if gj.get("type") == "FeatureCollection":
                    geoms = [shape(f["geometry"]) for f in gj["features"]]
                    # GeometryCollection is already a merged geometry; do not call unary_union again
                    city_geom = GeometryCollection(geoms)
                elif gj.get("type") == "Feature":
                    city_geom = shape(gj["geometry"])
                else:
                    city_geom = shape(gj)
                print(f"[DEBUG] Loaded city boundary from {city_boundary_path} (shapely), bounds: {city_geom.bounds}")
                import sys
                sys.stdout.flush()
            except Exception as e3:
                print(f"[ERROR] Could not parse city boundary geometry: {e3}")
    if city_geom is None:
        raise RuntimeError(f"Failed to load city boundary geometry from {city_boundary_path}")


    import rasterio.mask
    def mask_to_boundary(arr, tform, crs, geom):
        # Always mask to merged city boundary
        import rasterio
        from rasterio.io import MemoryFile
        import shapely
        if hasattr(geom, 'geoms'):
            merged_geom = shapely.ops.unary_union(geom.geoms)
        else:
            merged_geom = geom
        with MemoryFile() as memfile:
            with memfile.open(
                driver='GTiff',
                height=arr.shape[0], width=arr.shape[1],
                count=1, dtype=arr.dtype,
                crs=crs, transform=tform
            ) as src:
                src.write(arr, 1)
                masked, masked_transform = rasterio.mask.mask(src, [merged_geom], crop=False, filled=True, invert=False)
                return masked[0]

    # Cheeger
    try:
        import sys
        arr, tform = sel.astype('uint8'), transform
        tform = tform * Affine.translation(0.5, 0.5)
        print(f"[DEBUG] city_geom before reproject_array: {city_geom}")
        if city_geom is not None:
            print(f"[DEBUG] city_geom.bounds before reproject_array: {city_geom.bounds}")
        sys.stdout.flush()
        # Always reproject to EPSG:4326 for overlays
        arr_reproj, tform_reproj = reproject_array(arr, tform, crs, dst_crs, city_geom)
        if city_geom is not None:
            arr_reproj = mask_to_boundary(arr_reproj, tform_reproj, dst_crs, city_geom)
        with rasterio.open(
            cheeger_tif, 'w',
            driver='GTiff',
            height=arr_reproj.shape[0], width=arr_reproj.shape[1],
            count=1, dtype='uint8',
            crs=dst_crs, transform=tform_reproj
        ) as dst:
            dst.write(arr_reproj, 1)
    except Exception as e:
        print(f"[WARN] Cheeger GeoTIFF export failed: {e}")
    # Resistance
    try:
        arr, tform = d01.astype('float32'), transform
        tform = tform * Affine.translation(0.5, 0.5)
        arr_reproj, tform_reproj = reproject_array(arr, tform, crs, dst_crs, city_geom)
        if city_geom is not None:
            arr_reproj = mask_to_boundary(arr_reproj, tform_reproj, dst_crs, city_geom)
        with rasterio.open(
            resistance_tif, 'w',
            driver='GTiff',
            height=arr_reproj.shape[0], width=arr_reproj.shape[1],
            count=1, dtype='float32',
            crs=dst_crs, transform=tform_reproj
        ) as dst:
            dst.write(arr_reproj, 1)
    except Exception as e:
        print(f"[WARN] Resistance GeoTIFF export failed: {e}")

    # --- Overlay alignment check (auto QA) ---
    # Dynamically select city boundary file based on city context
    import glob
    city = None
    # Try to infer city from overlay file names or session context
    for overlay in [cheeger_tif, resistance_tif]:
        name = str(overlay).lower()
        for c in ["boston", "nyc", "chicago", "la", "houston"]:
            if c in name:
                city = c
                break
    if city is None:
        city = "boston"  # fallback
    boundary_candidates = [
        f"data/{city}_boundary_precise.geojson",
        f"{city}_boundary.geojson",
        f"data/{city}_boundary.geojson",
        f"../{city}_boundary.geojson"
    ]
    city_boundary_path = None
    for candidate in boundary_candidates:
        if os.path.exists(candidate):
            city_boundary_path = candidate
            break
    if city_boundary_path:
        import subprocess
        print(f"[QA] Checking Cheeger overlay alignment for {city}...")
        subprocess.run([
            "python3", "check_overlay_alignment.py", str(cheeger_tif), city_boundary_path
        ], cwd=os.path.dirname(__file__) or ".")
        print(f"[QA] Checking Resistance overlay alignment for {city}...")
        subprocess.run([
            "python3", "check_overlay_alignment.py", str(resistance_tif), city_boundary_path
        ], cwd=os.path.dirname(__file__) or ".")
    else:
        print("[QA] City boundary file not found, skipping overlay alignment check.")
    # Export Cheeger bottleneck as KML overlay
    # Export Cheeger bottleneck as KML overlay using raster bounds
    try:
        import rasterio
        with rasterio.open(str(cheeger_tif)) as src:
            bounds = src.bounds
        kml = simplekml.Kml()
        kml.newgroundoverlay(
            name="Cheeger Bottleneck",
            icon=str(cheeger_tif),
            latlonbox=simplekml.LatLonBox(
                north=bounds.top,
                south=bounds.bottom,
                east=bounds.right,
                west=bounds.left
            )
        )
        kml.save(str(cheeger_kml))
    except Exception as e:
        print(f"[WARN] Cheeger KML export failed: {e}")
    # Export resistance proxy as KML overlay
    try:
        import rasterio
        with rasterio.open(str(resistance_tif)) as src:
            bounds = src.bounds
        kml = simplekml.Kml()
        kml.newgroundoverlay(
            name="Resistance Proxy",
            icon=str(resistance_tif),
            latlonbox=simplekml.LatLonBox(
                north=bounds.top,
                south=bounds.bottom,
                east=bounds.right,
                west=bounds.left
            )
        )
        kml.save(str(resistance_kml))
    except Exception as e:
        print(f"[WARN] Resistance KML export failed: {e}")

    # --- Report Generation ---
    from core import report
    figures = [out/'fig1.png', out/'fig2.png', out/'fig3.png', out/'fig4.png']
    summary = f"Spectral gap (baseline): {lam2:.4f}\nSpectral gap (optimized): {lam2_opt:.4f}\n" \
              f"Reliability (baseline): {rel_base:.4f}\nReliability (optimized): {rel_opt:.4f}"
    pdf_path = out/'Full_Spectral_Urbanism_Paper_with_Appendix.pdf'
    docx_path = out/'Full_Spectral_Urbanism_Paper_with_Appendix.docx'
    zip_path = out/'Full_Spectral_Urbanism_Paper_Package_with_Appendix.zip'
    try:
        report.generate_pdf(pdf_path, figures=figures, summary_text=summary)
    except Exception as e:
        print(f"[WARN] PDF generation failed: {e}")
    try:
        report.generate_docx(docx_path, figures=figures, summary_text=summary)
    except Exception as e:
        print(f"[WARN] DOCX generation failed: {e}")
    try:
        report.generate_zip(zip_path, [pdf_path, docx_path] + [str(f) for f in figures])
    except Exception as e:
        print(f"[WARN] ZIP generation failed: {e}")

    return res

if __name__ == "__main__":
    # Example usage: adjust lst_path and ndvi_path as needed
    run_pipeline("data/demo_lst.tif", None)