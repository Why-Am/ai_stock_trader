"""Interactive creator for a new experiment directory."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable, Sequence
from datetime import date
from pathlib import Path

from ai_stock_trader.config import load_local_environment
from ai_stock_trader.errors import (
    ConfigurationError,
    DomainValidationError,
    MarketDataError,
    StorageError,
)
from ai_stock_trader.market_data import FinnhubMarketData
from ai_stock_trader.models import (
    Experiment,
    Money,
    PortfolioConfig,
    PortfolioType,
    Ticker,
    validate_name,
)
from ai_stock_trader.storage import ExperimentStorage


def _ask_validated[T](
    prompt: str,
    input_fn: Callable[[str], str],
    validator: Callable[[str], T],
) -> T:
    while True:
        try:
            value = input_fn(prompt).strip()
            if not value:
                raise DomainValidationError(f"{prompt.rstrip(': ')} cannot be empty")
            return validator(value)
        except DomainValidationError as exc:
            print(f"Invalid input: {exc}", file=sys.stderr)


def _parse_date(value: str) -> date:
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise DomainValidationError("dates must use YYYY-MM-DD format") from exc
    if parsed.isoformat() != value:
        raise DomainValidationError("dates must use YYYY-MM-DD format")
    return parsed


def _end_date(value: str, start: date) -> date:
    parsed = _parse_date(value)
    if parsed < start:
        raise DomainValidationError("end date must be on or after start date")
    return parsed


def _portfolio_count(value: str) -> int:
    try:
        count = int(value)
    except ValueError as exc:
        raise DomainValidationError("portfolio count must be a positive whole number") from exc
    if count < 1:
        raise DomainValidationError("portfolio count must be a positive whole number")
    return count


def _portfolio_type(value: str) -> PortfolioType:
    try:
        return PortfolioType(value.lower())
    except ValueError as exc:
        raise DomainValidationError("type must be ai-managed or control") from exc


def _portfolio_name(value: str, seen: set[str]) -> str:
    name = validate_name(value, "portfolio name")
    if name.casefold() in seen:
        raise DomainValidationError("portfolio names must be unique")
    return name


def _strategy(input_fn: Callable[[str], str]) -> str:
    while True:
        print("Enter strategy Markdown; enter a single '.' on a line to finish.")
        lines: list[str] = []
        while True:
            line = input_fn("")
            if line == ".":
                break
            lines.append(line)
        strategy = "\n".join(lines)
        if strategy.strip():
            return strategy
        print("Invalid input: AI-managed portfolio requires a strategy", file=sys.stderr)


def collect_experiment(input_fn: Callable[[str], str], market: FinnhubMarketData) -> Experiment:
    name = _ask_validated(
        "Experiment name: ", input_fn, lambda value: validate_name(value, "experiment name")
    )
    start = _ask_validated("Start date (YYYY-MM-DD): ", input_fn, _parse_date)
    end = _ask_validated("End date (YYYY-MM-DD): ", input_fn, lambda value: _end_date(value, start))
    count = _ask_validated("Number of portfolios: ", input_fn, _portfolio_count)

    portfolios: list[PortfolioConfig] = []
    seen: set[str] = set()
    for index in range(1, count + 1):
        print(f"Portfolio {index} of {count}")
        portfolio_name = _ask_validated(
            "Portfolio name: ", input_fn, lambda value: _portfolio_name(value, seen)
        )
        seen.add(portfolio_name.casefold())
        portfolio_type = _ask_validated("Type (ai-managed/control): ", input_fn, _portfolio_type)
        starting_cash = _ask_validated("Starting money: ", input_fn, Money)
        if portfolio_type is PortfolioType.CONTROL:
            ticker = _ask_validated("Control ticker: ", input_fn, Ticker)
            # Validate the symbol without requiring a live-session quote; Finnhub's
            # latest quote is normally the prior close when the market is shut.
            try:
                market.validate_ticker(ticker)
            except Exception as exc:
                # Vendor-specific quote failures are presented as a clear validation failure.
                raise MarketDataError(f"could not validate control ticker {ticker}: {exc}") from exc
            portfolios.append(
                PortfolioConfig(
                    portfolio_name, portfolio_type, starting_cash, control_ticker=ticker
                )
            )
        else:
            portfolios.append(
                PortfolioConfig(
                    portfolio_name,
                    portfolio_type,
                    starting_cash,
                    strategy=_strategy(input_fn),
                )
            )
    return Experiment(name, start, end, tuple(portfolios))


def main(
    argv: Sequence[str] | None = None,
    *,
    market: FinnhubMarketData | None = None,
    input_fn: Callable[[str], str] | None = None,
) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--experiments-root", type=Path, default=Path("experiments"))
    args = parser.parse_args(argv)
    try:
        load_local_environment()
        provider = market or FinnhubMarketData.from_environment()
        experiment = collect_experiment(input_fn or input, provider)
        path = ExperimentStorage(args.experiments_root).create(experiment)
        print(f"Created experiment at {path}")
        return 0
    except (
        ConfigurationError,
        DomainValidationError,
        MarketDataError,
        StorageError,
        OSError,
    ) as exc:
        print(f"Could not create experiment: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
