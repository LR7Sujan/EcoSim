import csv
import io
import json
import math
import re
from pathlib import Path
from tempfile import NamedTemporaryFile
from threading import Lock
from typing import Literal
from urllib.parse import urlsplit

import pandas as pd
from pydantic import BaseModel

Indicator = Literal["temperature", "rainfall", "forest_cover"]
Quality = Literal["verified", "derived", "demonstration", "unverified"]
RULES = {"temperature": ("°C", -100, 100), "rainfall": ("mm", 0, 100_000),
         "forest_cover": ("%", 0, 100)}
REQUIRED = ("region", "indicator", "value", "unit", "observation_period",
            "source", "data_quality", "notes")
OPTIONAL = ("source_url", "scope")
COLUMNS = REQUIRED + OPTIONAL
MAX_BYTES = 1024 * 1024
MAX_ROWS = 5000


class Region(BaseModel):
    id: str
    name: str
    state: str
    country: str


class Record(BaseModel):
    region: str
    indicator: Indicator
    value: float
    unit: str
    observation_period: str
    source: str
    data_quality: Quality
    notes: str
    source_url: str = ""
    scope: str = ""

    @property
    def key(self) -> tuple[str, str, str]:
        return self.region, self.indicator, self.observation_period


class Baseline(BaseModel):
    region: Region
    baseline: dict[Indicator, Record]
    records: list[Record]


class DatasetError(ValueError):
    pass


def parse_csv(payload: bytes, regions: dict[str, Region], *, allow_empty: bool = False) -> list[Record]:
    if len(payload) > MAX_BYTES:
        raise DatasetError("CSV exceeds the 1 MiB limit.")
    try:
        reader = csv.reader(io.StringIO(payload.decode("utf-8-sig"), newline=""), strict=True)
        header = next(reader, [])
        if len(header) != len(set(header)) or not set(REQUIRED) <= set(header) <= set(COLUMNS):
            raise DatasetError("CSV must contain the eight required columns and may include source_url and scope.")
        rows = []
        for cells in reader:
            if not cells:
                continue
            if len(cells) != len(header):
                raise DatasetError(f"Line {reader.line_num}: column count does not match the header.")
            if len(rows) >= MAX_ROWS:
                raise DatasetError("CSV exceeds the 5,000 record limit.")
            rows.append(dict(zip(header, map(str.strip, cells)), line=reader.line_num))
    except (UnicodeError, csv.Error) as exc:
        raise DatasetError("Use a well-formed UTF-8 CSV file.") from exc

    if not rows:
        if allow_empty:
            return []
        raise DatasetError("CSV contains no observations.")
    frame = pd.DataFrame(rows)
    frame["numeric"] = pd.to_numeric(frame["value"], errors="coerce")
    records = []
    seen = set()
    for row in frame.to_dict(orient="records"):
        try:
            record = validate_row(row, regions)
        except (ValueError, TypeError) as exc:
            raise DatasetError(f"Line {row['line']}: {exc}") from exc
        if record.key in seen:
            raise DatasetError(f"Line {row['line']}: duplicate region, indicator and observation period.")
        records.append(record)
        seen.add(record.key)
    return records


def validate_row(row: dict, regions: dict[str, Region]) -> Record:
    if row["region"] not in regions:
        raise DatasetError("Region ID is not in the region catalog.")
    if row["indicator"] not in RULES:
        raise DatasetError("Indicator must be temperature, rainfall or forest_cover.")
    unit, minimum, maximum = RULES[row["indicator"]]
    if row["unit"] != unit:
        raise DatasetError(f"Expected unit {unit} for {row['indicator']}.")
    value = row["numeric"]
    if not math.isfinite(value) or not minimum <= value <= maximum:
        raise DatasetError(f"Value must be a finite number between {minimum} and {maximum}.")
    quality, period = row["data_quality"], row["observation_period"]
    if quality not in {"verified", "derived", "demonstration", "unverified"}:
        raise DatasetError("Data quality must be verified, derived, demonstration or unverified.")
    if quality == "demonstration":
        if period != "N/A":
            raise DatasetError("Demonstration records must use N/A as their period.")
    elif not re.fullmatch(r"[1-9]\d{3}(?:-[1-9]\d{3})?", period, flags=re.ASCII) or period[:4] > period[-4:]:
        raise DatasetError("Observation period must be YYYY or YYYY-YYYY in chronological order.")
    if not row["source"]:
        raise DatasetError("Source is required.")
    for field in ("source", "notes", *OPTIONAL):
        item = row.get(field, "")
        if len(item) > 1000 or item.startswith(("=", "+", "-", "@")) or any(ord(char) < 32 for char in item):
            raise DatasetError(f"{field} contains unsafe or overlong text.")
    url = row.get("source_url", "")
    if url:
        parsed = urlsplit(url)
        if parsed.scheme not in {"https", "http"} or not parsed.hostname or parsed.username or parsed.password or any(char.isspace() for char in url):
            raise DatasetError("Source URL must be a public-facing HTTP or HTTPS link.")
    return Record(**{field: row.get(field, "") for field in COLUMNS if field != "value"}, value=value)


class DatasetStore:
    def __init__(self, seed_dir: Path, import_path: Path):
        self.seed_dir = seed_dir
        self.import_path = import_path
        self.lock = Lock()

    def regions(self) -> dict[str, Region]:
        raw = json.loads((self.seed_dir / "regions.json").read_text(encoding="utf-8"))
        if not isinstance(raw, list):
            raise DatasetError("Region catalog must contain an array of regions.")
        regions = [Region.model_validate(item) for item in raw]
        catalog = {region.id: region for region in regions}
        if len(catalog) != len(regions) or any(not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", key) for key in catalog):
            raise DatasetError("Region IDs must be unique lowercase slugs.")
        return catalog

    def curated(self, regions: dict[str, Region]) -> list[Record]:
        return parse_csv((self.seed_dir / "baselines.csv").read_bytes(), regions, allow_empty=True)

    def imported(self, regions: dict[str, Region]) -> list[Record]:
        try:
            contents = self.import_path.read_text(encoding="utf-8")
        except FileNotFoundError:
            return []
        raw = json.loads(contents)
        if not isinstance(raw, list) or len(raw) > MAX_ROWS:
            raise DatasetError("Invalid saved observation collection.")
        records = {}
        for item in raw:
            row = Record.model_validate(item)
            row = validate_row({**row.model_dump(), "numeric": row.value}, regions)
            if row.key in records or row.data_quality not in {"unverified", "demonstration"}:
                raise DatasetError("Invalid saved observation provenance.")
            records[row.key] = row
        return list(records.values())

    def baseline(self, region_id: str) -> Baseline:
        regions = self.regions()
        region = regions[region_id]
        records = sorted(
            (row for row in self.curated(regions) + self.imported(regions) if row.region == region_id),
            key=lambda row: (row.indicator, row.observation_period),
        )
        priority = {"verified": 3, "derived": 3, "unverified": 2, "demonstration": 1}
        selected = {}
        for row in records:
            previous = selected.get(row.indicator)
            rank = (priority[row.data_quality], row.observation_period[-4:])
            if previous is None or rank > (priority[previous.data_quality], previous.observation_period[-4:]):
                selected[row.indicator] = row
        return Baseline(region=region, baseline=selected, records=records)

    def import_csv(self, payload: bytes) -> int:
        regions = self.regions()
        incoming = parse_csv(payload, regions)
        curated = {row.key: row for row in self.curated(regions)}
        with self.lock:
            imported = {row.key: row for row in self.imported(regions)}
            changes = 0
            for row in incoming:
                if row.key in curated:
                    if row != curated[row.key]:
                        raise DatasetError("An import cannot overwrite a curated observation.")
                    continue
                if row.data_quality != "demonstration":
                    row = row.model_copy(update={"data_quality": "unverified"})
                if imported.get(row.key) != row:
                    imported[row.key] = row
                    changes += 1
            if changes:
                if len(imported) > MAX_ROWS:
                    raise DatasetError("The import store would exceed the 5,000 record limit.")
                self._save(list(imported.values()))
        return changes

    def _save(self, records: list[Record]) -> None:
        self.import_path.parent.mkdir(parents=True, exist_ok=True)
        temporary = None
        try:
            with NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.import_path.parent, delete=False) as file:
                temporary = Path(file.name)
                json.dump([row.model_dump() for row in records], file, ensure_ascii=False)
            temporary.replace(self.import_path)
        finally:
            if temporary:
                temporary.unlink(missing_ok=True)


def export_csv(records: list[Record]) -> str:
    return pd.DataFrame([row.model_dump() for row in records], columns=COLUMNS).to_csv(index=False)
