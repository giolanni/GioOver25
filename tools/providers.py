"""Orchestratori provider per generare gli input GioOver25."""
from __future__ import annotations

from datetime import date, timedelta
import csv
from pathlib import Path

from tools.diretta_mobile import fetch_feed, parse_feed, convert
from tools.prepare_input import Match, canonical_team, load_registry, norm, unique

ROOT = Path(__file__).resolve().parents[1]
QUARANTINE_FILE = ROOT / "data" / "debug" / "quarantine_results.csv"


def quarantine_rows(rows, target: date, reason: str) -> int:
    """Conserva gli eventi esclusi dal mapping senza sporcare lo storico."""
    rows = list(rows)
    if not rows:
        return 0
    QUARANTINE_FILE.parent.mkdir(parents=True, exist_ok=True)
    exists = QUARANTINE_FILE.exists()
    with QUARANTINE_FILE.open("a", encoding="utf-8-sig", newline="") as handle:
        writer = csv.writer(handle, delimiter=";", lineterminator="\n")
        if not exists:
            writer.writerow(["MatchDate","Country","League","Home","Away","Score","Status","Reason"])
        for r in rows:
            writer.writerow([
                r.match_date or target.isoformat(), r.country, r.league,
                r.home, r.away, r.score, r.status, reason,
            ])
    return len(rows)


def target_offset(target: date) -> int:
    """Offset relativo richiesto dal feed Diretta/Flashscore."""
    return (target - date.today()).days


def diretta_matches(target: date, mode: str, registry, *, write_quarantine: bool = True):
    offset = target_offset(target)

    # Diretta/Flashscore può cambiare il significato del feed relativo prima
    # della mezzanotte locale. Interroga quindi anche i feed adiacenti e usa
    # MatchDate (AD) come autorità sulla giornata reale.
    raw_by_key = {}
    feed_offsets = []
    for candidate in (offset, offset - 1, offset + 1):
        if candidate not in feed_offsets:
            feed_offsets.append(candidate)
    errors = []
    for candidate in feed_offsets:
        try:
            for r in parse_feed(fetch_feed(candidate)):
                if r.match_date != target.isoformat():
                    continue
                key = (r.country, r.league, r.match_date, r.home, r.away)
                raw_by_key[key] = r
        except Exception as exc:
            errors.append(f"{candidate}: {exc}")

    raw = list(raw_by_key.values())
    # Per i risultati conserviamo anche gli esiti amministrativi della partita.
    if mode == "results":
        import re
        from tools.prepare_input import resolve_match
        matches, unmapped, skipped = [], set(), 0
        skipped_states = {}
        skipped_scores = {}
        status_map = {
            "postponed": "Posticipata", "posticipata": "Posticipata",
            "cancelled": "Posticipata", "canceled": "Posticipata", "annullata": "Posticipata",
            "suspended": "Posticipata", "sospesa": "Posticipata",
            "rinviata": "Posticipata",
        }
        for r in raw:
            lid = resolve_match(registry, r.country, r.league, r.home, r.away)
            if not lid:
                unmapped.add((r.country, r.league))
                continue
            sm = re.fullmatch(r"(\d+)-(\d+)", r.score)
            normalized = status_map.get(r.status.strip().casefold())
            if sm and not r.status:
                matches.append(Match(lid, target.isoformat(), r.home, r.away,
                                     sm.group(1), sm.group(2), "Finale"))
            elif normalized:
                matches.append(Match(lid, target.isoformat(), r.home, r.away,
                                     "", "", normalized))
            elif target < date.today() and r.score == "-" and not r.status:
                # Se una giornata passata è ancora nel feed senza punteggio,
                # non è una normale gara futura: nel formato GioOver la
                # conserviamo nel bucket amministrativo canonico Posticipata.
                # La regola NON vale per oggi, dove score "-" è fisiologico
                # per le partite non ancora iniziate.
                matches.append(Match(lid, target.isoformat(), r.home, r.away,
                                     "", "", "Posticipata"))
            else:
                skipped += 1
                state_key = r.status.strip() or "<vuoto>"
                skipped_states[state_key] = skipped_states.get(state_key, 0) + 1
                score_key = r.score or "<vuoto>"
                skipped_scores[score_key] = skipped_scores.get(score_key, 0) + 1
                print(
                    f"[DIRETTA SCARTATA] {lid};{target.isoformat()};"
                    f"{r.home};{r.away} | score={r.score or '<vuoto>'} "
                    f"| status={r.status or '<vuoto>'}"
                )
        matches = unique(matches)
        excluded_rows = [r for r in raw if not resolve_match(registry, r.country, r.league, r.home, r.away)]
        quarantined = (quarantine_rows(excluded_rows, target, "UNMAPPED_OR_UNSAFE_LEAGUE")
                       if write_quarantine else len(excluded_rows))
        if quarantined:
            print(
                f"[WARN][QUARANTINE] {quarantined} partite escluse dallo storico; "
                + (f"dettagli in {QUARANTINE_FILE.relative_to(ROOT)}" if write_quarantine else "dry-run: nessun file scritto")
            )
        if skipped_states:
            print("[DIRETTA DEBUG] Stati/codici delle partite scartate: " +
                  ", ".join(f"{k}={v}" for k, v in sorted(skipped_states.items())))
            print("[DIRETTA DEBUG] Punteggi delle partite scartate: " +
                  ", ".join(f"{k}={v}" for k, v in sorted(skipped_scores.items())))
    else:
        matches, unmapped, _borderline, skipped = convert(raw, offset, mode, registry)
    print(
        f"[DIRETTA] {len(matches)} valide | {len(unmapped)} competizioni escluse | "
        f"{skipped} scartate | feed {','.join(map(str, feed_offsets))}"
    )
    # Diagnostica dedicata Serie D: conta anche i gruppi presenti nel feed
    # ma non risolti, senza modificare il comportamento di acquisizione.
    from collections import Counter
    from tools.prepare_input import resolve_match
    serie_d = [r for r in raw if (
        str(r.country).strip().casefold() in ("italia", "italy")
        and "serie d" in str(r.league).casefold()
    )]
    if serie_d:
        detected = Counter()
        unknown = Counter()
        for event in serie_d:
            lid = resolve_match(registry, event.country, event.league, event.home, event.away)
            (detected if lid and lid.startswith("Italy_SerieD_Girone") else unknown)[
                lid if lid and lid.startswith("Italy_SerieD_Girone") else event.league
            ] += 1
        print(f"[SERIE D] feed={len(serie_d)} | mappate={sum(detected.values())} | non mappate={sum(unknown.values())}")
        for name, count in sorted(detected.items()):
            print(f"[SERIE D] {name}: {count}")
        for name, count in sorted(unknown.items()):
            print(f"[SERIE D][NON MAPPATA] {name}: {count}")
    else:
        print("[SERIE D] Nessuna partita identificata nel feed per la data richiesta")
    if errors:
        print(f"[DIRETTA] Warning feed parziali: {'; '.join(errors)}")
    return matches


def sofascore_matches(target: date, mode: str):
    from tools.sofascore import kolmonen_ids, build_team_index, fetch_day, resolve_group

    groups = build_team_index(kolmonen_ids(), target.year)
    out = []
    unresolved = 0
    try:
        events = fetch_day(target.isoformat())
    except (Exception, SystemExit) as exc:
        print(
            f"[SOFASCORE WARN] Provider non disponibile: "
            f"{exc.__class__.__name__}: {exc}"
        )
        print("[SOFASCORE] Provider saltato: copertura Kolmonen non verificata; "
              "continuo solo con i dati degli altri provider.")
        return []
    for event in events:
        home_raw = event.get("homeTeam", {}).get("name", "")
        away_raw = event.get("awayTeam", {}).get("name", "")
        lid, _method = resolve_group(home_raw, away_raw, groups)
        if not lid:
            unresolved += 1
            continue
        home = canonical_team(home_raw)
        away = canonical_team(away_raw)
        state = event.get("status", {}).get("type", "")
        if mode == "rank":
            # Per il ranking conserviamo l'intera giornata per poter valutare
            # gli engine anche se getmatches viene eseguito a partite iniziate
            # o concluse. Escludiamo soltanto eventi amministrativamente non
            # giocabili gia' noti al momento dell'acquisizione.
            excluded_states = {
                "canceled", "cancelled", "postponed", "suspended",
            }
            if state in excluded_states:
                continue
            out.append(Match(lid, target.isoformat(), home, away))
        else:
            sofa_status = {
                "canceled": "Posticipata", "cancelled": "Posticipata",
                "postponed": "Posticipata", "suspended": "Posticipata",
            }
            if state in sofa_status:
                out.append(Match(lid, target.isoformat(), home, away, "", "", sofa_status[state]))
                continue
            if state != "finished":
                continue
            hg = event.get("homeScore", {}).get("current")
            ag = event.get("awayScore", {}).get("current")
            if hg is None or ag is None:
                continue
            out.append(Match(lid, target.isoformat(), home, away, str(hg), str(ag), "Finale"))
    print(f"[SOFASCORE] {len(out)} valide | {unresolved} non risolte")
    return unique(out)


def merge_matches(*sources):
    """Unisce provider; la chiave canonica è LeagueId+MatchDate+Home+Away."""
    merged = {}
    for matches in sources:
        for m in matches:
            key = (m.league_id, m.date, norm(canonical_team(m.home)), norm(canonical_team(m.away)))
            # Il provider successivo completa solo se la partita non esiste già.
            if key not in merged:
                m.home = canonical_team(m.home)
                m.away = canonical_team(m.away)
                merged[key] = m
    return list(merged.values())
