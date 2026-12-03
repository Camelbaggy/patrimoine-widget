import base64
from dataclasses import dataclass
import logging

import httpx

logger = logging.getLogger(__name__)

ZERION_PORTFOLIO_URL = "https://api.zerion.io/v1/wallets/{address}/portfolio"


@dataclass(frozen=True)
class CryptoSummary:
    value: float = 0.0
    pnl_eur: float = 0.0
    pnl_pct: float = 0.0
    daily_change_pct: float = 0.0


def parse_wallets(raw_wallets: str) -> list[str]:
    return [w.strip() for w in raw_wallets.split(",") if w.strip()]


def _build_basic_auth_header(api_key: str) -> str:
    token = base64.b64encode(f"{api_key}:".encode("utf-8")).decode("ascii")
    return f"Basic {token}"


def _extract_wallet_metrics(payload: dict) -> tuple[float, float, float]:
    """Return (value_eur, change_1d_eur, pnl_eur) from a Zerion portfolio payload."""
    attrs = payload.get("data", {}).get("attributes", {})
    total = attrs.get("total") or {}
    value = float(total.get("positions") or 0.0)

    changes = attrs.get("changes") or {}
    abs_1d = changes.get("absolute_1d")
    pct_1d = changes.get("percent_1d")

    if abs_1d is not None:
        change_1d_eur = float(abs_1d)
    elif pct_1d is not None and (1.0 + float(pct_1d) / 100.0) != 0.0:
        prev_val = value / (1.0 + float(pct_1d) / 100.0)
        change_1d_eur = value - prev_val
    else:
        change_1d_eur = 0.0

    pnl = attrs.get("pnl") or {}
    pnl_eur = float(pnl.get("absolute") or 0.0) if isinstance(pnl, dict) else 0.0

    return value, change_1d_eur, pnl_eur


async def fetch_crypto_summary(
    api_key: str,
    raw_wallets: str,
    timeout_seconds: float = 10.0,
    client: httpx.AsyncClient | None = None,
) -> CryptoSummary:
    wallets = parse_wallets(raw_wallets)
    if not api_key.strip() or not wallets:
        return CryptoSummary()

    headers = {
        "Authorization": _build_basic_auth_header(api_key.strip()),
        "Accept": "application/json",
    }

    total_value = 0.0
    total_prev_1d = 0.0
    total_pnl_eur = 0.0

    async def _fetch_all(http_client: httpx.AsyncClient) -> None:
        nonlocal total_value, total_prev_1d, total_pnl_eur
        for address in wallets:
            url = ZERION_PORTFOLIO_URL.format(address=address)
            try:
                resp = await http_client.get(
                    url,
                    params={"currency": "eur"},
                    headers=headers,
                )
                resp.raise_for_status()
                value, change_1d_eur, pnl_eur = _extract_wallet_metrics(resp.json())
                total_value += value
                total_prev_1d += value - change_1d_eur
                total_pnl_eur += pnl_eur
            except (httpx.TimeoutException, httpx.HTTPStatusError, httpx.RequestError, ValueError) as exc:
                logger.warning("Zerion API error for wallet %s: %s", address, exc)

    if client is not None:
        await _fetch_all(client)
    else:
        async with httpx.AsyncClient(timeout=timeout_seconds) as new_client:
            await _fetch_all(new_client)

    daily_change_pct = (
        ((total_value - total_prev_1d) / total_prev_1d) * 100.0
        if total_prev_1d > 0.0
        else 0.0
    )
    cost_basis = total_value - total_pnl_eur
    pnl_pct = (total_pnl_eur / cost_basis) * 100.0 if cost_basis > 0.0 else 0.0

    return CryptoSummary(
        value=round(total_value, 2),
        pnl_eur=round(total_pnl_eur, 2),
        pnl_pct=round(pnl_pct, 2),
        daily_change_pct=round(daily_change_pct, 2),
    )
