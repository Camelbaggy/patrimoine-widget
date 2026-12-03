# Journal d'avancement — patrimoine-widget

## Architecture & Contrat JSON (Validée)
- **Architecture** : Micro-backend Python (FastAPI) + Application Android native (Kotlin, Jetpack Compose, Jetpack Glance).
- **Authentification** : `Authorization: Bearer <TOKEN>`.
- **Contrat JSON unique** :
```json
{
  "total_eur": float,
  "daily_change_pct": float,
  "pea": {
    "value": float,
    "pnl_eur": float,
    "pnl_pct": float
  },
  "crypto": {
    "value": float,
    "pnl_eur": float,
    "pnl_pct": float
  },
  "updated_at": "ISO8601"
}
```

## Étapes
- [x] Étape 0 : Initialisation
- [x] Étape 1 : Micro-Backend & SQLite
- [ ] Étape 2 : Agrégation Crypto Read-Only
- [ ] Étape 3 : Agrégation PEA Yahoo Finance
- [ ] Étape 4 : App Android & Widget Glance
- [ ] Étape 5 : Tests & Déploiement ADB

## Notes techniques / Fichiers créés
- `AGENTS.md` : Règles strictes d'architecture, sécurité (Crypto Read-Only, PEA sans scraping), contrat JSON, authentification, contraintes Android et discipline de code.
- `avancement.md` : Journal de suivi du projet et état d'avancement des étapes.
- `.gitignore` : Ignore `.env`, bases SQLite (`*.db`), caches Python et environnements virtuels (`.venv/`).
- `backend/requirements.txt` : Dépendances Python (`fastapi`, `uvicorn[standard]`, `pydantic`, `pydantic-settings`, `httpx`, `yfinance`).
- `backend/.env.example` : Modèle de configuration (`API_BEARER_TOKEN`, `DB_PATH`, `CACHE_TTL_SECONDS`).
- `backend/database.py` : Couche SQLite pour `pea_positions.db` (tables `positions` et `cash`).
- `backend/manage_pea.py` : CLI de gestion locale du PEA (`init`, `upsert`, `remove`, `set-cash`, `list`).
  - `python manage_pea.py init`
  - `python manage_pea.py upsert --isin <ISIN> --ticker <TICKER> --name "<NOM>" --qty <QTE> --pru <PRU>`
  - `python manage_pea.py remove --id <ISIN_OU_TICKER>`
  - `python manage_pea.py set-cash <MONTANT_EUR>`
  - `python manage_pea.py list`
- `backend/main.py` : API FastAPI avec `GET /health` et `GET /api/portfolio` (auth `Authorization: Bearer <API_BEARER_TOKEN>`, cache TTL 60s, contrat JSON unique).
