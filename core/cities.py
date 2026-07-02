from __future__ import annotations

from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class CityProfile:
    key: str
    name: str
    default_crs: str = "EPSG:4326"
    map_center_lat: float = 0.0
    map_center_lon: float = 0.0
    map_zoom: int = 11
    preferred_overlay: str = "Cheeger Bottleneck Priority"
    legend_colors: tuple[str, str, str] = ("#440154", "#21918c", "#fde725")
    boundary_candidates: tuple[str, ...] = ()
    demo_notes: str = ""
    requires_uploaded_boundary: bool = False
    planning_cost_multiplier: float = 1.0
    planning_notes: str = ""
    intro_blurb: str = ""
    focus_hint: str = ""

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


_CITY_REGISTRY: dict[str, CityProfile] = {
    "boston": CityProfile(
        key="boston",
        name="Boston",
        default_crs="EPSG:26986",
        map_center_lat=42.3601,
        map_center_lon=-71.0589,
        map_zoom=12,
        preferred_overlay="Cheeger Bottleneck Priority",
        legend_colors=("#2f3b8f", "#3cb7b0", "#ffd166"),
        boundary_candidates=(
            "data/boston_boundary_precise.geojson",
            "data/boston_boundary.geojson",
            "../spectral_urbanism_boston/data/boston_boundary_precise.geojson",
            "../spectral_urbanism_boston/data/boston_boundary.geojson",
        ),
        demo_notes="Boston is the bundled demo city with boundary files already available in the repo.",
        planning_cost_multiplier=1.0,
        planning_notes="Boston uses the baseline planning cost multiplier.",
        intro_blurb="Boston is the bundled reference city. Use it to inspect the thermal network, then compare any other city against the same framework.",
        focus_hint="Look for narrow heat corridors, fragmented canopy, and bottlenecks between dense blocks and larger cooling sinks such as parks, the river edge, and shaded civic corridors.",
    ),
    "new-york-city": CityProfile(
        key="new-york-city",
        name="New York City",
        default_crs="EPSG:2263",
        map_center_lat=40.7128,
        map_center_lon=-74.0060,
        map_zoom=11,
        preferred_overlay="Low Cooling Access Zones",
        legend_colors=("#3f1d7a", "#6c4de6", "#f97316"),
        demo_notes="Upload a boundary GeoJSON to onboard New York City.",
        requires_uploaded_boundary=True,
        planning_cost_multiplier=1.12,
        planning_notes="NYC planning costs are modeled slightly higher to reflect denser, more expensive delivery conditions.",
        intro_blurb="New York City emphasizes dense street networks, constrained rights-of-way, and the value of connecting shaded corridors to limited cooling refuges.",
        focus_hint="Look for street segments where shade breaks down, where cooling refuges are far apart, and where small interventions can stitch together a safer walking network.",
    ),
    "chicago": CityProfile(
        key="chicago",
        name="Chicago",
        default_crs="EPSG:26916",
        map_center_lat=41.8781,
        map_center_lon=-87.6298,
        map_zoom=11,
        preferred_overlay="Resistance Proxy (Ease of Cooling Path)",
        legend_colors=("#0f4c81", "#2a9d8f", "#e9c46a"),
        demo_notes="Upload a boundary GeoJSON to onboard Chicago.",
        requires_uploaded_boundary=True,
        planning_cost_multiplier=0.98,
        planning_notes="Chicago is modeled close to baseline planning cost.",
        intro_blurb="Chicago is a strong example for corridor continuity, neighborhood-scale cooling gaps, and block-by-block resilience planning.",
        focus_hint="Watch for continuity breaks along corridors, especially where a single hot block can interrupt a larger cooling pathway between neighborhoods and lakefront or park access.",
    ),
    "los-angeles": CityProfile(
        key="los-angeles",
        name="Los Angeles",
        default_crs="EPSG:2229",
        map_center_lat=34.0522,
        map_center_lon=-118.2437,
        map_zoom=11,
        preferred_overlay="Resistance Proxy (Ease of Cooling Path)",
        legend_colors=("#4b1d3f", "#c65f5f", "#f4a261"),
        demo_notes="Upload a boundary GeoJSON to onboard Los Angeles.",
        requires_uploaded_boundary=True,
        planning_cost_multiplier=1.08,
        planning_notes="Los Angeles is modeled slightly above baseline for watering and long-distance delivery assumptions.",
        intro_blurb="Los Angeles highlights broad heat exposure, long travel distances to cooling assets, and the importance of shade-first interventions.",
        focus_hint="Focus on long exposed walks, parking-lot heat, and places where shade is missing along the path to transit, parks, or other cooling anchors.",
    ),
    "houston": CityProfile(
        key="houston",
        name="Houston",
        default_crs="EPSG:2278",
        map_center_lat=29.7604,
        map_center_lon=-95.3698,
        map_zoom=11,
        preferred_overlay="Low Cooling Access Zones",
        legend_colors=("#6a040f", "#dc2f02", "#f48c06"),
        demo_notes="Upload a boundary GeoJSON to onboard Houston.",
        requires_uploaded_boundary=True,
        planning_cost_multiplier=0.95,
        planning_notes="Houston is modeled slightly below baseline for planning cost assumptions.",
        intro_blurb="Houston often benefits from low-access zoning, tree placement, and localized cooling anchors across widely distributed neighborhoods.",
        focus_hint="Look for low-access pockets that sit far from strong cooling anchors, then check whether a few well-placed trees or shade structures can connect them to safer routes.",
    ),
    "custom": CityProfile(
        key="custom",
        name="Custom City",
        map_center_lat=42.3601,
        map_center_lon=-71.0589,
        map_zoom=11,
        preferred_overlay="Cheeger Bottleneck Priority",
        legend_colors=("#1f2937", "#4b5563", "#9ca3af"),
        demo_notes="Use this when you want to upload your own city boundary and rasters.",
        requires_uploaded_boundary=True,
        planning_cost_multiplier=1.0,
        intro_blurb="Custom City lets you upload your own boundary and analyze any place with the same spectral urbanism workflow.",
        focus_hint="Start with the uploaded boundary, then look for the biggest gap between hot surfaces and the nearest cooling asset; that gap is usually where the design story begins.",
    ),
}


def normalize_city_key(value: str | None) -> str:
    if not value:
        return "custom"
    normalized = value.strip().lower().replace("_", "-")
    normalized = "-".join(part for part in normalized.split() if part)
    return normalized or "custom"


def list_city_profiles() -> list[CityProfile]:
    return [profile for profile in _CITY_REGISTRY.values() if profile.key != "custom"] + [_CITY_REGISTRY["custom"]]


def get_city_profile(city: str | None) -> CityProfile:
    key = normalize_city_key(city)
    return _CITY_REGISTRY.get(key, CityProfile(key=key, name=key.replace("-", " ").title(), requires_uploaded_boundary=True))


def _candidate_path_objects(city: CityProfile, repo_root: Path | None = None) -> list[Path]:
    roots = [Path.cwd()]
    if repo_root is not None:
        roots.insert(0, repo_root)

    candidates: list[Path] = []
    for candidate in city.boundary_candidates:
        raw = Path(candidate)
        if raw.is_absolute():
            candidates.append(raw)
            continue
        for root in roots:
            candidates.append((root / raw).resolve())
    return candidates


def resolve_boundary_path(
    city: str | None,
    boundary_path: str | None = None,
    *,
    repo_root: Path | None = None,
) -> Path | None:
    if boundary_path:
        candidate = Path(boundary_path).expanduser()
        if not candidate.is_absolute():
            roots = [Path.cwd()]
            if repo_root is not None:
                roots.insert(0, repo_root)
            for root in roots:
                resolved = (root / candidate).resolve()
                if resolved.exists():
                    return resolved
        if candidate.exists():
            return candidate.resolve()

    profile = get_city_profile(city)
    for candidate in _candidate_path_objects(profile, repo_root=repo_root):
        if candidate.exists():
            return candidate
    return None


def city_onboarding_summary(
    city: str | None,
    boundary_path: str | None = None,
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    profile = get_city_profile(city)
    resolved_boundary = resolve_boundary_path(city, boundary_path, repo_root=repo_root)
    return {
        "city": profile.to_dict(),
        "boundary_path": str(resolved_boundary) if resolved_boundary else None,
        "boundary_available": resolved_boundary is not None,
    }


def city_onboarding_card(
    city: str | None,
    boundary_path: str | None = None,
    *,
    repo_root: Path | None = None,
) -> dict[str, object]:
    summary = city_onboarding_summary(city, boundary_path, repo_root=repo_root)
    profile = summary["city"]
    return {
        "city_name": profile.get("name", "Unknown city"),
        "city_key": profile.get("key"),
        "boundary_available": summary["boundary_available"],
        "boundary_path": summary["boundary_path"],
        "boundary_required": bool(profile.get("requires_uploaded_boundary")),
        "planning_multiplier": float(profile.get("planning_cost_multiplier", 1.0)),
        "map_center_lat": float(profile.get("map_center_lat", 0.0)),
        "map_center_lon": float(profile.get("map_center_lon", 0.0)),
        "map_zoom": int(profile.get("map_zoom", 11)),
        "preferred_overlay": profile.get("preferred_overlay") or "Cheeger Bottleneck Priority",
        "legend_colors": tuple(profile.get("legend_colors", ("#440154", "#21918c", "#fde725"))),
        "planning_notes": profile.get("planning_notes") or "",
        "demo_notes": profile.get("demo_notes") or "",
        "intro_blurb": profile.get("intro_blurb") or "",
        "focus_hint": profile.get("focus_hint") or "",
    }


def city_planning_multiplier(city: str | None) -> float:
    return get_city_profile(city).planning_cost_multiplier


def city_map_center(city: str | None) -> tuple[float, float]:
    profile = get_city_profile(city)
    return profile.map_center_lat, profile.map_center_lon


def city_preferred_overlay(city: str | None) -> str:
    return get_city_profile(city).preferred_overlay


def city_map_zoom(city: str | None) -> int:
    return get_city_profile(city).map_zoom


def city_intro_blurb(city: str | None) -> str:
    return get_city_profile(city).intro_blurb


def city_focus_hint(city: str | None) -> str:
    return get_city_profile(city).focus_hint


def city_legend_colors(city: str | None) -> tuple[str, str, str]:
    return get_city_profile(city).legend_colors
