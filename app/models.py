from pydantic import BaseModel, Field


class CompanyInput(BaseModel):
    entreprise: str = Field(..., min_length=1, examples=["Example SAS"])
    code_postal: str = Field(..., min_length=2, examples=["75001"])
    adresse: str | None = Field(default=None, examples=["1 rue de Rivoli, 75001 Paris"])
    email: str | None = Field(default=None, examples=["contact@example.fr"])


class EnrichmentResult(BaseModel):
    entreprise: str
    code_postal: str
    adresse: str | None = None
    site_internet: str | None = None
    telephone: str | None = None
    email: str | None = None
    source_enrichissement: str | None = None
    confiance_score: float
