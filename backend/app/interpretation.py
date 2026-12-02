from collections.abc import Mapping
from dataclasses import dataclass

from .datasets import Indicator
from .insight_schemas import Direction, EnvironmentalInsights, IndicatorInsight, Recommendation
from .simulation_schemas import Outcome


@dataclass(frozen=True)
class Rule:
    status: str
    summary: str
    explanation: str
    actions: tuple[str, ...]


RULES: dict[tuple[Indicator, Direction], Rule] = {
    ("temperature", "increasing"): Rule(
        "Warmer than baseline",
        "A warmer annual average could increase cooling needs.",
        "Daily temperatures and local shade affect how much heat people experience.",
        ("urban_green_spaces", "renewable_energy"),
    ),
    ("temperature", "decreasing"): Rule(
        "Cooler than baseline",
        "A cooler annual average could reduce cooling needs in some places.",
        "Energy needs depend on the season and the buildings people use.",
        ("renewable_energy",),
    ),
    ("rainfall", "increasing"): Rule(
        "More rainfall than baseline",
        "More annual rain could make more water available for collection.",
        "Water collection also depends on when the rain falls and how much can be stored.",
        ("rainwater_harvesting",),
    ),
    ("rainfall", "decreasing"): Rule(
        "Less rainfall than baseline",
        "Less annual rain could leave less water for households, farms and gardens.",
        "Water availability also depends on seasonal rainfall, storage and demand.",
        ("water_conservation", "sustainable_irrigation", "rainwater_harvesting"),
    ),
    ("forest_cover", "increasing"): Rule(
        "More forest cover than baseline",
        "More forest cover could create habitat if the new areas support native species.",
        "Species diversity and connections between forest patches affect habitat quality.",
        ("biodiversity_protection",),
    ),
    ("forest_cover", "decreasing"): Rule(
        "Less forest cover than baseline",
        "Less forest cover could shrink or break up wildlife habitat.",
        "The location and type of forest lost matter because some areas connect other habitats.",
        ("afforestation", "biodiversity_protection"),
    ),
}

UNCHANGED = Rule(
    "Unchanged from baseline",
    "This indicator stays at its baseline value in the scenario.",
    "The calculated difference is zero. This rule adds no recommendation for this indicator.",
    (),
)

ACTIONS: dict[str, tuple[str, str]] = {
    "rainwater_harvesting": (
        "Rainwater harvesting",
        "Explore collecting roof runoff for uses such as watering gardens, where suitable.",
    ),
    "water_conservation": (
        "Water conservation",
        "Check for leaks and reduce avoidable water use before looking for new supplies.",
    ),
    "sustainable_irrigation": (
        "Sustainable irrigation",
        "Match watering to crop needs and soil moisture. Consider drip irrigation where suitable.",
    ),
    "afforestation": (
        "Afforestation",
        "Explore restoring native trees on suitable degraded land while protecting existing habitats.",
    ),
    "biodiversity_protection": (
        "Biodiversity protection",
        "Protect native species and maintain connections between existing habitats.",
    ),
    "urban_green_spaces": (
        "Urban green spaces",
        "Explore shade trees and planted public spaces suited to local water and maintenance needs.",
    ),
    "renewable_energy": (
        "Renewable energy",
        "When reviewing heating or cooling needs, consider whether renewable electricity could meet some demand.",
    ),
}


def interpret(results: Mapping[Indicator, Outcome]) -> EnvironmentalInsights:
    """Use the sign of each unrounded change to select educational rules."""
    indicators = []
    action_triggers: dict[str, list[str]] = {}
    for indicator, outcome in results.items():
        delta = outcome.absolute_change
        direction: Direction = "increasing" if delta > 0 else "decreasing" if delta < 0 else "unchanged"
        rule_id = f"{indicator}.{direction}"
        rule = UNCHANGED if direction == "unchanged" else RULES[indicator, direction]

        indicators.append(IndicatorInsight(
            indicator=indicator, direction=direction, rule_id=rule_id,
            status=rule.status, summary=rule.summary, explanation=rule.explanation,
        ))
        for action in rule.actions:
            action_triggers.setdefault(action, []).append(rule_id)

    recommendations = [
        Recommendation(id=action, title=ACTIONS[action][0], action=ACTIONS[action][1], triggered_by=triggers)
        for action, triggers in action_triggers.items()
    ]
    return EnvironmentalInsights(
        rule_version="directional-insights-v1",
        educational_note="EcoSim uses these rules for learning. The model compares assumptions with a baseline and does not predict local impacts or the results of a recommended action.",
        indicators=indicators,
        recommendations=recommendations,
    )
