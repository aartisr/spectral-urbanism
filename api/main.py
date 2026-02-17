
from fastapi import FastAPI
from pydantic import BaseModel

app = FastAPI(title="Spectral Urbanism API")

class AnalyzeRequest(BaseModel):
    connect8: bool = True
    run_cheeger: bool = True
    run_resistance: bool = True
    run_perc: bool = True
    run_reliability: bool = True

@app.get("/")
async def root():
    return {"status": "ok"}

@app.post("/analyze")
async def analyze(req: AnalyzeRequest):
    # TODO: call core.* functions; stubbed for now
    return {"lambda2": 7.3e-5, "reliability": 0.72}
