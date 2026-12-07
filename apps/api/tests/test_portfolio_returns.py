from datetime import date
from decimal import Decimal, Inexact, ROUND_DOWN, ROUND_HALF_EVEN, localcontext

import pytest

from app.domains.quantitative_finance import (
    AssetReturnSeries,
    ReturnAlignmentPolicy,
    ReturnObservation,
    calculate_annualised_return,
    calculate_arithmetic_portfolio_return,
    calculate_cumulative_return,
    calculate_dated_portfolio_returns,
    calculate_geometric_mean_return,
    calculate_weighted_portfolio_return,
)
from app.domains.quantitative_finance.cost_of_capital import CalculationInputError

D = Decimal


def series(asset_id: str, values: tuple[tuple[date, Decimal | None], ...]) -> AssetReturnSeries:
    return AssetReturnSeries(
        asset_id=asset_id,
        observations=tuple(ReturnObservation(item_date, value) for item_date, value in values),
    )


def test_weighted_arithmetic_portfolio_return_with_unequal_weights() -> None:
    result = calculate_weighted_portfolio_return(
        weights={"equity": D("0.6"), "bond": D("0.4")},
        asset_returns={"equity": D("0.10"), "bond": D("-0.05")},
    )
    assert result.portfolio_return == D("0.040")
    assert result.weights == (("equity", D("0.6")), ("bond", D("0.4")))
    assert result.method_version == "1.0.0"


def test_arithmetic_portfolio_return_is_the_explicit_weighted_calculation() -> None:
    result = calculate_arithmetic_portfolio_return(
        weights={"A": D("0.5"), "B": D("0.5")},
        asset_returns={"A": D("-0.10"), "B": D("0.10")},
    )
    assert result.portfolio_return == D("0")


def test_period_returns_require_aligned_dates_or_explicit_common_date_policy() -> None:
    dates = (date(2025, 1, 1), date(2025, 1, 2), date(2025, 1, 3))
    assets = (
        series("A", ((dates[0], D("0.1")), (dates[1], D("0.2")), (dates[2], D("0.3")))),
        series("B", ((dates[0], D("0.2")), (dates[2], D("0.6")))),
    )

    with pytest.raises(CalculationInputError, match="missing or non-common"):
        calculate_dated_portfolio_returns(
            weights={"A": D("0.5"), "B": D("0.5")},
            asset_series=assets,
        )

    result = calculate_dated_portfolio_returns(
        weights={"A": D("0.5"), "B": D("0.5")},
        asset_series=assets,
        alignment_policy=ReturnAlignmentPolicy.COMMON_DATES,
    )
    assert result.observation_dates == (dates[0], dates[2])
    assert result.period_returns == (D("0.15"), D("0.45"))
    assert result.dropped_dates == (dates[1],)


def test_explicit_missing_observation_is_not_converted_to_zero() -> None:
    first, second = date(2025, 1, 1), date(2025, 1, 2)
    assets = (
        series("A", ((first, D("0")), (second, D("-0.1")))),
        series("B", ((first, D("0.2")), (second, None))),
    )
    result = calculate_dated_portfolio_returns(
        weights={"A": D("0.5"), "B": D("0.5")},
        asset_series=assets,
        alignment_policy=ReturnAlignmentPolicy.COMMON_DATES,
    )
    assert result.observation_dates == (first,)
    assert result.period_returns == (D("0.1"),)
    assert result.dropped_dates == (second,)


def test_returns_are_sorted_by_date_without_calendar_filling_or_lookahead() -> None:
    first, second = date(2025, 1, 1), date(2025, 1, 2)
    result = calculate_dated_portfolio_returns(
        weights={"A": D("1")},
        asset_series=(series("A", ((second, D("0.2")), (first, D("0.1")))),),
    )
    assert result.observation_dates == (first, second)
    assert result.period_returns == (D("0.1"), D("0.2"))


def test_cumulative_geometric_and_annualised_returns_use_compounding() -> None:
    returns = (D("0.10"), D("0.21"))
    cumulative = calculate_cumulative_return(returns)
    assert cumulative.value == D("0.3310")
    assert cumulative.measure == "cumulative"
    expected_geometric_mean = D("1.331").sqrt() - D("1")
    geometric = calculate_geometric_mean_return(returns)
    assert geometric.measure == "geometric_mean"
    assert abs(geometric.value - expected_geometric_mean) < D("1e-27")
    annualised = calculate_annualised_return(returns, periods_per_year=1)
    assert annualised.measure == "annualised"
    assert annualised.periods_per_year == 1
    assert abs(
        annualised.value - expected_geometric_mean
    ) < D("1e-27")
    assert calculate_annualised_return(returns, periods_per_year=2).value == D("0.3310")
    assert calculate_annualised_return(returns, periods_per_year=4).value == D("0.771561")


def test_decimal_results_ignore_callers_precision_and_rounding_mode() -> None:
    weights = {
        "A": D("0.33333333333333333333333333333333333333333333333333"),
        "B": D("0.66666666666666666666666666666666666666666666666667"),
    }
    with localcontext() as context:
        context.prec = 50
        context.rounding = ROUND_HALF_EVEN
        expected = weights["A"] * D("0.1") + weights["B"] * D("0.2")
    with localcontext() as context:
        context.prec = 6
        context.rounding = ROUND_DOWN
        context.traps[Inexact] = True
        result = calculate_weighted_portfolio_return(
            weights=weights,
            asset_returns={"A": D("0.1"), "B": D("0.2")},
        )
    assert result.portfolio_return == expected


def test_zero_and_full_loss_are_valid_simple_returns() -> None:
    assert calculate_cumulative_return((D("0"), D("0"))).value == D("0")
    assert calculate_geometric_mean_return((D("-1"), D("0.2"))).value == D("-1")
    assert calculate_annualised_return((D("-1"),), periods_per_year=12).value == D("-1")


@pytest.mark.parametrize(
    "weights, returns, message",
    [
        ({"A": D("0.4"), "B": D("0.4")}, {"A": D("0.1"), "B": D("0.1")}, "sum to 1"),
        ({"A": D("1")}, {"B": D("0.1")}, "asset IDs do not match"),
        ({"A": D("1")}, {"A": D("-1.01")}, "less than -1"),
        ({"A": D("1")}, {"A": D("NaN")}, "finite"),
        ({"A": D("1")}, {"A": 0.1}, "Decimal"),
    ],
)
def test_portfolio_return_rejects_invalid_weights_and_returns(
    weights: dict[str, Decimal],
    returns: dict[str, Decimal],
    message: str,
) -> None:
    with pytest.raises(CalculationInputError, match=message):
        calculate_weighted_portfolio_return(weights=weights, asset_returns=returns)


def test_annualisation_requires_explicit_positive_integer_frequency() -> None:
    with pytest.raises(CalculationInputError, match="positive integer"):
        calculate_annualised_return((D("0.01"),), periods_per_year=0)
    with pytest.raises(CalculationInputError, match="positive integer"):
        calculate_annualised_return((D("0.01"),), periods_per_year=True)


def test_duplicate_dates_and_invalid_series_inputs_are_rejected() -> None:
    same_day = date(2025, 1, 1)
    duplicate = series("A", ((same_day, D("0.1")), (same_day, D("0.2"))))
    with pytest.raises(CalculationInputError, match="duplicate observation date"):
        calculate_dated_portfolio_returns(
            weights={"A": D("1")},
            asset_series=(duplicate,),
        )
