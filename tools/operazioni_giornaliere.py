"""Cicli operativi per risultati e pronostici."""
from __future__ import annotations

import argparse
import csv
import subprocess
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def target_date(kind: str, argv=None, *, today=None) -> date:
    today = today or date.today()
    parser = argparse.ArgumentParser(
        description="Aggiorna risultati" if kind == "risultati" else "Genera pronostici"
    )
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--date", type=date.fromisoformat, metavar="AAAA-MM-GG")
    group.add_argument("--today", action="store_true", help="Giornata odierna")
    if kind == "risultati":
        group.add_argument("--yesterday", action="store_true", help="Giornata precedente (default)")
    else:
        group.add_argument("--tomorrow", action="store_true", help="Giornata di domani")
        group.add_argument("--aftertomorrow", action="store_true", help="Giornata di dopodomani")
    args = parser.parse_args(argv)
    if args.date:
        selected = args.date
    elif args.today:
        selected = today
    elif kind == "risultati":
        selected = today - timedelta(days=1)
    elif args.tomorrow:
        selected = today + timedelta(days=1)
    elif args.aftertomorrow:
        selected = today + timedelta(days=2)
    else:
        selected = today
    if kind == "risultati" and selected > today:
        parser.error("La data dei risultati non puo' essere futura.")
    if kind == "pronostici" and selected > today + timedelta(days=2):
        parser.error("La data dei pronostici non puo' superare dopodomani.")
    return selected


def run(*args: str) -> None:
    command = [sys.executable, *args]
    print(f"[OPERAZIONE] {' '.join(command)}", flush=True)
    subprocess.run(command, cwd=ROOT, check=True)


def checked_rows(path: Path, target: date) -> list[dict]:
    if not path.is_file():
        raise RuntimeError(f"File di input non trovato: {path}")
    with path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle, delimiter=";")
        if not reader.fieldnames or "MatchDate" not in reader.fieldnames:
            raise RuntimeError(f"Colonna MatchDate mancante in {path}")
        rows = list(reader)
    if any((row.get("MatchDate") or "").strip() != target.isoformat() for row in rows):
        raise RuntimeError(f"Il file {path} contiene date diverse da {target}; operazione interrotta.")
    return rows


def results(target: date) -> None:
    run("getresults.py", "--date", target.isoformat())
    path = Path("data/input_risultati/risultati.csv")
    if not checked_rows(ROOT / path, target):
        print(f"[RISULTATI] Nessun risultato importabile per {target}; aggiorno il report e le schedine GS1.")
        run("-m", "gioover25.results_report", "--date", target.isoformat())
        return
    run("-m", "gioover25.append_results", str(path))


def predictions(target: date) -> None:
    run("getmatches.py", "--date", target.isoformat(), "--require-matches")
    path = Path("data/input_partite/partite.csv")
    if not checked_rows(ROOT / path, target):
        raise RuntimeError(f"Nessuna partita per {target}; ranking interrotto.")
    run("-m", "gioover25.rank_matches_v2", str(path), "--engine", "all")
