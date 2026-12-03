import argparse
import os
from pathlib import Path

from database import (
    DEFAULT_DB_PATH,
    delete_position,
    get_cash,
    init_db,
    list_positions,
    set_cash,
    upsert_position,
)


def _resolve_db_path() -> Path:
    raw = os.getenv("DB_PATH")
    if not raw:
        return DEFAULT_DB_PATH
    p = Path(raw)
    return p if p.is_absolute() else Path(__file__).resolve().parent / p


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Gestion locale du PEA (pea_positions.db)")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialise la base SQLite")

    p_upsert = sub.add_parser("upsert", help="Ajoute ou met à jour une position PEA")
    p_upsert.add_argument("--isin", required=True, help="Code ISIN (ex: FR0011869353)")
    p_upsert.add_argument("--ticker", required=True, help="Ticker Yahoo/Euronext (ex: EWLD.PA)")
    p_upsert.add_argument("--name", default="", help="Libellé de la ligne")
    p_upsert.add_argument("--qty", type=float, required=True, help="Quantité détenue")
    p_upsert.add_argument("--pru", type=float, required=True, help="Prix de revient unitaire (EUR)")

    p_remove = sub.add_parser("remove", help="Supprime une position par ISIN ou ticker")
    p_remove.add_argument("--id", required=True, help="ISIN ou ticker à supprimer")

    p_cash = sub.add_parser("set-cash", help="Définit le solde espèces PEA (EUR)")
    p_cash.add_argument("amount", type=float, help="Montant en euros")

    sub.add_parser("list", help="Affiche les positions PEA et les espèces")
    return parser


def main() -> None:
    args = build_parser().parse_args()
    db_path = _resolve_db_path()

    if args.command == "init":
        init_db(db_path)
        print(f"Base initialisée : {db_path}")
    elif args.command == "upsert":
        init_db(db_path)
        upsert_position(db_path, args.isin, args.ticker, args.name, args.qty, args.pru)
        print(f"Position enregistrée : {args.ticker.upper()} ({args.isin.upper()})")
    elif args.command == "remove":
        init_db(db_path)
        if delete_position(db_path, args.id):
            print(f"Position supprimée : {args.id.upper()}")
        else:
            print(f"Aucune position trouvée pour : {args.id}")
    elif args.command == "set-cash":
        init_db(db_path)
        set_cash(db_path, args.amount)
        print(f"Espèces PEA définies à : {args.amount:.2f} EUR")
    elif args.command == "list":
        init_db(db_path)
        positions = list_positions(db_path)
        cash = get_cash(db_path)
        if not positions:
            print("Aucune position PEA.")
        else:
            for pos in positions:
                total = pos["quantity"] * pos["pru"]
                print(
                    f"{pos['ticker']:<10} {pos['isin']:<14} "
                    f"qty={pos['quantity']:g} pru={pos['pru']:.2f} "
                    f"cost={total:.2f} EUR  {pos['name']}"
                )
        print(f"Espèces : {cash:.2f} EUR")


if __name__ == "__main__":
    main()
