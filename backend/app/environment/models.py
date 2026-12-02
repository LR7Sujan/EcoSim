import re
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

Quality = Literal["direct_observation", "gridded_climate_estimate", "district_level_observation",
                  "state_level_observation", "derived_regional_estimate", "user_provided_assumption", "unavailable"]

# Canonical units and admissible ranges for each indicator.
MEASURES = {
    "temperature": ("°C", -100, 100), "minimum_temperature": ("°C", -100, 100),
    "maximum_temperature": ("°C", -100, 100), "annual_rainfall": ("mm", 0, None),
    "monthly_rainfall": ("mm", 0, None), "forest_cover": ("%", 0, 100), "forest_area": ("km²", 0, None),
    "aqi": ("index", 0, None), "pm25": ("µg/m³", 0, None), "pm10": ("µg/m³", 0, None),
    "population_density": ("people/km²", 0, None), "urban_land_area": ("km²", 0, None),
    "agricultural_land_area": ("km²", 0, None), "relative_humidity": ("%", 0, 100),
}


class Observation(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, allow_inf_nan=False)
    location_id: str = Field(pattern=r"^[a-z0-9-]{1,80}$")
    indicator: str
    value: float | None
    unit: str
    period: str
    source_url: HttpUrl
    publication_date: date | None
    retrieval_date: date
    spatial_resolution: str = Field(min_length=1, max_length=300)
    quality: Quality
    methodology: str = Field(min_length=1, max_length=2000)
    series: str = Field(pattern=r"^[a-z0-9-]{1,100}$")
    statistic: Literal["monthly", "annual", "normal_monthly", "normal_annual", "assessment"]

    @model_validator(mode="after")
    def check_observation(self):
        if self.indicator not in MEASURES:
            raise ValueError("Unknown indicator")
        if self.source_url.username or self.source_url.password:
            raise ValueError("Source URLs must not contain credentials")
        unit, low, high = MEASURES[self.indicator]
        if self.unit != unit or (self.value is None) != (self.quality == "unavailable"):
            raise ValueError("Invalid unit or missing-value classification")
        if self.value is not None and (self.value < low or (high is not None and self.value > high)):
            raise ValueError("Value outside admissible range")
        patterns = {
            "annual": r"[1-9][0-9]{3}", "assessment": r"[1-9][0-9]{3}",
            "monthly": r"[1-9][0-9]{3}-(0[1-9]|1[0-2])",
            "normal_annual": r"[1-9][0-9]{3}/[1-9][0-9]{3}",
            "normal_monthly": r"[1-9][0-9]{3}/[1-9][0-9]{3}-(0[1-9]|1[0-2])",
        }
        if not re.fullmatch(patterns[self.statistic], self.period):
            raise ValueError("Period does not match its statistic")
        if "/" in self.period and self.period[:4] > self.period[5:9]:
            raise ValueError("Normal period is reversed")
        if self.publication_date and self.publication_date > self.retrieval_date:
            raise ValueError("Publication date follows retrieval date")
        return self


def convert(indicator: str, value, unit: str, days: int | None = None):
    if value is None or str(value).strip().casefold() in {"", "na", "n/a", "null", "-999", "-999.0"}:
        return None
    if isinstance(value, bool):
        raise ValueError("Boolean values are not measurements")
    number = float(value)
    expected = MEASURES[indicator][0]
    if unit == expected or (unit == "C" and expected == "°C"):
        return number
    if (unit, expected) == ("ha", "km²"):
        return number / 100
    if (unit, expected) == ("K", "°C"):
        return number - 273.15
    if (unit, expected) == ("mm/day", "mm") and days is not None:
        return number * days
    raise ValueError(f"Unsupported conversion: {unit} → {expected}")
