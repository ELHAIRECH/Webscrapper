from functools import lru_cache
from os import getenv

from dotenv import load_dotenv


class Settings:
    def __init__(self) -> None:
        load_dotenv()
        self.serpapi_key = getenv("SERPAPI_KEY", "")
        self.request_timeout_seconds = float(getenv("REQUEST_TIMEOUT_SECONDS", "8"))
        self.batch_delay_seconds = float(getenv("BATCH_DELAY_SECONDS", "1"))
        self.serpapi_language = getenv("SERPAPI_LANGUAGE", "fr")
        self.serpapi_country = getenv("SERPAPI_COUNTRY", "fr")


@lru_cache
def get_settings() -> Settings:
    return Settings()
