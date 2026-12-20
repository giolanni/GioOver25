"""Membership labels and independent VEG90 monitoring, without duplicating fixtures."""
from datetime import date, timedelta
from .team_names import normalize_team_name

MEDIA_RULES = (
    ("MEDIA A (SCELTA)", 4.75, 1.2, .8),
    ("MEDIA B", 4.5, 1.2, .8),
    ("MEDIA C", 5.0, 1.0, .8),
    ("MEDIA D (INSTABILE)", 5.0, 1.2, .6),
)
MEDIA_LABELS = tuple(rule[0] for rule in MEDIA_RULES)
BANDS = ("ALTA", *MEDIA_LABELS)
SEPARATOR = " | "


def memberships(band):
    """Match complete labels, never substrings or legacy generic MEDIA."""
    tokens = {x.strip().upper() for x in str(band or "").split("|")}
    if "ALTA" in tokens:
        return ("ALTA",)
    return tuple(label for label in MEDIA_LABELS if label in tokens)


def select_band(eg, ga, over):
    if eg is None or ga is None:
        return "BASSA"
    eg, ga, over = float(eg), float(ga), float(over)
    if eg >= 5 and ga >= 1.2 and over >= .8:
        return "ALTA"
    labels = [label for label, e, g, o in MEDIA_RULES
              if eg >= e and ga >= g and over >= o]
    return SEPARATOR.join(labels) or "BASSA"


def unique_rows(rows):
    """Preserve earliest valid prediction; prefer settled row on equal dates."""
    selected = {}
    for row in rows:
        try:
            day = date.fromisoformat(str(row.get("MatchDate", "")))
            prediction = date.fromisoformat(str(row.get("PredictionDate") or day))
        except ValueError:
            continue
        if prediction > day or not memberships(row.get("Band")):
            continue
        league = row.get("LeagueId", "")
        key = (league, day, normalize_team_name(league, row.get("Home", "")),
               normalize_team_name(league, row.get("Away", "")))
        old = selected.get(key)
        finished = str(row.get("Over25", "")).upper() in ("OK", "KO")
        if old is None or (prediction, not finished) < old[0]:
            selected[key] = ((prediction, not finished), row)
    return [value[1] for value in selected.values()]


def band_stats(rows, start=None, end=None):
    """Inclusive start, exclusive end; pending matches never enter percentages."""
    groups = {label: [] for label in (*BANDS, "COMPLESSIVO")}
    for row in unique_rows(rows):
        day = date.fromisoformat(row["MatchDate"])
        if (start is not None and day < start) or (end is not None and day >= end):
            continue
        for label in (*memberships(row.get("Band")), "COMPLESSIVO"):
            groups[label].append(row)
    result = {}
    for label, group in groups.items():
        stats = {"selected": len(group), "pending": 0}
        days = {market: {} for market in ("Over25", "Over15", "BTTS")}
        pending_days = set()
        for row in group:
            outcome = str(row.get("Over25", "")).strip().upper()
            if outcome not in ("OK", "KO"):
                stats["pending"] += 1
                pending_days.add(row["MatchDate"])
                continue
            try:
                hg, ag = int(row["HG"]), int(row["AG"])
                if min(hg, ag) < 0:
                    raise ValueError
            except (ValueError, KeyError, TypeError):
                stats["pending"] += 1
                pending_days.add(row["MatchDate"])
                continue
            day = row["MatchDate"]
            for market, ok in (("Over25", hg + ag >= 3), ("Over15", hg + ag >= 2),
                               ("BTTS", hg > 0 and ag > 0)):
                days[market].setdefault(day, []).append(ok)
        for market, daily in days.items():
            ok = sum(sum(outcomes) for outcomes in daily.values())
            total = sum(len(outcomes) for outcomes in daily.values())
            # A day with any unresolved fixture cannot count as perfect.
            perfect = sum(all(outcomes) and day not in pending_days for day, outcomes in daily.items())
            stats[market] = dict(ok=ok, ko=total-ok, total=total,
                                 pct=100*ok/total if total else None,
                                 perfect=perfect, days=len(daily))
        result[label] = stats
    return result


def windows(rows, end):
    return {period: band_stats(rows, start, end) for period, start in (
        ("7 gg", end - timedelta(days=7)),
        ("30 gg", end - timedelta(days=30)),
        ("storico", None),
    )}


def format_market(stat):
    if not stat["total"]:
        return "0/0 (n.d.)"
    return f'{stat["ok"]}/{stat["total"]} ({stat["pct"]:.1f}%)'


def write_snapshot(history_path, output_path, end):
    """Refresh a single aggregate CSV from the immutable prediction history."""
    import csv
    from pathlib import Path
    history_path, output_path = Path(history_path), Path(output_path)
    if not history_path.exists():
        return
    with history_path.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    output_path.parent.mkdir(parents=True, exist_ok=True)
    temp = output_path.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8-sig", newline="") as stream:
        writer = csv.writer(stream, delimiter=";")
        writer.writerow(("Al", "Periodo", "Fascia", "Mercato", "Selezioni", "Attesa",
                         "OK", "KO", "Tot", "Pct", "GiornatePerfette", "GiornateConEsiti"))
        for period, groups in windows(rows, end).items():
            for label, group in groups.items():
                for market in ("Over25", "Over15", "BTTS"):
                    s = group[market]
                    writer.writerow((end - timedelta(days=1), period, label, market,
                                     group["selected"], group["pending"], s["ok"], s["ko"],
                                     s["total"], "" if s["pct"] is None else f'{s["pct"]:.2f}',
                                     s["perfect"], s["days"]))
    temp.replace(output_path)
