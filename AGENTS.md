# AGENTS.md — Règles du projet

## Architecture
- **Architecture découplée** : micro-backend Python (FastAPI) d'un côté, application Android native (Kotlin, Jetpack Compose, Jetpack Glance) de l'autre.

## Sécurité Crypto
- **100 % Read-Only** : adresses publiques on-chain via API Zerion + clés API CEX strictement en lecture seule + cours en euros via CoinGecko.
- **Aucune clé en dur** : utiliser un fichier `.env` ignoré par Git.

## Sécurité PEA Fortuneo
- **Zéro web scraping**.
- Base SQLite locale (`pea_positions.db`) stockant ISIN/ticker Euronext, quantité, PRU et espèces, couplée aux cotations publiques Yahoo Finance.

## Contrat JSON unique
Le backend expose un contrat JSON unique :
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

## Authentification
- Endpoint backend protégé par un en-tête `Authorization: Bearer <TOKEN>`.

## Contraintes Android
- `WorkManager` avec `PeriodicWorkRequest` à **15 minutes minimum**.
- Gestion du mode Doze : affichage de `updated_at` et bouton de rafraîchissement manuel sur le widget.

## Discipline de tokens
- Code concis, modulaire, sans commentaires superflus.

## Gestion Git
- À la fin de chaque étape validée, exécuter systématiquement `git add .`, un `git commit` avec un message clair résumant l'étape, et `git push` vers le dépôt GitHub.
