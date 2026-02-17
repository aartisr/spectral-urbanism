
# Spectral Urbanism App

An interactive, user-friendly demo for the **Spectral Urbanism** framework. This app enables:

- Loading and visualizing LST/NDVI raster data
- Building weighted grid graphs from geospatial rasters
- Computing advanced spectral metrics (λ₂, Cheeger sweep)
- Resistance and reliability proxy calculations
- Percolation scan analysis
- Rendering publication-quality figures

---

## 🚀 Quick Start

```bash
# Create and activate a virtual environment
python -m venv .venv && source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# (Optional) Run the API
uvicorn api.main:app --reload --port 8000

# Launch the Streamlit UI
streamlit run app/Home.py
```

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

---

## 📄 License

MIT License © 2026 aartisr
