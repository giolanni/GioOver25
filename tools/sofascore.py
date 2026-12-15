"""Prototipo SofaScore per le leghe Kolmonen non coperte da Diretta."""
from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from tools.prepare_input import canonical_team

ROOT = Path(__file__).resolve().parents[1]
API = "https://www.sofascore.com/api/v1"
KOLMONEN_TOURNAMENT_ID = 25914
KOLMONEN_PREFIX = "Finland_Kolmonen_"


class SofaScoreHTTPError(RuntimeError):
    """Errore HTTP con indirizzo, per distinguere un 404 da altri problemi."""
    def __init__(self, status: int, url: str):
        self.status = status
        self.url = url
        super().__init__(f"HTTP {status}: {url}")


def get_json(url: str, timeout: int = 20):
    try:
        from curl_cffi import requests
    except ImportError as exc:
        raise SystemExit(
            "SofaScore blocca i client HTTP Python standard. Installa il client TLS compatibile "
            "con Chrome con: pip install curl_cffi"
        ) from exc

    response = requests.get(
        url,
        timeout=timeout,
        impersonate="chrome",
        headers={
            "Accept": "application/json",
            "Referer": "https://www.sofascore.com/",
            "Origin": "https://www.sofascore.com",
        },
    )
    if response.status_code >= 400:
        raise SofaScoreHTTPError(response.status_code, url)
    response.raise_for_status()
    return response.json()


def norm(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.casefold())


def kolmonen_ids() -> set[str]:
    path = ROOT / "data" / "league_registry.csv"
    with path.open(encoding="utf-8-sig", newline="") as f:
        return {
            row["LeagueId"] for row in csv.DictReader(f, delimiter=";")
            if row.get("LeagueId", "").startswith(KOLMONEN_PREFIX)
        }


def build_team_index(league_ids: set[str], year: int | None = None):
    """Indice squadra-gironi da mapping stagionale e storici disponibili."""
    year = year or date.today().year
    team_groups = defaultdict(set)
    mapping = ROOT / "docs" / "maps" / f"kolmonen_{year}_team_league_map.csv"
    if mapping.is_file():
        with mapping.open(encoding="utf-8-sig", newline="") as handle:
            for row in csv.DictReader(handle, delimiter=";"):
                league = (row.get("LeagueId") or "").strip()
                if league not in league_ids:
                    continue
                for field in ("SourceTeam", "CanonicalTeam"):
                    team = (row.get(field) or "").strip()
                    if team:
                        # Conserva sia l'alias originale sia quello normalizzato dal progetto.
                        # Un nome presente in piu' gironi rimane ambiguo.
                        team_groups[norm(team)].add(league)
                        team_groups[norm(canonical_team(team))].add(league)
    else:
        print(f"[SOFASCORE WARN] Mappa Kolmonen {year} non trovata: {mapping}; "
              "uso solo gli storici disponibili.")
    results_root = ROOT / "data" / "storico" / "risultati"
    for path in results_root.glob("Finland_Kolmonen_*.csv"):
        lid = path.stem
        if lid not in league_ids:
            continue
        try:
            with path.open(encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f, delimiter=";")
                for row in reader:
                    for key in ("Home", "Away"):
                        team = row.get(key, "").strip()
                        if team:
                            team_groups[norm(team)].add(lid)
        except (UnicodeDecodeError, csv.Error):
            continue
    # Ritirata: risultati annullati, quindi assente dagli storici.
    if year == 2026 and "Finland_Kolmonen_Western_Group3" in league_ids:
        team_groups[norm(canonical_team("FC Sääripotku"))].add(
            "Finland_Kolmonen_Western_Group3"
        )
    return team_groups


def resolve_group(home: str, away: str, team_groups) -> tuple[str | None, str]:
    hg = team_groups.get(norm(canonical_team(home)), set())
    ag = team_groups.get(norm(canonical_team(away)), set())
    common = hg & ag
    if len(common) == 1:
        return next(iter(common)), "both"
    union = hg | ag
    if len(union) == 1:
        return next(iter(union)), "one-team"
    if not union:
        return None, "unknown"
    return None, "ambiguous"

def get_season_id(year: int) -> int:
    data = get_json(f"{API}/unique-tournament/{KOLMONEN_TOURNAMENT_ID}/seasons")
    for season in data.get("seasons", []):
        if str(season.get("year")) == str(year) or str(season.get("name")) == str(year):
            return int(season["id"])
    raise SystemExit(f"Stagione Kolmonen {year} non trovata su SofaScore.")


def fetch_season_events(season_id: int, direction: str):
    events = []
    page = 0
    while True:
        data = get_json(
            f"{API}/unique-tournament/{KOLMONEN_TOURNAMENT_ID}/season/"
            f"{season_id}/events/{direction}/{page}"
        )
        events.extend(data.get("events", []))
        if not data.get("hasNextPage"):
            break
        page += 1
        if page > 100:
            raise SystemExit("Troppe pagine SofaScore: interruzione di sicurezza.")
    return events


def fetch_day(day: str):
    target = date.fromisoformat(day)
    last_events = None
    try:
        season_id = get_season_id(target.year)
        # Conserva i dati storici se la richiesta delle gare future fallisce.
        last_events = fetch_season_events(season_id, "last")
        events = list(last_events)
        if target >= date.today():
            events += fetch_season_events(season_id, "next")
    except SofaScoreHTTPError as exc:
        if exc.status != 404:
            raise
        print(f"[SOFASCORE] {exc}; provo il calendario giornaliero alternativo.")
        events = []
        # Le date dei feed possono seguire UTC; includiamo i giorni adiacenti
        # e sotto filtriamo ogni evento sulla data italiana effettiva.
        for offset in (0, -1, 1):
            feed_date = target + timedelta(days=offset)
            try:
                data = get_json(f"{API}/sport/football/scheduled-events/{feed_date.isoformat()}")
            except SofaScoreHTTPError as fallback_exc:
                if last_events is not None and "/events/next/" in exc.url:
                    events = last_events
                    print(
                        f"[SOFASCORE WARN] Gare future non verificabili ({exc}); "
                        f"calendario alternativo non disponibile ({fallback_exc}). "
                        "Uso solo le gare gia' presenti nello storico della stagione: "
                        "la copertura della data richiesta potrebbe essere incompleta."
                    )
                    break
                raise RuntimeError(
                    f"Richiesta stagione fallita ({exc}); anche il calendario alternativo "
                    f"non e' disponibile ({fallback_exc})."
                ) from fallback_exc
            if not isinstance(data, dict) or not isinstance(data.get("events"), list):
                raise RuntimeError(f"Risposta calendario SofaScore non valida per {feed_date}.")
            for event in data["events"]:
                tournament = event.get("tournament") or {}
                unique_tournament = tournament.get("uniqueTournament") or {}
                if str(unique_tournament.get("id", "")) == str(KOLMONEN_TOURNAMENT_ID):
                    events.append(event)
        else:
            print(f"[SOFASCORE] Calendario alternativo: {len(events)} eventi Kolmonen nei feed consultati.")

    found = {}
    for event in events:
        ts = event.get("startTimestamp")
        if not ts:
            continue
        event_day = datetime.fromtimestamp(ts, ZoneInfo("Europe/Rome")).date()
        if event_day == target:
            found[event.get("id", (event.get("homeTeam", {}).get("name"), event.get("awayTeam", {}).get("name")))] = event
    return list(found.values())


def main():
    p = argparse.ArgumentParser(description="Test SofaScore -> GioOver25 per Finland Kolmonen.")
    p.add_argument("--date", required=True, help="Data YYYY-MM-DD")
    p.add_argument("--dry-run", action="store_true", help="Non scrive file (modalita prototipo).")
    args = p.parse_args()
    target = date.fromisoformat(args.date)

    lids = kolmonen_ids()
    team_groups = build_team_index(lids, target.year)
    events = fetch_day(args.date)

    print(f"[SOFASCORE] Data: {target.isoformat()}")
    print(f"[SOFASCORE] LeagueId Kolmonen nel registry: {len(lids)}")
    print(f"[SOFASCORE] Squadre indicizzate dagli storici: {len(team_groups)}")
    print(f"[SOFASCORE] Partite Kolmonen trovate: {len(events)}")

    resolved = 0
    unresolved = 0
    rows = []
    for event in sorted(events, key=lambda e: e.get("startTimestamp", 0)):
        home = event.get("homeTeam", {}).get("name", "")
        away = event.get("awayTeam", {}).get("name", "")
        ts = event.get("startTimestamp")
        dt = datetime.fromtimestamp(ts).astimezone() if ts else None
        actual_date = dt.date().isoformat() if dt else args.date
        tm = dt.strftime("%H:%M") if dt else "??:??"
        lid, method = resolve_group(home, away, team_groups)
        hs = event.get("homeScore", {}).get("current")
        aas = event.get("awayScore", {}).get("current")
        score = f"{hs}-{aas}" if hs is not None and aas is not None else "-"
        state = event.get("status", {}).get("type", "")
        marker = lid or f"NON RISOLTA:{method}"
        print(f"  {tm} {home} - {away} {score} [{marker}] status={state}")
        if lid:
            resolved += 1
            rows.append((lid, actual_date, home, away, hs, aas, state))
        else:
            unresolved += 1

    print(f"[SOFASCORE] Risolte: {resolved} | Non risolte: {unresolved}")
    if args.dry_run:
        print("[DRY-RUN] Nessun CSV modificato.")


if __name__ == "__main__":
    main()
