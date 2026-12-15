"""Web API + user interface for the fraudulent job posting detector (Group G05)."""
import io
import json
from contextlib import asynccontextmanager
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .model_service import service

STATIC = Path(__file__).resolve().parent / "static"
MAX_BATCH_ROWS = 300


@asynccontextmanager
async def lifespan(_: FastAPI):
    service.load()
    yield


app = FastAPI(title="Fake Job Posting Detector - G05", version="1.0", lifespan=lifespan)


class JobPosting(BaseModel):
    title: str = Field("", max_length=500)
    location: str = Field("", max_length=300)
    department: str = Field("", max_length=300)
    salary_range: str = Field("", max_length=100)
    company_profile: str = Field("", max_length=20000)
    description: str = Field("", max_length=40000)
    requirements: str = Field("", max_length=20000)
    benefits: str = Field("", max_length=20000)
    employment_type: str = ""
    required_experience: str = ""
    required_education: str = ""
    industry: str = ""
    function: str = ""
    has_company_logo: bool = False
    has_questions: bool = False
    telecommuting: bool = False


def _require_model():
    if not service.ready:
        raise HTTPException(status_code=503, detail=f"Model not loaded: {service.error}")


@app.get("/api/health")
def health():
    return {"status": "ok" if service.ready else "model_not_loaded", "error": service.error}


@app.get("/api/info")
def info():
    _require_model()
    return service.info


@app.get("/api/examples")
def examples():
    return json.loads((STATIC / "examples.json").read_text(encoding="utf-8"))


@app.post("/api/predict")
def predict(posting: JobPosting):
    _require_model()
    data = posting.model_dump()
    if not (data["title"].strip() or data["description"].strip()):
        raise HTTPException(status_code=422, detail="Write at least a title or a description.")
    return service.predict(data)


@app.post("/api/explain")
def explain(posting: JobPosting):
    _require_model()
    return service.explain(posting.model_dump())


@app.post("/api/predict-csv")
async def predict_csv(file: UploadFile = File(...)):
    """Upload a CSV with the dataset's columns; get it back with predictions added."""
    _require_model()
    try:
        df = pd.read_csv(io.BytesIO(await file.read()))
    except Exception:
        raise HTTPException(status_code=400, detail="Could not read the file as CSV.")
    if "title" not in df.columns and "description" not in df.columns:
        raise HTTPException(status_code=400, detail="The CSV needs at least a 'title' or 'description' column.")
    df = df.head(MAX_BATCH_ROWS)
    results = service.predict_many(df.to_dict(orient="records"))
    df["fraud_probability"] = [r["fraud_probability"] for r in results]
    df["prediction"] = [r["label"] for r in results]
    df["action"] = [r["action"] for r in results]
    buf = io.StringIO()
    df.to_csv(buf, index=False)
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=predictions.csv"},
    )


@app.get("/favicon.ico", include_in_schema=False)
def favicon():
    return FileResponse(STATIC / "favicon.svg", media_type="image/svg+xml")


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html")


app.mount("/static", StaticFiles(directory=STATIC), name="static")
