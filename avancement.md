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
- [ ] Étape 1 : Micro-Backend & SQLite
- [ ] Étape 2 : Agrégation Crypto Read-Only
- [ ] Étape 3 : Agrégation PEA Yahoo Finance
- [ ] Étape 4 : App Android & Widget Glance
- [ ] Étape 5 : Tests & Déploiement ADB

## Notes techniques / Fichiers créés
- `AGENTS.md` : Règles strictes d'architecture, sécurité (Crypto Read-Only, PEA sans scraping), contrat JSON, authentification, contraintes Android et discipline de code.
- `avancement.md` : Journal de suivi du projet et état d'avancement des étapes.
