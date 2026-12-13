from datetime import datetime
from decimal import Decimal

import create_new_experiment
import run_daily
from ai_stock_trader.errors import DailyRunError
from ai_stock_trader.market_data import Quote
from ai_stock_trader.models import Ticker


class FakeMarket:
    def __init__(self, fail: bool = False) -> None:
        self.fail = fail
        self.lookups: list[str] = []

    def quote(self, ticker: Ticker | str) -> Quote:
        symbol = Ticker(str(ticker))
        self.lookups.append(str(symbol))
        if self.fail:
            raise RuntimeError("unavailable")
        return Quote(symbol, Decimal("10"), datetime.now().astimezone())

    def validate_ticker(self, ticker: Ticker | str) -> None:
        self.quote(ticker)


def test_creation_prompts_validates_ticker_then_creates(tmp_path, monkeypatch) -> None:
    answers = iter(["Study", "2026-01-01", "2026-01-03", "1", "Index", "control", "100", "AAPL"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    market = FakeMarket()
    code = create_new_experiment.main(["--experiments-root", str(tmp_path)], market=market)
    assert code == 0
    assert market.lookups == ["AAPL"]
    assert (tmp_path / "active" / "Study" / "Index_state.csv").exists()


def test_invalid_quote_leaves_no_partial_experiment(tmp_path, monkeypatch) -> None:
    answers = iter(["Study", "2026-01-01", "2026-01-03", "1", "Index", "control", "100", "AAPL"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers))
    assert (
        create_new_experiment.main(
            ["--experiments-root", str(tmp_path)], market=FakeMarket(fail=True)
        )
        == 1
    )
    assert not (tmp_path / "active" / "Study").exists()


def test_creation_retries_end_before_start_without_reprompting_prior_dates(
    tmp_path, monkeypatch
) -> None:
    answers = iter(
        ["Study", "2026-01-03", "2026-01-01", "2026-01-04", "1", "Index", "control", "100", "AAPL"]
    )
    prompts: list[str] = []

    def input_fn(prompt: str) -> str:
        prompts.append(prompt)
        return next(answers)

    monkeypatch.setattr("builtins.input", input_fn)
    assert (
        create_new_experiment.main(["--experiments-root", str(tmp_path)], market=FakeMarket()) == 0
    )
    assert prompts[:5] == [
        "Experiment name: ",
        "Start date (YYYY-MM-DD): ",
        "End date (YYYY-MM-DD): ",
        "End date (YYYY-MM-DD): ",
        "Number of portfolios: ",
    ]


def test_invalid_inputs_retry_without_losing_previous_answers(tmp_path) -> None:
    answers = iter(
        [
            "&",
            "Study",
            "not-a-date",
            "2026-01-03",
            "2026-01-01",
            "2026-01-04",
            "0",
            "1",
            "*",
            "Index",
            "other",
            "control",
            "-1",
            "400",
            "?",
            "NVDA",
        ]
    )
    prompts: list[str] = []

    def input_fn(prompt: str) -> str:
        prompts.append(prompt)
        return next(answers)

    market = FakeMarket()
    assert (
        create_new_experiment.main(
            ["--experiments-root", str(tmp_path)], market=market, input_fn=input_fn
        )
        == 0
    )
    assert prompts == [
        "Experiment name: ",
        "Experiment name: ",
        "Start date (YYYY-MM-DD): ",
        "Start date (YYYY-MM-DD): ",
        "End date (YYYY-MM-DD): ",
        "End date (YYYY-MM-DD): ",
        "Number of portfolios: ",
        "Number of portfolios: ",
        "Portfolio name: ",
        "Portfolio name: ",
        "Type (ai-managed/control): ",
        "Type (ai-managed/control): ",
        "Starting money: ",
        "Starting money: ",
        "Control ticker: ",
        "Control ticker: ",
    ]
    assert market.lookups == ["NVDA"]
    assert (tmp_path / "active" / "Study" / "Index_state.csv").exists()


def test_daily_entrypoint_returns_nonzero_for_operational_error(monkeypatch) -> None:
    class BrokenRunner:
        def run(self) -> None:
            raise DailyRunError("market down")

    monkeypatch.setattr(run_daily, "build_runner", lambda *_: BrokenRunner())
    assert run_daily.main([]) == 1
