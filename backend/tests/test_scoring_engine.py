import pytest
from app.services.scoring_engine import (
    calculate_beat_probability,
    calculate_win_probability,
    generate_strategies,
    Strategy,
    ScoringAnalysis,
)


class TestCalculateBeatProbability:
    """Tests for the calculate_beat_probability function."""

    def test_large_positive_differential(self):
        """Test probability when our score is much higher (diff >= 10)."""
        result = calculate_beat_probability(90, 75)
        assert result == 0.95

    def test_moderate_positive_differential(self):
        """Test probability when our score is moderately higher (diff >= 5)."""
        result = calculate_beat_probability(80, 74)
        assert result == 0.80

    def test_small_positive_differential(self):
        """Test probability when our score is slightly higher (diff >= 2)."""
        result = calculate_beat_probability(75, 72)
        assert result == 0.65

    def test_tie_or_minimal_lead(self):
        """Test probability when scores are tied or we have minimal lead (diff >= 0)."""
        # Tie case
        result = calculate_beat_probability(75, 75)
        assert result == 0.55

        # Minimal lead
        result = calculate_beat_probability(76, 75)
        assert result == 0.55

    def test_small_negative_differential(self):
        """Test probability when we are slightly behind (diff >= -2)."""
        result = calculate_beat_probability(73, 75)
        assert result == 0.45

    def test_moderate_negative_differential(self):
        """Test probability when we are moderately behind (diff >= -5)."""
        result = calculate_beat_probability(71, 75)
        assert result == 0.30

    def test_large_negative_differential(self):
        """Test probability when we are far behind (diff < -5)."""
        result = calculate_beat_probability(60, 75)
        assert result == 0.15

    def test_boundary_values(self):
        """Test exact boundary values for probability tiers."""
        # Exactly 10 points ahead
        assert calculate_beat_probability(85, 75) == 0.95
        # Exactly 5 points ahead (not 10)
        assert calculate_beat_probability(80, 75) == 0.80
        # Exactly 2 points ahead (not 5)
        assert calculate_beat_probability(77, 75) == 0.65
        # Exactly 0 points ahead (not 2)
        assert calculate_beat_probability(75, 75) == 0.55
        # Exactly -2 points (not 0)
        assert calculate_beat_probability(73, 75) == 0.45
        # Exactly -5 points (not -2)
        assert calculate_beat_probability(70, 75) == 0.30
        # Less than -5 points
        assert calculate_beat_probability(69, 75) == 0.15


class TestCalculateWinProbability:
    """Tests for the calculate_win_probability function."""

    def test_no_competitors(self):
        """Test win probability when there are no competitors."""
        result = calculate_win_probability(80, [])
        assert result == 0.95

    def test_single_competitor_we_win(self):
        """Test win probability with one competitor we beat."""
        # Score diff of 10+, beat prob = 0.95
        result = calculate_win_probability(90, [75])
        assert result == 0.95

    def test_single_competitor_we_lose(self):
        """Test win probability with one competitor who beats us."""
        # Score diff < -5, beat prob = 0.15
        result = calculate_win_probability(60, [75])
        assert result == 0.15

    def test_multiple_competitors_all_lower(self):
        """Test win probability when all competitors have lower scores."""
        # All competitors 10+ points below us, each 0.95 prob
        result = calculate_win_probability(90, [75, 70, 65])
        expected = round(0.95 * 0.95 * 0.95, 2)
        assert result == expected

    def test_multiple_competitors_mixed(self):
        """Test win probability with mixed competitor scores."""
        # 80 vs [75, 85]:
        # vs 75: diff=5, prob=0.80
        # vs 85: diff=-5, prob=0.30
        result = calculate_win_probability(80, [75, 85])
        expected = round(0.80 * 0.30, 2)
        assert result == expected

    def test_incumbent_penalty(self):
        """Test that incumbent presence reduces win probability."""
        base_prob = calculate_win_probability(85, [75])
        with_incumbent = calculate_win_probability(85, [75], has_incumbent=True)
        assert with_incumbent == round(base_prob * 0.9, 2)

    def test_we_are_incumbent_bonus(self):
        """Test that being incumbent increases win probability."""
        base_prob = calculate_win_probability(85, [75])
        as_incumbent = calculate_win_probability(85, [75], we_are_incumbent=True)
        expected = min(base_prob * 1.1, 1.0)
        assert as_incumbent == round(expected, 2)

    def test_incumbent_bonus_capped_at_one(self):
        """Test that incumbent bonus does not exceed 1.0."""
        # With a very high advantage, probability before bonus is ~0.95
        result = calculate_win_probability(100, [50], we_are_incumbent=True)
        assert result <= 1.0

    def test_incumbent_overrides_penalty(self):
        """Test that being incumbent overrides incumbent penalty."""
        # When we_are_incumbent=True, has_incumbent should not apply penalty
        result = calculate_win_probability(85, [75], has_incumbent=True, we_are_incumbent=True)
        base_prob = calculate_win_probability(85, [75])
        expected = min(base_prob * 1.1, 1.0)
        assert result == round(expected, 2)

    def test_result_is_rounded(self):
        """Test that result is properly rounded to 2 decimal places."""
        result = calculate_win_probability(77, [75, 76])
        # Should be a float with at most 2 decimal places
        assert result == round(result, 2)


class TestGenerateStrategies:
    """Tests for the generate_strategies function."""

    @pytest.fixture
    def sample_variable_criteria(self):
        """Sample variable criteria for testing."""
        return [
            {"name": "Price", "max_points": 30},
            {"name": "Technical Approach", "max_points": 20},
        ]

    @pytest.fixture
    def sample_competitors(self):
        """Sample competitors for testing."""
        return [
            ("Competitor A", 70),
            ("Competitor B", 65),
            ("Competitor C", 75),
        ]

    def test_returns_scoring_analysis(self, sample_variable_criteria, sample_competitors):
        """Test that function returns a ScoringAnalysis object."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        assert isinstance(result, ScoringAnalysis)

    def test_returns_three_strategies(self, sample_variable_criteria, sample_competitors):
        """Test that exactly three strategies are returned."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        assert len(result.strategies) == 3

    def test_strategy_types(self, sample_variable_criteria, sample_competitors):
        """Test that strategies have correct types."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        strategy_types = [s.type for s in result.strategies]
        assert "conservative" in strategy_types
        assert "balanced" in strategy_types
        assert "aggressive" in strategy_types

    def test_balanced_is_recommended(self, sample_variable_criteria, sample_competitors):
        """Test that only balanced strategy is recommended."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        for strategy in result.strategies:
            if strategy.type == "balanced":
                assert strategy.recommended is True
            else:
                assert strategy.recommended is False

    def test_strategies_have_increasing_scores(self, sample_variable_criteria, sample_competitors):
        """Test that strategies have increasing projected scores."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        conservative = next(s for s in result.strategies if s.type == "conservative")
        balanced = next(s for s in result.strategies if s.type == "balanced")
        aggressive = next(s for s in result.strategies if s.type == "aggressive")

        assert conservative.projected_score < balanced.projected_score
        assert balanced.projected_score < aggressive.projected_score

    def test_strategies_have_decreasing_margins(self, sample_variable_criteria, sample_competitors):
        """Test that strategies have decreasing profit margins."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        conservative = next(s for s in result.strategies if s.type == "conservative")
        balanced = next(s for s in result.strategies if s.type == "balanced")
        aggressive = next(s for s in result.strategies if s.type == "aggressive")

        assert conservative.profit_margin > balanced.profit_margin
        assert balanced.profit_margin > aggressive.profit_margin

    def test_conservative_strategy_values(self, sample_variable_criteria, sample_competitors):
        """Test that conservative strategy uses 60% of variable points."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        conservative = next(s for s in result.strategies if s.type == "conservative")

        assert conservative.variable_values["Price"] == 30 * 0.6
        assert conservative.variable_values["Technical Approach"] == 20 * 0.6

    def test_balanced_strategy_values(self, sample_variable_criteria, sample_competitors):
        """Test that balanced strategy uses 80% of variable points."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        balanced = next(s for s in result.strategies if s.type == "balanced")

        assert balanced.variable_values["Price"] == 30 * 0.8
        assert balanced.variable_values["Technical Approach"] == 20 * 0.8

    def test_aggressive_strategy_values(self, sample_variable_criteria, sample_competitors):
        """Test that aggressive strategy uses 95% of variable points."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        aggressive = next(s for s in result.strategies if s.type == "aggressive")

        assert aggressive.variable_values["Price"] == 30 * 0.95
        assert aggressive.variable_values["Technical Approach"] == 20 * 0.95

    def test_projected_score_calculation(self, sample_variable_criteria, sample_competitors):
        """Test that projected scores are calculated correctly."""
        fixed_score = 40
        result = generate_strategies(
            fixed_score=fixed_score,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )
        conservative = next(s for s in result.strategies if s.type == "conservative")

        expected_score = fixed_score + sum(conservative.variable_values.values())
        assert conservative.projected_score == expected_score

    def test_beats_and_loses_to_lists(self, sample_variable_criteria, sample_competitors):
        """Test that beats and loses_to lists are populated correctly."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )

        for strategy in result.strategies:
            # Every competitor should be in either beats or loses_to
            all_competitors = set(strategy.beats + strategy.loses_to)
            expected_competitors = set(name for name, _ in sample_competitors)
            assert all_competitors == expected_competitors

    def test_analysis_fields(self, sample_variable_criteria, sample_competitors):
        """Test that ScoringAnalysis has correct field values."""
        fixed_score = 40
        result = generate_strategies(
            fixed_score=fixed_score,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )

        assert result.our_fixed_score == fixed_score
        assert result.our_max_potential == fixed_score + 30 + 20  # fixed + sum of max_points
        assert result.total_possible == 100
        assert result.top_competitor_score == 75  # max competitor score

    def test_key_insight_strong_competition(self, sample_variable_criteria):
        """Test key insight when competition is strong."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=[("Strong Competitor", 85)]
        )
        # Balanced score = 40 + (30*0.8 + 20*0.8) = 40 + 40 = 80
        # Top competitor 85 > 80, so should suggest aggressive
        assert "aggressive" in result.key_insight.lower() or "strong competition" in result.key_insight.lower()

    def test_key_insight_weak_competition(self, sample_variable_criteria):
        """Test key insight when competition is weak."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=[("Weak Competitor", 40)]
        )
        # Conservative score = 40 + (30*0.6 + 20*0.6) = 40 + 30 = 70
        # Win prob against 40 is high, should suggest conservative
        assert "conservative" in result.key_insight.lower() or "weak competition" in result.key_insight.lower()

    def test_key_insight_balanced_recommendation(self, sample_variable_criteria):
        """Test key insight when balanced strategy is appropriate."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=[("Medium Competitor", 60), ("Another Competitor", 62)]
        )
        # When neither strong nor weak competition, balanced should be recommended
        assert "balanced" in result.key_insight.lower() or "trade-off" in result.key_insight.lower()

    def test_no_competitors(self, sample_variable_criteria):
        """Test strategy generation with no competitors."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=[]
        )

        assert result.top_competitor_score == 0
        assert len(result.strategies) == 3
        for strategy in result.strategies:
            assert strategy.beats == []
            assert strategy.loses_to == []
            assert strategy.win_probability == 0.95  # No competition

    def test_custom_base_margin(self, sample_variable_criteria, sample_competitors):
        """Test that custom base margin is applied correctly."""
        base_margin = 0.30
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors,
            base_margin=base_margin
        )

        conservative = next(s for s in result.strategies if s.type == "conservative")
        balanced = next(s for s in result.strategies if s.type == "balanced")
        aggressive = next(s for s in result.strategies if s.type == "aggressive")

        assert conservative.profit_margin == base_margin + 0.08
        assert balanced.profit_margin == base_margin
        assert aggressive.profit_margin == base_margin - 0.08

    def test_empty_variable_criteria(self, sample_competitors):
        """Test strategy generation with no variable criteria."""
        result = generate_strategies(
            fixed_score=50,
            variable_criteria=[],
            competitor_scores=sample_competitors
        )

        # All strategies should have the same score (just fixed score)
        for strategy in result.strategies:
            assert strategy.projected_score == 50
            assert strategy.variable_values == {}

    def test_strategy_reasoning_populated(self, sample_variable_criteria, sample_competitors):
        """Test that all strategies have reasoning populated."""
        result = generate_strategies(
            fixed_score=40,
            variable_criteria=sample_variable_criteria,
            competitor_scores=sample_competitors
        )

        for strategy in result.strategies:
            assert strategy.reasoning != ""
            assert len(strategy.reasoning) > 10


class TestStrategyDataclass:
    """Tests for the Strategy dataclass."""

    def test_strategy_creation(self):
        """Test that Strategy dataclass can be created with all fields."""
        strategy = Strategy(
            type="balanced",
            recommended=True,
            variable_values={"Price": 24.0, "Technical": 16.0},
            projected_score=80.0,
            win_probability=0.75,
            profit_margin=0.25,
            reasoning="This is the recommended strategy.",
            beats=["Competitor A"],
            loses_to=["Competitor B"]
        )

        assert strategy.type == "balanced"
        assert strategy.recommended is True
        assert strategy.variable_values == {"Price": 24.0, "Technical": 16.0}
        assert strategy.projected_score == 80.0
        assert strategy.win_probability == 0.75
        assert strategy.profit_margin == 0.25
        assert strategy.reasoning == "This is the recommended strategy."
        assert strategy.beats == ["Competitor A"]
        assert strategy.loses_to == ["Competitor B"]


class TestScoringAnalysisDataclass:
    """Tests for the ScoringAnalysis dataclass."""

    def test_scoring_analysis_creation(self):
        """Test that ScoringAnalysis dataclass can be created with all fields."""
        strategies = [
            Strategy(
                type="conservative",
                recommended=False,
                variable_values={"Price": 18.0},
                projected_score=58.0,
                win_probability=0.50,
                profit_margin=0.33,
                reasoning="Conservative approach.",
                beats=[],
                loses_to=["Competitor A"]
            )
        ]

        analysis = ScoringAnalysis(
            our_fixed_score=40.0,
            our_max_potential=70.0,
            total_possible=100.0,
            top_competitor_score=65.0,
            strategies=strategies,
            key_insight="Consider balanced strategy."
        )

        assert analysis.our_fixed_score == 40.0
        assert analysis.our_max_potential == 70.0
        assert analysis.total_possible == 100.0
        assert analysis.top_competitor_score == 65.0
        assert len(analysis.strategies) == 1
        assert analysis.key_insight == "Consider balanced strategy."
