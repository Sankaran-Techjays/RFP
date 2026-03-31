from dataclasses import dataclass
from typing import Optional


@dataclass
class Strategy:
    type: str  # conservative, balanced, aggressive
    recommended: bool
    variable_values: dict[str, float]  # criterion_name -> recommended value
    projected_score: float
    win_probability: float
    profit_margin: float
    reasoning: str
    beats: list[str]
    loses_to: list[str]


@dataclass
class ScoringAnalysis:
    our_fixed_score: float
    our_max_potential: float
    total_possible: float
    top_competitor_score: float
    strategies: list[Strategy]
    key_insight: str


def calculate_beat_probability(our_score: float, their_score: float) -> float:
    """Calculate probability of beating a single competitor based on score differential."""
    diff = our_score - their_score

    if diff >= 10:
        return 0.95
    elif diff >= 5:
        return 0.80
    elif diff >= 2:
        return 0.65
    elif diff >= 0:
        return 0.55
    elif diff >= -2:
        return 0.45
    elif diff >= -5:
        return 0.30
    else:
        return 0.15


def calculate_win_probability(
    our_score: float,
    competitor_scores: list[float],
    has_incumbent: bool = False,
    we_are_incumbent: bool = False
) -> float:
    """Calculate overall win probability against all competitors."""
    if not competitor_scores:
        return 0.95  # No competition

    # Product of individual beat probabilities
    prob = 1.0
    for comp_score in competitor_scores:
        prob *= calculate_beat_probability(our_score, comp_score)

    # Incumbent adjustment
    if has_incumbent and not we_are_incumbent:
        prob *= 0.9
    elif we_are_incumbent:
        prob = min(prob * 1.1, 1.0)

    return round(prob, 2)


def generate_strategies(
    fixed_score: float,
    variable_criteria: list[dict],  # [{"name": str, "max_points": int}]
    competitor_scores: list[tuple[str, float]],  # [(name, score)]
    base_margin: float = 0.25,
    margin_adjustment: float = 0.08
) -> ScoringAnalysis:
    """Generate three bid strategies: conservative, balanced, aggressive.

    Args:
        fixed_score: Score from non-quantitative criteria
        variable_criteria: List of quantitative criteria with max_points
        competitor_scores: List of (competitor_name, score) tuples
        base_margin: Target profit margin from company cost structure (default 25%)
        margin_adjustment: How much to add/subtract for conservative/aggressive (default 8%)
    """

    total_variable = sum(c["max_points"] for c in variable_criteria)
    total_possible = fixed_score + total_variable
    top_competitor = max((s for _, s in competitor_scores), default=0)
    competitor_score_list = [s for _, s in competitor_scores]

    strategies = []

    # Conservative: 60% of variable points (higher margin)
    conservative_variable = {c["name"]: c["max_points"] * 0.6 for c in variable_criteria}
    conservative_score = fixed_score + sum(conservative_variable.values())
    conservative_prob = calculate_win_probability(conservative_score, competitor_score_list)
    conservative_beats = [name for name, score in competitor_scores if conservative_score > score]
    conservative_loses = [name for name, score in competitor_scores if conservative_score <= score]

    strategies.append(Strategy(
        type="conservative",
        recommended=False,
        variable_values=conservative_variable,
        projected_score=conservative_score,
        win_probability=conservative_prob,
        profit_margin=base_margin + margin_adjustment,
        reasoning="Protects profit margins while accepting lower win probability. Best when competition is weak or margins are critical.",
        beats=conservative_beats,
        loses_to=conservative_loses
    ))

    # Balanced: 80% of variable points (target margin)
    balanced_variable = {c["name"]: c["max_points"] * 0.8 for c in variable_criteria}
    balanced_score = fixed_score + sum(balanced_variable.values())
    balanced_prob = calculate_win_probability(balanced_score, competitor_score_list)
    balanced_beats = [name for name, score in competitor_scores if balanced_score > score]
    balanced_loses = [name for name, score in competitor_scores if balanced_score <= score]

    strategies.append(Strategy(
        type="balanced",
        recommended=True,
        variable_values=balanced_variable,
        projected_score=balanced_score,
        win_probability=balanced_prob,
        profit_margin=base_margin,
        reasoning="Optimal balance of win probability and profit margin. Recommended for most situations.",
        beats=balanced_beats,
        loses_to=balanced_loses
    ))

    # Aggressive: 95% of variable points (lower margin, approaching minimum)
    aggressive_variable = {c["name"]: c["max_points"] * 0.95 for c in variable_criteria}
    aggressive_score = fixed_score + sum(aggressive_variable.values())
    aggressive_prob = calculate_win_probability(aggressive_score, competitor_score_list)
    aggressive_beats = [name for name, score in competitor_scores if aggressive_score > score]
    aggressive_loses = [name for name, score in competitor_scores if aggressive_score <= score]

    strategies.append(Strategy(
        type="aggressive",
        recommended=False,
        variable_values=aggressive_variable,
        projected_score=aggressive_score,
        win_probability=aggressive_prob,
        profit_margin=base_margin - margin_adjustment,
        reasoning="Maximizes win probability at the cost of profit margin. Use for strategic market entry or must-win opportunities.",
        beats=aggressive_beats,
        loses_to=aggressive_loses
    ))

    # Generate key insight
    if top_competitor > balanced_score:
        key_insight = f"Strong competition. Consider aggressive strategy to beat top competitor at {top_competitor} points."
    elif conservative_prob > 0.6:
        key_insight = "Weak competition. Conservative strategy may be sufficient to win with better margins."
    else:
        key_insight = "Balanced strategy recommended. Good trade-off between win probability and profitability."

    return ScoringAnalysis(
        our_fixed_score=fixed_score,
        our_max_potential=total_possible,
        total_possible=100,
        top_competitor_score=top_competitor,
        strategies=strategies,
        key_insight=key_insight
    )
