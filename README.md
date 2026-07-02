
# Spectral Urbanism App

An interactive, user-friendly demo for the **Spectral Urbanism** framework. This app enables:

- Loading and visualizing LST/NDVI raster data
- Building weighted grid graphs from geospatial rasters
- Computing advanced spectral metrics (λ₂, Cheeger sweep)
- Resistance and reliability proxy calculations
- Percolation scan analysis
- Rendering publication-quality figures
- Vector Cheeger bottleneck and low-cooling-access overlays for street-scale interpretation
- OpenStreetMap address lookup for site-specific heat mitigation guidance
- Budget-aware mitigation planning with a source-anchored intervention cost catalog
- City-aware planning profiles so Boston, NYC, Chicago, LA, Houston, and custom cities can share the same flow
- Custom city boundary upload for onboarding new places without editing the code
- Shared onboarding summary cards so the Data and Results pages explain the active city the same way

---

## 🚀 Quick Start

```bash
# Create and activate a virtual environment.
# Python 3.11 is recommended for the pinned scientific stack.
/opt/homebrew/bin/python3.11 -m venv .venv && source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# (Optional) Run the API
uvicorn api.main:app --reload --port 8000

# Launch the Streamlit UI
python -m streamlit run Home.py
```

---

## Reading the Results

The Results page contains three map signals:

- **Cheeger Bottleneck Priority**: a vector corridor showing the cut where the cooling network is structurally weakest. Orange/yellow features are the highest-priority bottleneck cells; red is medium-high; purple is lower priority within the bottleneck. The rectangular/boxy appearance comes from raster grid cells converted to vector polygons.
- **Resistance Proxy**: a continuous raster surface showing modeled access to cooling sinks. Brighter values mean cooling is easier to reach; darker values mean cooling access is weaker.
- **Low Cooling Access Zones**: vector polygons extracted from the darkest resistance areas. These are stable, clickable planning zones for street-level review.
- **Budget planning**: the app now turns ranked mitigation recommendations into a budget-aware action list and an exhaustive estimate, using the source-anchored intervention cost catalog in `data/intervention_unit_costs.json`.

For mitigation, prioritize places where **Cheeger priority is high** and **cooling access is low**. These locations are candidates for continuous street-tree canopy, shade structures, planted corridors, cool pavement, pocket parks, and links to nearby parks, waterfront edges, or canopy-rich streets.

Detailed interpretation is in [docs/results_interpretation.md](docs/results_interpretation.md).

---

## 🗂️ Project Structure

```
spectral-urbanism-app/
├── app/        # Streamlit UI pages
├── api/        # FastAPI backend
├── core/       # Core pipeline: raster → graph → spectra
├── data/       # Demo GeoTIFFs and geojsons
├── assets/     # CSS and static assets
├── pages/      # Additional Streamlit pages
├── tests/      # Pytest unit tests
└── ...         # HTML demos, Dockerfile, etc.
```

---

## 🐳 Docker (Single Container)

```bash
docker build -t spectral-urbanism-app .
docker run -p 8501:8501 -p 8000:8000 spectral-urbanism-app
```

- UI: [http://localhost:8501](http://localhost:8501)
- API: [http://localhost:8000/docs](http://localhost:8000/docs)

---

## 📦 Features

- Modern Python packaging (.venv, requirements.txt, .gitignore for venv)
- Clean separation of UI, API, and core logic
- Ready for local development or containerized deployment
- Example data and figures included for quick experimentation

---

## 📝 Repository Status

- All virtual environments (venv, .venv) and binaries are git-ignored
- No sensitive or large data files are tracked
- To contribute, fork and submit a pull request
- Living implementation log: [docs/IMPLEMENTATION_STATUS.md](docs/IMPLEMENTATION_STATUS.md)

---

## 📄 License

MIT License © 2026 aartisr
