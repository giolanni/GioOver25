"""
===============================================================================
GioOver2.5 - Importazione e aggiornamento dei risultati
===============================================================================

SCOPO
-----
Questo script importa i risultati contenuti in un file CSV, aggiorna gli
storici cumulativi delle singole leghe, rigenera le classifiche correnti,
aggiorna MatchStatus e risultati negli storici ranking e ricostruisce la mappa statistica
Over 2.5 delle leghe.

Lo script gestisce inoltre:

1. partite rinviate o posticipate;
2. archiviazione del file di input elaborato;
3. controllo di possibili duplicati con:
   - stessa squadra di casa;
   - stessa squadra in trasferta;
   - stesso risultato HG/AG;
   - data differente.

FORMATO DEL FILE DI INPUT
-------------------------
Il file normalmente utilizzato è:

    data/input_risultati/risultati.csv

Header previsto:

    LeagueId;Round;MatchDate;Home;Away;HG;AG;Status;Notes

Esempio di partita conclusa:

    Finland_Ykkonen;15;2026-07-12;KPV;TPV;2;1;FINALE;

Esempio di partita rinviata:

    Australia_NPLACT;18;2026-07-12;Canberra Olympic;Tigers FC;;;RINVIATA;

STATUS SUPPORTATI
-----------------
    FINALE
    RINVIATA
    POSTICIPATA

Se Status è vuoto ma HG e AG sono presenti, la riga viene considerata FINALE.

GESTIONE DELLE PARTITE RINVIATE
-------------------------------
Le partite rinviate o posticipate non vengono inserite negli storici risultati
e quindi non entrano nelle classifiche.

Vengono registrate in:

    data/storico/partite_posticipate.csv

Quando successivamente arriva un risultato finale con:

    stessa LeagueId
    stessa Home
    stessa Away

la partita viene rimossa dal registro delle posticipate e viene importata con
la nuova MatchDate.

GESTIONE DEI POSSIBILI DUPLICATI
--------------------------------
Prima di aggiungere un nuovo risultato, lo script cerca nello storico della
lega partite con:

    stessa Home
    stessa Away
    stesso HG
    stesso AG
    data differente

Caso A - differenza inferiore a 5 giorni
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Se la differenza assoluta tra le date è compresa tra 1 e 4 giorni, il sistema
considera il nuovo record come una correzione della data.

La partita esistente viene aggiornata con:

    nuova MatchDate
    nuovo Round, se disponibile
    nuove Notes, se non vuote

La nuova riga non viene aggiunta come seconda partita.

Caso B - differenza uguale o superiore a 5 giorni
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~
Il sistema non decide automaticamente che si tratti di un errore, perché le
stesse squadre possono affrontarsi più volte e ottenere lo stesso risultato.

La nuova partita viene quindi importata normalmente e il caso viene registrato
nel file:

    data/debug/duplicati_risultati_suspect.csv

Il report serve per una verifica manuale successiva.

ARCHIVIAZIONE DEL FILE DI INPUT
-------------------------------
Dopo un'importazione conclusa senza errori, il file di input viene copiato in:

    data/input_risultati/storico/

con un nome del tipo:

    risultati_20260712_15304512.csv

Il file originale non viene spostato né cancellato.

FILE LETTI
----------
    data/input_risultati/risultati.csv
    data/storico/risultati/*.csv
    data/storico/partite_posticipate.csv
    data/storico/ranking/*/storico_ranking_*.csv

FILE SCRITTI
------------
    data/storico/risultati/<LeagueId>.csv
    data/storico/classifiche_calcolate/<LeagueId>.csv
    data/storico/partite_posticipate.csv
    data/debug/duplicati_risultati_suspect.csv
    data/input_risultati/storico/risultati_YYYYMMDD_XXXXXXXX.csv

MODALITÀ D'USO
--------------
Dalla cartella principale del progetto:

    python -m gioover25.append_results data/input_risultati/risultati.csv

L'aggiornamento ordinario del Laboratory è incrementale e non rigenera le
analisi sperimentali pesanti. Per richiedere anche la ricostruzione completa:

    python -m gioover25.append_results data/input_risultati/risultati.csv --full-analysis

LIMITAZIONI
-----------
Il controllo dei duplicati usa stessa lega, stesse squadre e stesso risultato.

Un caso con differenza di almeno 5 giorni viene soltanto segnalato: non viene
eliminato né corretto automaticamente.

===============================================================================
"""

import argparse
import contextlib
import io
import re
import csv
import shutil
from collections import defaultdict
from datetime import date, datetime
from pathlib import Path
import subprocess
import sys

from .history import MatchResult, read_results_file, write_results_file
from .registry import get_league_info
from .standings import generate_current_standings_file
from .ranking_history import (
    sync_postponed_statuses_all_engines,
    update_finished_matches,
)
from gioover25.league_over_map import rebuild_league_over_map
from gioover25.engines.factory import get_available_engines
from .team_names import normalize_team_name



INPUT_REQUIRED_COLUMNS = {
    "LeagueId",
    "Round",
    "MatchDate",
    "Home",
    "Away",
    "HG",
    "AG",
}

RESULTS_DIR = Path("data/storico/risultati")
STANDINGS_DIR = Path("data/storico/classifiche_calcolate")

INPUT_RESULTS_ARCHIVE_DIR = Path(
    "data/input_risultati/storico"
)

POSTPONED_FILE = Path(
    "data/storico/partite_posticipate.csv"
)

DEBUG_DIR = Path("data/debug")

SUSPECT_DUPLICATES_FILE = (
    DEBUG_DIR
    / "duplicati_risultati_suspect.csv"
)

RANKING_HISTORY_DIR = Path(
    "data/storico/ranking"
)

POSTPONED_FIELDNAMES = [
    "LeagueId",
    "Round",
    "MatchDate",
    "Home",
    "Away",
    "Status",
    "Notes",
]

SUSPECT_DUPLICATES_FIELDNAMES = [
    "DetectedAt",
    "LeagueId",
    "ExistingDate",
    "NewDate",
    "DaysDifference",
    "Home",
    "Away",
    "HG",
    "AG",
    "ExistingRound",
    "NewRound",
    "ExistingNotes",
    "NewNotes",
    "SourceInputFile",
    "Status",
]

POSTPONED_STATUSES = {
    "RINVIATA",
    "POSTICIPATA",
    "NOT_FOUND",
}

CLOSE_DUPLICATE_MAX_DAYS = 4


def _get_ranking_history_engines() -> list[str]:
    """
    Restituisce tutti gli engine che possiedono uno storico ranking.

    Include anche engine storici non più restituiti da get_available_engines(),
    così i relativi CSV continuano a ricevere i risultati finali.
    """
    engine_names = set(
        get_available_engines()
    )

    if RANKING_HISTORY_DIR.exists():
        for engine_dir in RANKING_HISTORY_DIR.iterdir():
            if not engine_dir.is_dir():
                continue

            history_file = (
                engine_dir
                / f"storico_ranking_{engine_dir.name}.csv"
            )

            if history_file.exists():
                engine_names.add(
                    engine_dir.name
                )

    return sorted(
        engine_names
    )


def _optional_int(value: str) -> int | None:
    raw = str(value or "").strip()

    if raw == "":
        return None

    return int(raw)


def _parse_match_date(value) -> date | None:
    raw = str(value or "").strip()

    if not raw:
        return None

    try:
        return date.fromisoformat(raw)
    except ValueError:
        return None


def _match_key(
    league_id: str,
    match: MatchResult,
) -> tuple[str, str, str]:
    return (
        str(match.date).strip(),
        normalize_team_name(league_id, match.home),
        normalize_team_name(league_id, match.away),
    )



def _assert_no_exact_match_duplicates(
    league_id: str,
    matches: list[MatchResult],
) -> None:
    """Blocca il salvataggio se lo storico contiene la stessa partita due volte."""
    seen: dict[tuple[str, str, str], MatchResult] = {}

    for match in matches:
        key = _match_key(league_id, match)
        previous = seen.get(key)

        if previous is None:
            seen[key] = match
            continue

        raise ValueError(
            "Duplicato partita nello storico: "
            f"{league_id} | {match.date} | "
            f"{match.home} - {match.away} | "
            f"round {previous.round} e {match.round}. "
            "Correggere lo storico prima di proseguire."
        )


def _postponed_key(
    league_id: str,
    home: str,
    away: str,
) -> tuple[str, str, str]:
    return (
        league_id.strip(),
        normalize_team_name(league_id, home),
        normalize_team_name(league_id, away),
    )


def _same_teams_and_result(
    league_id: str,
    first: MatchResult,
    second: MatchResult,
) -> bool:
    return (
        normalize_team_name(league_id, first.home)
        == normalize_team_name(league_id, second.home)
        and normalize_team_name(league_id, first.away)
        == normalize_team_name(league_id, second.away)
        and first.home_goals
        == second.home_goals
        and first.away_goals
        == second.away_goals
    )


def _find_same_result_matches(
    league_id: str,
    new_match: MatchResult,
    existing_matches: list[MatchResult],
) -> list[tuple[MatchResult, int]]:
    new_date = _parse_match_date(
        new_match.date
    )

    if new_date is None:
        return []

    candidates = []

    for existing in existing_matches:
        if not _same_teams_and_result(
            league_id,
            existing,
            new_match,
        ):
            continue

        existing_date = _parse_match_date(
            existing.date
        )

        if existing_date is None:
            continue

        days_difference = abs(
            (new_date - existing_date).days
        )

        if days_difference == 0:
            continue

        candidates.append(
            (
                existing,
                days_difference,
            )
        )

    candidates.sort(
        key=lambda item: item[1]
    )

    return candidates


def _build_suspect_row(
    *,
    league_id: str,
    existing_match: MatchResult,
    new_match: MatchResult,
    days_difference: int,
    input_file: str | Path,
) -> dict:
    return {
        "DetectedAt": datetime.now().isoformat(
            timespec="seconds"
        ),
        "LeagueId": league_id,
        "ExistingDate": str(
            existing_match.date
        ).strip(),
        "NewDate": str(
            new_match.date
        ).strip(),
        "DaysDifference": str(
            days_difference
        ),
        "Home": new_match.home,
        "Away": new_match.away,
        "HG": str(
            new_match.home_goals
        ),
        "AG": str(
            new_match.away_goals
        ),
        "ExistingRound": str(
            existing_match.round
        ),
        "NewRound": str(
            new_match.round
        ),
        "ExistingNotes": str(
            existing_match.notes or ""
        ),
        "NewNotes": str(
            new_match.notes or ""
        ),
        "SourceInputFile": str(
            input_file
        ),
        "Status": "DA_VERIFICARE",
    }


def _suspect_key(
    row: dict,
) -> tuple[str, str, str, str, str, str, str]:
    league_id = str(
        row.get("LeagueId", "")
    ).strip()

    return (
        league_id,
        normalize_team_name(league_id, row.get("Home", "")),
        normalize_team_name(league_id, row.get("Away", "")),
        str(
            row.get("HG", "")
        ).strip(),
        str(
            row.get("AG", "")
        ).strip(),
        str(
            row.get("ExistingDate", "")
        ).strip(),
        str(
            row.get("NewDate", "")
        ).strip(),
    )


def _append_suspect_rows(
    rows: list[dict],
) -> int:
    if not rows:
        return 0

    DEBUG_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    existing_rows = []

    if SUSPECT_DUPLICATES_FILE.exists():
        with SUSPECT_DUPLICATES_FILE.open(
            "r",
            newline="",
            encoding="utf-8-sig",
        ) as file:
            existing_rows = list(
                csv.DictReader(
                    file,
                    delimiter=";",
                )
            )

    existing_keys = {
        _suspect_key(row)
        for row in existing_rows
    }

    added = 0

    for row in rows:
        key = _suspect_key(row)

        if key in existing_keys:
            continue

        existing_rows.append(row)
        existing_keys.add(key)
        added += 1

    with SUSPECT_DUPLICATES_FILE.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=(
                SUSPECT_DUPLICATES_FIELDNAMES
            ),
            delimiter=";",
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(existing_rows)

    return added


def _resolve_round(
    league_id: str,
    row: dict,
    existing_matches: list[MatchResult],
) -> int:
    raw_round = str(
        row.get("Round", "")
    ).strip()

    if raw_round and raw_round != "?":
        return int(raw_round)

    home = normalize_team_name(
        league_id,
        row.get("Home", ""),
    )

    away = normalize_team_name(
        league_id,
        row.get("Away", ""),
    )

    home_last_round = max(
        [
            match.round
            for match in existing_matches
            if (
                normalize_team_name(league_id, match.home) == home
                or normalize_team_name(league_id, match.away) == home
            )
        ],
        default=0,
    )

    away_last_round = max(
        [
            match.round
            for match in existing_matches
            if (
                normalize_team_name(league_id, match.home) == away
                or normalize_team_name(league_id, match.away) == away
            )
        ],
        default=0,
    )

    return max(
        home_last_round,
        away_last_round,
    ) + 1


def _parse_round(value) -> int:
    raw = str(value or "").strip()

    if raw == "" or raw == "?":
        return 0

    if (
        raw.isdigit()
        and len(raw) == 8
        and raw.startswith("20")
    ):
        return 0

    return int(raw)


def _read_postponed() -> list[dict]:
    if not POSTPONED_FILE.exists():
        return []

    with POSTPONED_FILE.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        return list(
            csv.DictReader(
                file,
                delimiter=";",
            )
        )


def _write_postponed(
    rows: list[dict],
) -> None:
    POSTPONED_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    with POSTPONED_FILE.open(
        "w",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        writer = csv.DictWriter(
            file,
            fieldnames=POSTPONED_FIELDNAMES,
            delimiter=";",
            extrasaction="ignore",
        )

        writer.writeheader()
        writer.writerows(rows)


def _register_postponed(
    postponed_rows: list[dict],
    row: dict,
) -> bool:
    key = _postponed_key(
        row["LeagueId"],
        row["Home"],
        row["Away"],
    )

    for existing in postponed_rows:
        existing_key = _postponed_key(
            existing.get(
                "LeagueId",
                "",
            ),
            existing.get(
                "Home",
                "",
            ),
            existing.get(
                "Away",
                "",
            ),
        )

        if existing_key != key:
            continue

        existing["Round"] = row.get(
            "Round",
            "",
        )
        existing["MatchDate"] = row.get(
            "MatchDate",
            "",
        )
        existing["Status"] = row.get(
            "Status",
            "RINVIATA",
        )
        existing["Notes"] = row.get(
            "Notes",
            "",
        )

        return False

    postponed_rows.append(
        {
            "LeagueId": row.get(
                "LeagueId",
                "",
            ),
            "Round": row.get(
                "Round",
                "",
            ),
            "MatchDate": row.get(
                "MatchDate",
                "",
            ),
            "Home": row.get(
                "Home",
                "",
            ),
            "Away": row.get(
                "Away",
                "",
            ),
            "Status": row.get(
                "Status",
                "RINVIATA",
            ),
            "Notes": row.get(
                "Notes",
                "",
            ),
        }
    )

    return True

def _remove_postponed_if_present(
    postponed_rows: list[dict],
    league_id: str,
    home: str,
    away: str,
) -> bool:
    target_key = _postponed_key(
        league_id,
        home,
        away,
    )

    for index, existing in enumerate(
        postponed_rows
    ):
        existing_key = _postponed_key(
            existing.get(
                "LeagueId",
                "",
            ),
            existing.get(
                "Home",
                "",
            ),
            existing.get(
                "Away",
                "",
            ),
        )

        if existing_key != target_key:
            continue

        postponed_rows.pop(index)
        return True

    return False


def archive_input_results(
    input_file: str | Path,
) -> Path:
    source = Path(input_file)

    if not source.exists():
        raise FileNotFoundError(
            "File risultati da archiviare "
            f"non trovato: {source}"
        )

    INPUT_RESULTS_ARCHIVE_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    now = datetime.now()

    date_part = now.strftime(
        "%Y%m%d"
    )

    timestamp_part = now.strftime(
        "%H%M%S%f"
    )[:8]

    archive_file = (
        INPUT_RESULTS_ARCHIVE_DIR
        / (
            f"risultati_{date_part}_"
            f"{timestamp_part}.csv"
        )
    )

    counter = 1

    while archive_file.exists():
        archive_file = (
            INPUT_RESULTS_ARCHIVE_DIR
            / (
                f"risultati_{date_part}_"
                f"{timestamp_part}_{counter}.csv"
            )
        )

        counter += 1

    shutil.copy2(
        source,
        archive_file,
    )

    return archive_file


def read_input_results(
    path: str | Path,
) -> tuple[
    dict[str, list[MatchResult]],
    list[dict],
    int,
]:
    input_path = Path(path)

    if not input_path.exists():
        raise FileNotFoundError(
            "File input risultati non trovato: "
            f"{input_path}"
        )

    grouped: dict[
        str,
        list[MatchResult],
    ] = defaultdict(list)

    postponed_rows = _read_postponed()
    postponed_registered = 0

    with input_path.open(
        "r",
        newline="",
        encoding="utf-8-sig",
    ) as file:
        reader = csv.DictReader(
            file,
            delimiter=";",
        )

        missing = (
            INPUT_REQUIRED_COLUMNS
            - set(reader.fieldnames or [])
        )

        if missing:
            raise ValueError(
                "File input risultati non valido. "
                "Mancano le colonne: "
                + ", ".join(
                    sorted(missing)
                )
            )

        for row in reader:
            league_id = row[
                "LeagueId"
            ].strip()

            league_info = get_league_info(
                league_id
            )

            status = str(
                row.get(
                    "Status",
                    "",
                )
            ).strip().upper()

            hg = _optional_int(
                row.get(
                    "HG",
                    "",
                )
            )

            ag = _optional_int(
                row.get(
                    "AG",
                    "",
                )
            )

            if (
                status == ""
                and hg is not None
                and ag is not None
            ):
                status = "FINALE"

            if status in POSTPONED_STATUSES:
                row["Status"] = status

                inserted = _register_postponed(
                    postponed_rows,
                    row,
                )

                if inserted:
                    postponed_registered += 1

                continue

            if status != "FINALE":
                raise ValueError(
                    f"Status non valido per "
                    f"{league_id} | "
                    f"{row['Home']} - "
                    f"{row['Away']}: "
                    f"{status or '<vuoto>'}"
                )

            if hg is None or ag is None:
                raise ValueError(
                    f"Risultato mancante per "
                    f"{league_id} | "
                    f"{row['Home']} - "
                    f"{row['Away']}"
                )

            match_date = str(
                row.get(
                    "MatchDate",
                    "",
                )
            ).strip()

            if _parse_match_date(
                match_date
            ) is None:
                raise ValueError(
                    f"MatchDate non valida per "
                    f"{league_id} | "
                    f"{row['Home']} - "
                    f"{row['Away']}: "
                    f"{match_date or '<vuota>'}"
                )

            home_identity = normalize_team_name(league_id, row["Home"])
            away_identity = normalize_team_name(league_id, row["Away"])
            if home_identity == away_identity:
                raise ValueError(
                    "Partita non valida: Home e Away coincidono "
                    f"dopo la normalizzazione per {league_id} | "
                    f"{row['Home']} - {row['Away']}"
                )

            _remove_postponed_if_present(
                postponed_rows,
                league_id,
                row["Home"],
                row["Away"],
            )

            match = MatchResult(
                country=league_info.country,
                league=league_info.league,
                round=_parse_round(
                    row.get(
                        "Round"
                    )
                ),
                date=match_date,
                home=row[
                    "Home"
                ].strip(),
                away=row[
                    "Away"
                ].strip(),
                home_goals=hg,
                away_goals=ag,
                notes=row.get(
                    "Notes",
                    "",
                ).strip(),
            )

            grouped[
                league_id
            ].append(match)

    return (
        grouped,
        postponed_rows,
        postponed_registered,
    )


def append_results(
    input_file: str | Path,
) -> None:
    (
        grouped_matches,
        postponed_rows,
        postponed_registered,
    ) = read_input_results(
        input_file
    )

    total_added = 0
    total_duplicates = 0
    total_dates_updated = 0

    suspect_rows = []

    for league_id, new_matches in (
        grouped_matches.items()
    ):
        results_file = (
            RESULTS_DIR
            / f"{league_id}.csv"
        )

        standings_file = (
            STANDINGS_DIR
            / f"{league_id}.csv"
        )

        if results_file.exists():
            existing_matches = read_results_file(
                results_file
            )
        else:
            existing_matches = []

        existing_keys = {
            _match_key(league_id, match)
            for match in existing_matches
        }

        added = []
        duplicates = 0
        dates_updated = 0

        for match in new_matches:
            if match.round == 0:
                fake_row = {
                    "Round": "?",
                    "Home": match.home,
                    "Away": match.away,
                }

                match.round = _resolve_round(
                    league_id,
                    fake_row,
                    existing_matches + added,
                )

            key = _match_key(league_id, match)

            if key in existing_keys:
                duplicates += 1
                continue

            same_result_matches = (
                _find_same_result_matches(
                    league_id=league_id,
                    new_match=match,
                    existing_matches=(
                        existing_matches
                        + added
                    ),
                )
            )

            close_match = next(
                (
                    candidate
                    for candidate
                    in same_result_matches
                    if (
                        candidate[1]
                        <= CLOSE_DUPLICATE_MAX_DAYS
                    )
                ),
                None,
            )

            if close_match is not None:
                (
                    existing_match,
                    days_difference,
                ) = close_match

                old_date = str(
                    existing_match.date
                ).strip()

                old_key = _match_key(
                    league_id,
                    existing_match,
                )

                existing_match.date = (
                    match.date
                )

                if match.round > 0:
                    existing_match.round = (
                        match.round
                    )

                if str(
                    match.notes or ""
                ).strip():
                    existing_match.notes = (
                        match.notes
                    )

                new_key = _match_key(
                    league_id,
                    existing_match,
                )

                existing_keys.discard(
                    old_key
                )

                existing_keys.add(
                    new_key
                )

                dates_updated += 1
                total_dates_updated += 1

                continue

            distant_matches = [
                candidate
                for candidate
                in same_result_matches
                if (
                    candidate[1]
                    > CLOSE_DUPLICATE_MAX_DAYS
                )
            ]

            for (
                existing_match,
                days_difference,
            ) in distant_matches:
                suspect_rows.append(
                    _build_suspect_row(
                        league_id=league_id,
                        existing_match=(
                            existing_match
                        ),
                        new_match=match,
                        days_difference=(
                            days_difference
                        ),
                        input_file=input_file,
                    )
                )

            added.append(match)
            existing_keys.add(key)

        all_matches = (
            existing_matches
            + added
        )

        _assert_no_exact_match_duplicates(
            league_id,
            all_matches,
        )

        all_matches.sort(
            key=lambda match: (
                match.round,
                match.date,
                match.home,
                match.away,
            )
        )

        write_results_file(
            all_matches,
            results_file,
        )

        generate_current_standings_file(
            results_file,
            standings_file,
        )

        total_added += len(added)
        total_duplicates += duplicates


    _write_postponed(
        postponed_rows
    )

    new_suspects = _append_suspect_rows(
        suspect_rows
    )

    print(
        "[IMPORT] "
        f"aggiunte={total_added}, "
        f"duplicate={total_duplicates}, "
        f"date_corrette={total_dates_updated}, "
        f"rinviate={postponed_registered}, "
        f"sospetti={new_suspects}"
    )

    if suspect_rows:
        print(
            "Report possibili duplicati: "
            f"{SUSPECT_DUPLICATES_FILE}"
        )

    # Aggiorna anche gli storici degli engine non più attivi ma ancora
    # presenti in data/storico/ranking.
    ranking_history_engines = (
        _get_ranking_history_engines()
    )

    finished_matches = [
        (league_id, match)
        for league_id, matches in grouped_matches.items()
        for match in matches
    ]

    for engine_name in ranking_history_engines:
        update_finished_matches(
            engine_name,
            finished_matches,
        )

    sync_postponed_statuses_all_engines(
        ranking_history_engines
    )

    from .reconcile_results import reconcile_unresolved_matches
    reconcile_unresolved_matches(ranking_history_engines, input_file)

    from .gs1_over import update_results as update_gs1_over_results
    update_gs1_over_results(input_file)

    from .results_report import update_reports
    update_reports(input_file)

    # Report sperimentale VEG90: un solo storico, statistiche disaggregate.
    from .veg90_monitor import write_snapshot
    veg90_dir = Path("data/storico/ranking/veg90")
    try:
        write_snapshot(veg90_dir / "storico_ranking_veg90.csv",
                       veg90_dir / "statistiche_veg90.csv", date.today())
    except (OSError, ValueError) as exc:
        print(f"[VEG90][WARN] Statistiche non aggiornate: {exc}")

    rebuild_league_over_map()

    archive_file = archive_input_results(
        input_file
    )


def _run_post_update_tasks(full_analysis: bool = False, verbose: bool = False) -> None:
    if full_analysis:
        commands = [
            (
                "ricostruzione completa laboratory",
                [sys.executable, "-m", "analysis.laboratory.run_all"],
            ),
            (
                "aggiornamento completo metrics",
                [sys.executable, "-m", "analysis.metrics.analyze_metrics"],
            ),
        ]
    else:
        commands = [
            (
                "aggiornamento incrementale laboratory",
                [
                    sys.executable,
                    "-m",
                    "analysis.laboratory.build_laboratory",
                    "--incremental",
                ],
            ),
        ]

    commands.append(("calibrazione fasce empiriche", [sys.executable, "-m", "analysis.metrics.empirical_bands"]))

    commands.append(
        (
            "classifica leghe fascia alta per engine",
            [
                sys.executable,
                "-m",
                "analysis.metrics.build_engine_league_high_rankings",
            ],
        )
    )

    for description, command in commands:
        result = subprocess.run(
            command,
            check=False,
            **({} if verbose else {"stdout": subprocess.PIPE, "stderr": subprocess.STDOUT,
                                     "text": True, "encoding": "utf-8", "errors": "replace"}),
        )

        if result.returncode != 0:
            if not verbose and result.stdout:
                print(result.stdout.rstrip())
            print(
                f"[WARN] {description} non completato "
                f"(codice {result.returncode})."
            )


def main() -> None:
    parser = argparse.ArgumentParser(
        description=(
            "Importa nuovi risultati, gestisce "
            "rinvii e possibili duplicati, "
            "aggiorna classifiche e storici "
            "del progetto GioOver2.5."
        )
    )

    parser.add_argument(
        "input_file",
        help=(
            "CSV nuovi risultati, normalmente "
            "data/input_risultati/"
            "risultati.csv"
        ),
    )

    parser.add_argument(
        "--full-analysis",
        action="store_true",
        help=(
            "Dopo l'import rigenera anche distribuzioni, regole candidate, "
            "driver analysis, autopsia KO e tutte le metriche."
        ),
    )

    parser.add_argument(
        "--verbose", action="store_true",
        help="Mostra il dettaglio per ogni engine e tutti i log delle analisi.",
    )
    args = parser.parse_args()

    if args.verbose:
        append_results(args.input_file)
    else:
        captured = io.StringIO()
        try:
            with contextlib.redirect_stdout(captured):
                append_results(args.input_file)
        except Exception:
            # Do not hide diagnostic output when the import fails.
            print(captured.getvalue(), end="")
            raise
        lines = captured.getvalue().splitlines()
        import_lines = [line for line in lines if line.startswith("[IMPORT]")]
        ranking_lines = [line for line in lines if re.search(r"\\] ranking: aggiornati=", line)]
        status_lines = [line for line in lines if "MatchStatus sincronizzati:" in line]
        print("\\n".join(import_lines))
        print(f"[RANKING] {len(ranking_lines)} engine elaborati")
        print(f"[STATUS] {len(status_lines)} engine con MatchStatus sincronizzati")
        # Preserve warnings, errors and unrecognized messages from downstream modules.
        for line in lines:
            if line.startswith("[IMPORT]") or line in ranking_lines or line in status_lines:
                continue
            print(line)
    _run_post_update_tasks(
        full_analysis=args.full_analysis, verbose=args.verbose
    )

if __name__ == "__main__":
    main()

