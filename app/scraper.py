import re
import time
from dataclasses import dataclass
from io import StringIO

import pandas as pd
import phonenumbers
import requests
from bs4 import BeautifulSoup
from serpapi import GoogleSearch

from app.config import Settings


USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0 Safari/537.36"
)


class ScraperConfigurationError(RuntimeError):
    pass


@dataclass
class CompanyRecord:
    entreprise: str
    code_postal: str
    adresse: str | None = None
    email: str | None = None


def clean_address(address: object) -> object:
    if not isinstance(address, str):
        return address

    cleaned = address.strip()
    cleaned = re.sub(r"\s+", " ", cleaned)
    cleaned = cleaned.replace(",", "")
    cleaned = cleaned.upper()
    return re.sub(r"\b(\d{4})\b", r"0\1", cleaned)


def extract_email(text: str) -> str | None:
    emails = re.findall(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}", text)
    return emails[0] if emails else None


def extract_phone(text: str) -> str | None:
    matches = re.findall(r"(0\d(?:[\s\.-]?\d{2}){4})", text)
    return matches[0] if matches else None


def validate_email(email: str | None) -> str | None:
    if not email:
        return None

    pattern = r"^[\w\.-]+@[\w\.-]+\.\w+$"
    return email if re.match(pattern, email) else None


def validate_url(url: str | None) -> str | None:
    if url and url.startswith(("http://", "https://")):
        return url
    return None


def validate_phone(phone: str | None) -> str | None:
    if not phone:
        return None

    try:
        parsed = phonenumbers.parse(phone, "FR")
        if phonenumbers.is_valid_number(parsed):
            return phonenumbers.format_number(
                parsed,
                phonenumbers.PhoneNumberFormat.INTERNATIONAL,
            )
    except phonenumbers.NumberParseException:
        return None

    return None


def confidence_score(found: dict[str, str | None]) -> float:
    score = 0.0

    if found.get("website"):
        score += 0.4
    if found.get("phone"):
        score += 0.3
    if found.get("email"):
        score += 0.3

    return round(score, 2)


class CompanyEnricher:
    def __init__(self, settings: Settings) -> None:
        if not settings.serpapi_key:
            raise ScraperConfigurationError("SERPAPI_KEY is required.")

        self.settings = settings
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": USER_AGENT})

    def search_web(self, query: str) -> list[str]:
        params = {
            "q": query,
            "hl": self.settings.serpapi_language,
            "gl": self.settings.serpapi_country,
            "api_key": self.settings.serpapi_key,
        }

        results = GoogleSearch(params).get_dict()
        return [
            result["link"]
            for result in results.get("organic_results", [])
            if result.get("link")
        ]

    def scrape_website(self, url: str) -> tuple[str | None, str | None]:
        try:
            response = self.session.get(
                url,
                timeout=self.settings.request_timeout_seconds,
            )
            response.raise_for_status()
        except requests.RequestException:
            return None, None

        soup = BeautifulSoup(response.text, "html.parser")
        text = soup.get_text(" ", strip=True)
        return extract_email(text), extract_phone(text)

    def enrich_record(self, record: CompanyRecord) -> dict[str, object]:
        query = f"{record.entreprise} {record.code_postal}"
        website = None
        phone = None
        email = validate_email(record.email)
        source = None

        results = self.search_web(query)

        for url in results:
            if any(blocked in url.lower() for blocked in ("linkedin", "facebook")):
                continue

            website = validate_url(url)
            if website:
                source = (
                    "Annuaire Entreprises"
                    if "annuaire-entreprises.data.gouv.fr" in url.lower()
                    else "Google Search"
                )
                break

        if website:
            email_found, phone_found = self.scrape_website(website)
            email = email or validate_email(email_found)
            phone = validate_phone(phone_found)

        found = {"website": website, "phone": phone, "email": email}

        return {
            "entreprise": record.entreprise,
            "code_postal": record.code_postal,
            "adresse": clean_address(record.adresse),
            "site_internet": website,
            "telephone": phone,
            "email": email,
            "source_enrichissement": source,
            "confiance_score": confidence_score(found),
        }

    def enrich_dataframe(self, dataframe: pd.DataFrame) -> pd.DataFrame:
        missing_columns = {"Entreprise", "Code postal"} - set(dataframe.columns)
        if missing_columns:
            missing = ", ".join(sorted(missing_columns))
            raise ValueError(f"Missing required columns: {missing}")

        enriched_rows = []
        for _, row in dataframe.iterrows():
            email = row.get("email")
            if pd.isna(email):
                email = None

            address = row.get("adresse")
            if pd.isna(address):
                address = None

            record = CompanyRecord(
                entreprise=str(row["Entreprise"]),
                code_postal=str(row["Code postal"]),
                adresse=address,
                email=email,
            )
            enriched = self.enrich_record(record)
            combined = row.to_dict()
            combined.update(
                {
                    "Site Internet": enriched["site_internet"],
                    "Téléphone": enriched["telephone"],
                    "email": enriched["email"],
                    "source_enrichissement": enriched["source_enrichissement"],
                    "confiance_score": enriched["confiance_score"],
                }
            )
            if "adresse" in combined:
                combined["adresse"] = clean_address(combined["adresse"])
            enriched_rows.append(combined)
            time.sleep(self.settings.batch_delay_seconds)

        return pd.DataFrame(enriched_rows)


def dataframe_to_csv_bytes(dataframe: pd.DataFrame) -> bytes:
    buffer = StringIO()
    dataframe.to_csv(buffer, index=False)
    return buffer.getvalue().encode("utf-8")
