import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent))

os.environ.setdefault("API_BEARER_TOKEN", "test_token")

from crypto_service import CryptoSummary  # noqa: E402
from database import init_db, set_cash, upsert_position  # noqa: E402
from main import app, cache  # noqa: E402
from pea_service import PeaSummary, compute_pea_summary  # noqa: E402


class TestPeaService(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self._tmp_dir.name) / "test_pea.db"
        init_db(self.db_path)

    def tearDown(self) -> None:
        self._tmp_dir.cleanup()

    def test_empty_db_returns_zeros(self) -> None:
        summary = compute_pea_summary(self.db_path)
        self.assertEqual(summary, PeaSummary(0.0, 0.0, 0.0, 0.0))

    def test_valuation_with_positions_and_cash(self) -> None:
        upsert_position(self.db_path, "LU1681043599", "CW8.PA", "Amundi MSCI World", 10.0, 400.0)
        upsert_position(self.db_path, "FR0000121014", "MC.PA", "LVMH", 2.0, 700.0)
        set_cash(self.db_path, 600.0)

        quotes = {
            "CW8.PA": {"regularMarketPrice": 500.0, "previousClose": 490.0},
            "MC.PA": {"regularMarketPrice": None, "previousClose": 650.0},
        }

        def fake_ticker(symbol: str) -> MagicMock:
            mock_t = MagicMock()
            mock_t.info = quotes[symbol]
            return mock_t

        with patch("pea_service.yf.Ticker", side_effect=fake_ticker):
            summary = compute_pea_summary(self.db_path)

        # value = (10 * 500) + (2 * 650) + 600 = 5000 + 1300 + 600 = 6900.0
        # cost = (10 * 400) + (2 * 700) = 5400.0
        # pnl_eur = 10*(500-400) + 2*(650-700) = 1000 - 100 = 900.0
        # pnl_pct = 900 / 5400 * 100 = 16.67%
        # prev_value = (10 * 490) + (2 * 650) + 600 = 4900 + 1300 + 600 = 6800.0
        # daily_change_pct = (6900 - 6800) / 6800 * 100 = 1.47%
        self.assertEqual(summary.value, 6900.0)
        self.assertEqual(summary.pnl_eur, 900.0)
        self.assertEqual(summary.pnl_pct, 16.67)
        self.assertEqual(summary.daily_change_pct, 1.47)

    def test_aberrant_spike_and_zero_price_fallbacks(self) -> None:
        upsert_position(self.db_path, "LU1681043599", "CW8.PA", "Amundi MSCI World", 5.0, 400.0)
        upsert_position(self.db_path, "FR0000120271", "TTE.PA", "TotalEnergies", 10.0, 60.0)
        upsert_position(self.db_path, "FR0000131104", "BNP.PA", "BNP Paribas", 4.0, 50.0)

        def fake_ticker(symbol: str) -> MagicMock:
            if symbol == "CW8.PA":
                mock_t = MagicMock()
                # +100% spike -> should fallback to previousClose (450.0)
                mock_t.info = {"regularMarketPrice": 900.0, "previousClose": 450.0}
                return mock_t
            if symbol == "TTE.PA":
                mock_t = MagicMock()
                # Zero price & no previousClose -> should fallback to PRU (60.0)
                mock_t.info = {"regularMarketPrice": 0.0, "previousClose": None}
                return mock_t
            raise RuntimeError("Yahoo Finance unavailable")

        with patch("pea_service.yf.Ticker", side_effect=fake_ticker):
            summary = compute_pea_summary(self.db_path)

        # CW8: 5 * 450 = 2250 (pnl +250)
        # TTE: 10 * 60 = 600 (pnl 0)
        # BNP: 4 * 50 = 200 (pnl 0)
        # total_value = 3050.0, total_cost = 2000 + 600 + 200 = 2800.0
        # pnl_eur = 250.0, pnl_pct = 250 / 2800 * 100 = 8.93%
        # daily_change_pct = 0.0%
        self.assertEqual(summary.value, 3050.0)
        self.assertEqual(summary.pnl_eur, 250.0)
        self.assertEqual(summary.pnl_pct, 8.93)
        self.assertEqual(summary.daily_change_pct, 0.0)

    def test_portfolio_endpoint_combines_pea_and_crypto(self) -> None:
        cache._value = None
        mocked_pea = PeaSummary(value=2040.0, pnl_eur=240.0, pnl_pct=13.33, daily_change_pct=2.0)
        mocked_crypto = CryptoSummary(value=1100.0, pnl_eur=100.0, pnl_pct=10.0, daily_change_pct=10.0)

        with (
            patch("main.fetch_pea_summary", new=AsyncMock(return_value=mocked_pea)),
            patch("main.fetch_crypto_summary", new=AsyncMock(return_value=mocked_crypto)),
        ):
            with TestClient(app) as client:
                resp = client.get(
                    "/api/portfolio?force_refresh=true",
                    headers={"Authorization": "Bearer test_token"},
                )

        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertEqual(data["pea"], {"value": 2040.0, "pnl_eur": 240.0, "pnl_pct": 13.33})
        self.assertEqual(data["crypto"], {"value": 1100.0, "pnl_eur": 100.0, "pnl_pct": 10.0})
        self.assertEqual(data["total_eur"], 3140.0)
        # pea_prev = 2040 / 1.02 = 2000.0; crypto_prev = 1100 / 1.10 = 1000.0
        # total_prev = 3000.0 -> (3140 - 3000) / 3000 * 100 = 4.67%
        self.assertEqual(data["daily_change_pct"], 4.67)


if __name__ == "__main__":
    unittest.main()
