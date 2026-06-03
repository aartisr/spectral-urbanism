
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Spectral Urbanism API")

class AnalyzeRequest(BaseModel):
    lst_path: str = "data/demo_lst.tif"
    ndvi_path: str | None = "data/demo_ndvi.tif"
    connect8: bool = True
    alpha: float = 3.0
    beta: float = 0.6
    run_cheeger: bool = True
    run_resistance: bool = True
    run_perc: bool = True
    run_reliability: bool = True

@app.get("/")
async def root():
    return {"status": "ok"}

@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    from core.pipeline import run_pipeline

    res = run_pipeline(
        req.lst_path,
        req.ndvi_path,
        out_dir=".",
        connect8=req.connect8,
        alpha=req.alpha,
        beta=req.beta,
    )
    return {
        "lambda2_baseline": res.lambda2_baseline,
        "lambda2_intervention": res.lambda2_opt,
        "conductance_baseline": res.phi_baseline,
        "conductance_intervention": res.phi_opt,
        "reliability_baseline": res.reliab_baseline,
        "reliability_intervention": res.reliab_opt,
        "outputs": {key: str(value) for key, value in res.outputs.items()},
    }
