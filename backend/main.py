from contextlib import asynccontextmanager
from datetime import datetime, timezone
import hmac
from pathlib import Path
import time

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from pydantic_settings import BaseSettings, SettingsConfigDict

from crypto_service import fetch_crypto_summary
from database import get_cash, init_db, list_positions

BASE_DIR = Path(__file__).resolve().parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    api_bearer_token: str
    db_path: Path = Path("pea_positions.db")
    cache_ttl_seconds: int = 60
    zerion_api_key: str = ""
    crypto_wallets: str = ""

    @property
    def resolved_db_path(self) -> Path:
        return self.db_path if self.db_path.is_absolute() else BASE_DIR / self.db_path


class AssetSummary(BaseModel):
    value: float
    pnl_eur: float
    pnl_pct: float


class PortfolioResponse(BaseModel):
    total_eur: float
    daily_change_pct: float
    pea: AssetSummary
    crypto: AssetSummary
    updated_at: str


class TTLCache:
    def __init__(self, ttl_seconds: int = 60) -> None:
        self._ttl = ttl_seconds
        self._value: PortfolioResponse | None = None
        self._expires_at: float = 0.0

    def get(self) -> PortfolioResponse | None:
        if self._value is not None and time.monotonic() < self._expires_at:
            return self._value
        return None

    def set(self, value: PortfolioResponse) -> None:
        self._value = value
        self._expires_at = time.monotonic() + self._ttl


settings = Settings()
cache = TTLCache(ttl_seconds=settings.cache_ttl_seconds)
bearer_scheme = HTTPBearer(auto_error=False)


def verify_bearer_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if (
        credentials is None
        or credentials.scheme.lower() != "bearer"
        or not hmac.compare_digest(credentials.credentials, settings.api_bearer_token)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials


async def build_portfolio_snapshot(db_path: Path) -> PortfolioResponse:
    positions = list_positions(db_path)
    cash = get_cash(db_path)
    pea_cost = sum(p["quantity"] * p["pru"] for p in positions) + cash

    pea = AssetSummary(value=round(pea_cost, 2), pnl_eur=0.0, pnl_pct=0.0)
    crypto_data = await fetch_crypto_summary(
        api_key=settings.zerion_api_key,
        raw_wallets=settings.crypto_wallets,
    )
    crypto = AssetSummary(
        value=crypto_data.value,
        pnl_eur=crypto_data.pnl_eur,
        pnl_pct=crypto_data.pnl_pct,
    )
    total_eur = round(pea.value + crypto.value, 2)

    factor = 1.0 + (crypto_data.daily_change_pct / 100.0)
    crypto_prev = crypto.value / factor if factor != 0.0 else crypto.value
    total_prev = pea.value + crypto_prev
    daily_change_pct = (
        round(((total_eur - total_prev) / total_prev) * 100.0, 2)
        if total_prev > 0.0
        else 0.0
    )

    return PortfolioResponse(
        total_eur=total_eur,
        daily_change_pct=daily_change_pct,
        pea=pea,
        crypto=crypto,
        updated_at=datetime.now(timezone.utc).isoformat(),
    )


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db(settings.resolved_db_path)
    yield


app = FastAPI(title="Patrimoine Widget API", lifespan=lifespan)


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/portfolio", response_model=PortfolioResponse)
async def get_portfolio(
    force_refresh: bool = False,
    _token: str = Depends(verify_bearer_token),
) -> PortfolioResponse:
    if not force_refresh:
        cached = cache.get()
        if cached is not None:
            return cached

    snapshot = await build_portfolio_snapshot(settings.resolved_db_path)
    cache.set(snapshot)
    return snapshot
