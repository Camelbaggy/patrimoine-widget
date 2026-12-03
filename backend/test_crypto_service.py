import base64
import os
import sys
from pathlib import Path
import unittest
from unittest.mock import AsyncMock, patch

import httpx
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("API_BEARER_TOKEN", "test_token")

from crypto_service import CryptoSummary, fetch_crypto_summary  # noqa: E402
from main import app, cache  # noqa: E402
from pea_service import PeaSummary  # noqa: E402


class TestCryptoService(unittest.IsolatedAsyncioTestCase):
    async def test_empty_config_returns_zeros(self) -> None:
        summary = await fetch_crypto_summary(api_key="", raw_wallets="0xabc")
        self.assertEqual(summary, CryptoSummary(0.0, 0.0, 0.0, 0.0))

        summary2 = await fetch_crypto_summary(api_key="zk_test", raw_wallets=" , ")
        self.assertEqual(summary2, CryptoSummary(0.0, 0.0, 0.0, 0.0))

    async def test_multi_wallet_aggregation(self) -> None:
        expected_auth = "Basic " + base64.b64encode(b"zk_test:").decode("ascii")
        seen_urls: list[str] = []

        def handler(request: httpx.Request) -> httpx.Response:
            self.assertEqual(request.headers.get("Authorization"), expected_auth)
            self.assertEqual(request.url.params.get("currency"), "eur")
            seen_urls.append(request.url.path)

            if "0x111" in request.url.path:
                return httpx.Response(
                    200,
                    json={
                        "data": {
                            "attributes": {
                                "total": {"positions": 1100.0},
                                "changes": {"absolute_1d": 100.0, "percent_1d": 10.0},
                                "pnl": {"absolute": 200.0},
                            }
                        }
                    },
                )
            if "0x222" in request.url.path:
                return httpx.Response(
                    200,
                    json={
                        "data": {
                            "attributes": {
                                "total": {"positions": 900.0},
                                "changes": {"absolute_1d": -100.0, "percent_1d": -10.0},
                                "pnl": {"absolute": -50.0},
                            }
                        }
                    },
                )
            return httpx.Response(404)

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            summary = await fetch_crypto_summary(
                api_key="zk_test",
                raw_wallets="0x111, 0x222",
                client=client,
            )

        self.assertEqual(len(seen_urls), 2)
        self.assertEqual(summary.value, 2000.0)
        self.assertEqual(summary.pnl_eur, 150.0)
        # cost basis = 2000 - 150 = 1850 -> 150 / 1850 * 100 = 8.11%
        self.assertEqual(summary.pnl_pct, 8.11)
        # prev_1d = (1100 - 100) + (900 - (-100)) = 1000 + 1000 = 2000 -> 0.0%
        self.assertEqual(summary.daily_change_pct, 0.0)

    async def test_http_error_is_handled_gracefully(self) -> None:
        def handler(request: httpx.Request) -> httpx.Response:
            if "0xbad" in request.url.path:
                return httpx.Response(500)
            return httpx.Response(
                200,
                json={
                    "data": {
                        "attributes": {
                            "total": {"positions": 550.0},
                            "changes": {"absolute_1d": 50.0, "percent_1d": 10.0},
                        }
                    }
                },
            )

        transport = httpx.MockTransport(handler)
        async with httpx.AsyncClient(transport=transport) as client:
            summary = await fetch_crypto_summary(
                api_key="zk_test",
                raw_wallets="0xbad,0xgood",
                client=client,
            )

        self.assertEqual(summary.value, 550.0)
        self.assertEqual(summary.daily_change_pct, 10.0)


class TestPortfolioEndpoint(unittest.TestCase):
    def test_portfolio_includes_crypto(self) -> None:
        cache._value = None
        mocked_pea = PeaSummary(value=500.0, pnl_eur=0.0, pnl_pct=0.0, daily_change_pct=0.0)
        mocked = CryptoSummary(value=1500.0, pnl_eur=300.0, pnl_pct=25.0, daily_change_pct=5.0)
        with (
            patch("main.fetch_pea_summary", new=AsyncMock(return_value=mocked_pea)),
            patch("main.fetch_crypto_summary", new=AsyncMock(return_value=mocked)),
        ):
            with TestClient(app) as client:
                resp = client.get(
                    "/api/portfolio?force_refresh=true",
                    headers={"Authorization": "Bearer test_token"},
                )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["pea"]["value"], 500.0)
        self.assertEqual(data["crypto"], {"value": 1500.0, "pnl_eur": 300.0, "pnl_pct": 25.0})
        self.assertEqual(data["total_eur"], 2000.0)
        self.assertGreater(data["daily_change_pct"], 0.0)


if __name__ == "__main__":
    unittest.main()
