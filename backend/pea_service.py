import asyncio
from dataclasses import dataclass
import logging
import math
from pathlib import Path

import yfinance as yf

from database import get_cash, list_positions

logger = logging.getLogger(__name__)

MAX_DAILY_CHANGE_RATIO = 0.50


@dataclass(frozen=True)
class PeaSummary:
    value: float = 0.0
    pnl_eur: float = 0.0
    pnl_pct: float = 0.0
    daily_change_pct: float = 0.0


def _is_valid_price(price: object) -> bool:
    return isinstance(price, (int, float)) and not isinstance(price, bool) and math.isfinite(price) and price > 0.0


def _resolve_prices(
    raw_price: object,
    raw_prev_close: object,
    pru: float,
) -> tuple[float, float]:
    """Return (current_price, prev_close) with aberrant-spike filtering."""
    fallback_pru = float(pru) if _is_valid_price(pru) else 0.0
    prev_close = float(raw_prev_close) if _is_valid_price(raw_prev_close) else None

    if _is_valid_price(raw_price):
        current_price = float(raw_price)
        if prev_close is not None:
            daily_ratio = abs(current_price - prev_close) / prev_close
            if daily_ratio > MAX_DAILY_CHANGE_RATIO:
                logger.warning(
                    "Aberrant daily change detected (%.2f%%): %s vs prev_close %s, using fallback",
                    daily_ratio * 100.0,
                    current_price,
                    prev_close,
                )
                current_price = prev_close
    elif prev_close is not None:
        current_price = prev_close
    else:
        current_price = fallback_pru

    effective_prev = prev_close if prev_close is not None else current_price
    return current_price, effective_prev


def _fetch_ticker_quote(ticker: str) -> tuple[object, object]:
    """Fetch (regularMarketPrice, previousClose) from Yahoo Finance."""
    try:
        info = yf.Ticker(ticker).info or {}
        return info.get("regularMarketPrice"), info.get("previousClose")
    except Exception as exc:
        logger.warning("Yahoo Finance error for ticker %s: %s", ticker, exc)
        return None, None


def compute_pea_summary(db_path: Path) -> PeaSummary:
    positions = list_positions(db_path)
    balance_eur = get_cash(db_path)

    if not positions and balance_eur == 0.0:
        return PeaSummary()

    positions_value = 0.0
    positions_prev_value = 0.0
    total_cost = 0.0
    total_pnl_eur = 0.0

    for pos in positions:
        ticker = pos["ticker"]
        quantity = float(pos["quantity"])
        pru = float(pos["pru"])

        raw_price, raw_prev_close = _fetch_ticker_quote(ticker)
        current_price, prev_close = _resolve_prices(raw_price, raw_prev_close, pru)

        positions_value += quantity * current_price
        positions_prev_value += quantity * prev_close
        total_cost += quantity * pru
        total_pnl_eur += quantity * (current_price - pru)

    total_value = positions_value + balance_eur
    total_prev_value = positions_prev_value + balance_eur

    pnl_pct = (total_pnl_eur / total_cost) * 100.0 if total_cost > 0.0 else 0.0
    daily_change_pct = (
        ((total_value - total_prev_value) / total_prev_value) * 100.0
        if total_prev_value > 0.0
        else 0.0
    )

    return PeaSummary(
        value=round(total_value, 2),
        pnl_eur=round(total_pnl_eur, 2),
        pnl_pct=round(pnl_pct, 2),
        daily_change_pct=round(daily_change_pct, 2),
    )


async def fetch_pea_summary(db_path: Path) -> PeaSummary:
    return await asyncio.to_thread(compute_pea_summary, db_path)
