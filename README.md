# Spectral Urbanism — Interactive Demo App

A user‑friendly demo for the *Spectral Urbanism* framework. It loads LST/NDVI rasters, builds a weighted grid graph, computes spectral metrics (λ₂, Cheeger sweep), a resistance proxy, percolation scan, and a reliability proxy, then renders 4 paper‑style figures.

## Quick start
```bash
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
# (optional) API
uvicorn api.main:app --reload --port 8000
# UI
streamlit run app/Home.py
```

## Project layout
```
spectral-urbanism-app/
├─ app/ (Streamlit UI pages)
├─ api/ (FastAPI stub)
├─ core/ (raster→graph→spectra pipeline)
├─ data/ (put demo GeoTIFFs here)
├─ assets/ (css)
└─ tests/ (pytest)
```

## Docker (single container)
```bash
docker build -t spectral-urbanism-app .
docker run -p 8501:8501 -p 8000:8000 spectral-urbanism-app
```
UI → http://localhost:8501   |   API → http://localhost:8000/docs
