#!/usr/bin/env python3
"""
Composite Scorer for Earnings Trade Analyzer

Combines 5 factor scores with fixed weights into a composite score (0-100)
and assigns letter grades (A/B/C/D).

Component Weights:
  gap_size:            25%
  pre_earnings_trend:  30%
  volume_trend:        20%
  ma200_position:      15%
  ma50_position:       10%

Grade Thresholds:
  A: 85+   "Strong earnings reaction with institutional accumulation"
  B: 70-84 "Good earnings reaction worth monitoring"
  C: 55-69 "Mixed signals, use caution"
  D: <55   "Weak setup, avoid"
"""

COMPONENT_WEIGHTS = {
    "gap_size": 0.25,
    "pre_earnings_trend": 0.30,
    "volume_trend": 0.20,
    "ma200_position": 0.15,
    "ma50_position": 0.10,
}

GRADE_THRESHOLDS = [
    (85, "A", "Strong earnings reaction with institutional accumulation"),
    (70, "B", "Good earnings reaction worth monitoring"),
    (55, "C", "Mixed signals, use caution"),
    (0, "D", "Weak setup, avoid"),
]

GRADE_GUIDANCE = {
    "A": "Consider entry on pullback to gap support or breakout continuation. High conviction setup.",
    "B": "Monitor for follow-through buying. Wait for pullback to key support or volume confirmation.",
    "C": "Additional analysis needed. Consider waiting for clearer price action or catalyst.",
    "D": "Avoid trading. Weak setup with poor risk/reward profile.",
}

# Display name -> COMPONENT_WEIGHTS key (used for excluded_components lookups)
_COMPONENT_KEYS = {
    "Gap Size": "gap_size",
    "Pre-Earnings Trend": "pre_earnings_trend",
    "Volume Trend": "volume_trend",
    "MA200 Position": "ma200_position",
    "MA50 Position": "ma50_position",
}


def calculate_composite_score(
    gap_score: float,
    trend_score: float,
    volume_score: float,
    ma200_score: float,
    ma50_score: float,
    excluded_components=None,
) -> dict:
    """
    Calculate weighted composite score and assign grade.

    Args:
        gap_score: Gap size score (0-100)
        trend_score: Pre-earnings trend score (0-100)
        volume_score: Volume trend score (0-100)
        ma200_score: MA200 position score (0-100)
        ma50_score: MA50 position score (0-100)
        excluded_components: Optional iterable of COMPONENT_WEIGHTS keys
            (e.g. 'ma200_position') whose data was unavailable. Excluded
            components are dropped from the composite and the remaining
            weights renormalized, so a missing-data score of 0 (e.g. a
            recent IPO with <200 days of history) does not silently drag
            the grade down as if it were real technical weakness.

    Returns:
        dict with:
          - composite_score: float (0-100)
          - grade: str ('A', 'B', 'C', or 'D')
          - grade_description: str
          - guidance: str
          - weakest_component: str
          - weakest_score: float
          - strongest_component: str
          - strongest_score: float
          - component_breakdown: dict
    """
    components = {
        "Gap Size": {"score": gap_score, "weight": COMPONENT_WEIGHTS["gap_size"]},
        "Pre-Earnings Trend": {
            "score": trend_score,
            "weight": COMPONENT_WEIGHTS["pre_earnings_trend"],
        },
        "Volume Trend": {"score": volume_score, "weight": COMPONENT_WEIGHTS["volume_trend"]},
        "MA200 Position": {"score": ma200_score, "weight": COMPONENT_WEIGHTS["ma200_position"]},
        "MA50 Position": {"score": ma50_score, "weight": COMPONENT_WEIGHTS["ma50_position"]},
    }

    excluded = {k for k in (excluded_components or ()) if k in COMPONENT_WEIGHTS}
    included_names = [n for n in components if _COMPONENT_KEYS[n] not in excluded]

    if excluded and included_names:
        # Renormalize remaining weights over the components with real data.
        included_weight = sum(components[n]["weight"] for n in included_names)
        for name, comp in components.items():
            comp["effective_weight"] = (
                comp["weight"] / included_weight if name in included_names else 0.0
            )
    else:
        # No exclusions (or nothing usable at all): original fixed weights.
        included_names = list(components)
        for comp in components.values():
            comp["effective_weight"] = comp["weight"]

    composite_score = sum(
        comp["score"] * comp["effective_weight"] for comp in components.values()
    )
    composite_score = round(composite_score, 1)

    # Determine grade
    grade = "D"
    grade_description = "Weak setup, avoid"
    for threshold, g, desc in GRADE_THRESHOLDS:
        if composite_score >= threshold:
            grade = g
            grade_description = desc
            break

    guidance = GRADE_GUIDANCE.get(grade, "")

    # Find weakest and strongest components (among those with real data)
    weakest_name = min(included_names, key=lambda k: components[k]["score"])
    strongest_name = max(included_names, key=lambda k: components[k]["score"])

    component_breakdown = {
        name: {
            "score": comp["score"],
            "weight": round(comp["effective_weight"], 4),
            "weighted_score": round(comp["score"] * comp["effective_weight"], 1),
        }
        for name, comp in components.items()
    }

    return {
        "composite_score": composite_score,
        "grade": grade,
        "grade_description": grade_description,
        "guidance": guidance,
        "weakest_component": weakest_name,
        "weakest_score": components[weakest_name]["score"],
        "strongest_component": strongest_name,
        "strongest_score": components[strongest_name]["score"],
        "component_breakdown": component_breakdown,
        "excluded_components": sorted(excluded),
    }
