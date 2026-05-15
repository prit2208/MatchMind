"""Download EPL season CSVs from football-data.co.uk.

This is a convenience wrapper. football-data.co.uk publishes one CSV per
season at predictable URLs:
    https://www.football-data.co.uk/mmz4281/<YY1><YY2>/E0.csv
e.g. the 2023/24 season is at  .../mmz4281/2324/E0.csv

Usage:
    python -m scripts.download_data --seasons 2122 2223 2324 2425 --out app/data
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import httpx

BASE_URL = "https://www.football-data.co.uk/mmz4281/{season}/E0.csv"

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
}


def download_season(season: str, out_dir: Path) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    url = BASE_URL.format(season=season)
    dest = out_dir / f"E0_{season}.csv"
    print(f"  -> {url}")
    with httpx.Client(timeout=60, follow_redirects=True,
                      headers=DEFAULT_HEADERS) as client:
        r = client.get(url)
        r.raise_for_status()
    dest.write_bytes(r.content)
    print(f"     saved to {dest} ({len(r.content):,} bytes)")
    return dest


def main() -> None:
    parser = argparse.ArgumentParser(description="Download EPL season CSVs")
    parser.add_argument(
        "--seasons",
        nargs="+",
        default=["2122", "2223", "2324", "2425"],
        help="Season codes in YYYY format (e.g. 2324 = 2023/24 season)",
    )
    parser.add_argument("--out", default="app/data", help="Output directory")
    args = parser.parse_args()

    out_dir = Path(args.out)
    print(f"Downloading {len(args.seasons)} season(s) to {out_dir} ...")
    for season in args.seasons:
        try:
            download_season(season, out_dir)
        except httpx.HTTPError as e:
            print(f"  ! {season}: {e}", file=sys.stderr)
    print("Done.")


if __name__ == "__main__":
    main()
