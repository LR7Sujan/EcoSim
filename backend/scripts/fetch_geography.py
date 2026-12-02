"""Fetch the official Census workbooks and a dated archive of official LGD exports."""

import argparse
import json
import shutil
from pathlib import Path
from urllib.request import urlopen

from .import_geography import LGD_TABLES

ARCHIVE_INDEX = "https://ramseraph.github.io/opendata/lgd/data/metadata.json"
CENSUS_CODES = "https://censusindia.gov.in/nada/index.php/catalog/42648/download/46323/PC11_TV_DIR.xlsx"


def download(url: str, path: Path):
    temporary = path.with_suffix(path.suffix + ".part")
    try:
        with urlopen(url, timeout=90) as response, temporary.open("wb") as output:
            shutil.copyfileobj(response, output)
        temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    folder = args.directory
    folder.mkdir(parents=True, exist_ok=True)
    download(ARCHIVE_INDEX, folder / "meta")
    manifest = json.loads((folder / "meta").read_text(encoding="utf-8"))
    for table in LGD_TABLES:
        download(manifest["datasets"][table]["daily"]["file"]["url"], folder / table)
    download(CENSUS_CODES, folder / "census-codes.xlsx")


if __name__ == "__main__":
    main()
