import argparse

import pandas as pd

from app.config import get_settings
from app.scraper import CompanyEnricher


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Enrich a company CSV file.")
    parser.add_argument("--input", required=True, help="Input CSV path.")
    parser.add_argument("--output", required=True, help="Output CSV path.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    dataframe = pd.read_csv(args.input)
    enricher = CompanyEnricher(get_settings())
    enriched = enricher.enrich_dataframe(dataframe)
    enriched.to_csv(args.output, index=False)
    print(f"Enriched data written to {args.output}")


if __name__ == "__main__":
    main()
