# Webscrapper API

FastAPI service that enriches French company records with a website, email, phone number, source, and confidence score using SerpAPI search results.

## Setup

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `.env` and set `SERPAPI_KEY`.

## Run

```powershell
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000/docs` for the interactive API docs.

## Endpoints

- `GET /health` checks service status and whether the SerpAPI key is configured.
- `POST /enrich` enriches one company record.
- `POST /enrich-file` accepts a CSV upload and returns an enriched CSV.

Expected CSV columns:

- `Entreprise`
- `Code postal`

Optional columns:

- `adresse`
- `email`

## CLI

```powershell
python scrapper.py --input "data/input.csv" --output "data/output.csv"
```
