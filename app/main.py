from io import BytesIO

import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import Response

from app.config import get_settings
from app.models import CompanyInput, EnrichmentResult
from app.scraper import (
    CompanyEnricher,
    CompanyRecord,
    ScraperConfigurationError,
    dataframe_to_csv_bytes,
)


app = FastAPI(
    title="Webscrapper API",
    version="1.0.0",
    description="Enrich French company records with website, email, phone, source, and confidence score.",
)


def get_enricher() -> CompanyEnricher:
    try:
        return CompanyEnricher(get_settings())
    except ScraperConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/health")
def health() -> dict[str, object]:
    settings = get_settings()
    return {"status": "ok", "serpapi_configured": bool(settings.serpapi_key)}


@app.post("/enrich", response_model=EnrichmentResult)
async def enrich_company(payload: CompanyInput) -> dict[str, object]:
    enricher = get_enricher()
    record = CompanyRecord(
        entreprise=payload.entreprise,
        code_postal=payload.code_postal,
        adresse=payload.adresse,
        email=payload.email,
    )
    return await run_in_threadpool(enricher.enrich_record, record)


@app.post("/enrich-file")
async def enrich_file(file: UploadFile = File(...)) -> Response:
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Upload a CSV file.")

    content = await file.read()
    try:
        dataframe = pd.read_csv(BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Could not read CSV file.") from exc

    enricher = get_enricher()
    try:
        enriched = await run_in_threadpool(enricher.enrich_dataframe, dataframe)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    csv_bytes = dataframe_to_csv_bytes(enriched)
    return Response(
        content=csv_bytes,
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="entreprises_enrichies.csv"'},
    )
