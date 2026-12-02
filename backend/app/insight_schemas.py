from typing import Literal

from pydantic import BaseModel

from .datasets import Indicator

Direction = Literal["increasing", "decreasing", "unchanged"]


class IndicatorInsight(BaseModel):
    indicator: Indicator
    direction: Direction
    rule_id: str
    status: str
    summary: str
    explanation: str


class Recommendation(BaseModel):
    id: str
    title: str
    action: str
    triggered_by: list[str]


class EnvironmentalInsights(BaseModel):
    rule_version: str
    educational_note: str
    indicators: list[IndicatorInsight]
    recommendations: list[Recommendation]
