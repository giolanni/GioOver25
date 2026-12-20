"""Daily shareable PDF report generated after rank_matches_v2 --engine all."""
from __future__ import annotations

import csv
import re
from datetime import date, timedelta
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)

from .report_retention import organize_reports
from .engines.factory import get_available_engines
from . import kickoff_times
from . import veg90_monitor
from analysis.metrics import empirical_bands

OUTPUT_DIR = Path("data/output_report")
HISTORY_DIR = Path("data/storico/ranking")
MIN_WEEK_SAMPLE = 5

V20_FAMILY = [
    "v20plus", "v20defplus_v3", "v20defplus_v2", "v20defplus",
    "v20", "v20def", "v20select", "v20defselect",
]
PERMISSIVE_EXCLUDED = {"v27", "v28", "v30", "veg90"}
SPECIAL_ENGINES = ("v27", "v28", "v30", "veg90", "vg2.2", "vg2.6", "vg3strict")
SPECIAL_ENGINE_LABELS = {"vg3strict": "VG3 strict"}

INK = colors.HexColor("#182230")
MUTED = colors.HexColor("#667085")
LINE = colors.HexColor("#D0D5DD")
LIGHT = colors.HexColor("#F8FAFC")
BLUE = colors.HexColor("#175CD3")
GREEN = colors.HexColor("#067647")
AMBER = colors.HexColor("#B54708")
RED = colors.HexColor("#B42318")
VG_LOW = colors.HexColor("#FFF3CD")
VG_MID = colors.HexColor("#FFE0B2")
VG_HIGH = colors.HexColor("#D1FADF")


_REPORT_FILE_RE = re.compile(
    r"^GioOver_(\\d{4}-\\d{2}-\\d{2})(?:_(\\d{4}-\\d{2}-\\d{2}))?\\.pdf$",
    re.IGNORECASE,
)


def _cleanup_old_reports(reference_date: date) -> list[Path]:
    """Delete GioOver PDFs whose filename date is older than seven days."""
    if not OUTPUT_DIR.exists():
        return []
    cutoff = reference_date - timedelta(days=7)
    removed = []
    for path in OUTPUT_DIR.glob("*.pdf"):
        match = _REPORT_FILE_RE.match(path.name)
        if not match:
            continue
        file_date = _parse_date(match.group(2) or match.group(1))
        if file_date is not None and file_date < cutoff:
            path.unlink()
            removed.append(path)
    return removed


def _read_csv(path: Path) -> list[dict]:
    if not path.exists():
        return []
    with path.open("r", newline="", encoding="utf-8-sig") as fh:
        return list(csv.DictReader(fh, delimiter=";"))


def _history(engine: str) -> list[dict]:
    return _read_csv(HISTORY_DIR / engine / f"storico_ranking_{engine}.csv")


REPORT_PREDICTIONS_DIR = Path("data/storico/report_predictions")
REPORT_PREDICTION_FIELDS = ("Engine", "Kind", "MatchDate", "PredictionDate", "LeagueId", "Home", "Away", "Score", "Band", "Reason")


def _save_report_predictions(days, engine_rows):
    """Record exactly the special-engine rows printed in the completed PDF."""
    REPORT_PREDICTIONS_DIR.mkdir(parents=True, exist_ok=True)
    for day in sorted(days):
        rows = []
        for engine, predictions in engine_rows.items():
            selected = [r for r in predictions if _parse_date(r.get("MatchDate")) == day]
            if not selected:
                rows.append({"Engine": engine, "Kind": "EMPTY", "MatchDate": day.isoformat()})
            for row in selected:
                rows.append({**{k: row.get(k, "") for k in REPORT_PREDICTION_FIELDS},
                             "Engine": engine, "Kind": "PICK"})
        path = REPORT_PREDICTIONS_DIR / f"{day.isoformat()}.csv"
        tmp = path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8-sig", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=REPORT_PREDICTION_FIELDS, delimiter=";", extrasaction="ignore")
            writer.writeheader(); writer.writerows(rows)
        tmp.replace(path)


def _parse_date(value) -> date | None:
    try:
        return date.fromisoformat(str(value or "").strip())
    except ValueError:
        return None


def _alta_stats(engine: str, start: date | None, end: date, *, market: str = "Over25") -> dict:
    """Stessi criteri della classifica risultati: ALTA esatta, gare uniche e OK/KO."""
    from .team_names import normalize_team_name

    unique = {}
    for row in _history(engine):
        day = _parse_date(row.get("MatchDate"))
        if day is None or day >= end or (start is not None and day < start):
            continue
        if str(row.get("Band", "") or "").strip().upper() != "ALTA":
            continue
        league = str(row.get("LeagueId", "")).strip()
        key = (league, str(row.get("MatchDate", "")).strip(),
               normalize_team_name(league, row.get("Home", "")),
               normalize_team_name(league, row.get("Away", "")))
        if key in unique:
            old = unique[key]
            if (old.get(market), old.get("HG"), old.get("AG")) != (
                row.get(market), row.get("HG"), row.get("AG")
            ):
                raise ValueError(f"Storico {engine}: duplicato discordante {key}; classifica bloccata")
            continue
        unique[key] = row
    outcomes = [str(row.get(market, "") or "").strip().upper() for row in unique.values()]
    ok, ko = outcomes.count("OK"), outcomes.count("KO")
    total = ok + ko
    return {"engine": engine, "ok": ok, "ko": ko, "total": total,
            "pct": ok / total * 100.0 if total else 0.0}


def _weekly_stats(engine: str, report_date: date) -> dict:
    return _alta_stats(engine, report_date - timedelta(days=7), report_date)


def _rank_engines(candidates: list[str], report_date: date) -> list[dict]:
    available = [e for e in candidates if e in get_available_engines()]
    stats = [_weekly_stats(e, report_date) for e in available]
    eligible = [s for s in stats if s["total"] >= MIN_WEEK_SAMPLE]
    pool = eligible if eligible else stats
    return sorted(
        pool,
        key=lambda s: (-s["pct"], -s["total"], s["engine"]),
    )


def _best_engine(candidates: list[str], report_date: date, fallback: str | None = None) -> dict:
    ranked = _rank_engines(candidates, report_date)
    if ranked:
        return ranked[0]
    available = [e for e in candidates if e in get_available_engines()]
    if fallback and fallback in available:
        return _weekly_stats(fallback, report_date)
    return {"engine": "", "ok": 0, "ko": 0, "total": 0, "pct": 0.0}


def _permissive_candidates() -> list[str]:
    result = []
    for engine in get_available_engines():
        low = engine.lower()
        if low.startswith("v20") or low.startswith("vg") or low.startswith("veg"):
            continue
        if low in PERMISSIVE_EXCLUDED:
            continue
        result.append(engine)
    return result


def _num(value, default=0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _match(row: dict) -> str:
    return f"{row.get('Home','')} - {row.get('Away','')}"


def _v27_sort_key(row: dict):
    """ALTA, poi MEDIA; in ogni fascia gol subiti ospite e HomeAttack decrescenti."""
    band = str(row.get("Band", "") or "").strip().upper()
    if band == "ALTA" or band.startswith("IMM-ALTA-"):
        priority = 0
    elif band == "MEDIA" or band.startswith("IMM-MEDIA-"):
        priority = 1
    else:
        priority = 2
    # Il dato di gol subiti e' salvato nel Reason del ranking/storico.
    match = re.search(r"\bAwayGA5\s*=\s*([0-9]+(?:[.,][0-9]+)?)", str(row.get("Reason", "") or ""), re.IGNORECASE)
    away_ga = float(match.group(1).replace(",", ".")) if match else -1.0
    attack = _num(row.get("HomeAttackScore"), default=-1.0)
    return (priority, -away_ga, -attack, str(row.get("LeagueId", "")),
            str(row.get("Home", "")), str(row.get("Away", "")))


def _display_band(row: dict, *, preserve_media=False) -> str:
    band = str(row.get("Band", "") or "")
    score = _num(row.get("Score"))
    if preserve_media:
        return band
    if band == "MEDIA" and score > 70:
        return "MEDIA-ALTA"
    if band.startswith("IMM-MEDIA-") and score > 70:
        return band.replace("IMM-MEDIA-", "IMM-MEDIA-ALTA-", 1)
    return band


def _over_rows(rows: list[dict]) -> list[dict]:
    return [r for r in rows if _num(r.get("Score")) > 70]


def _vg1_rows(rows: list[dict]) -> list[dict]:
    return [r for r in rows if _num(r.get("Score")) > 65]


def _styles():
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle("title", parent=base["Title"], fontName="Helvetica-Bold",
                                fontSize=20, leading=23, textColor=INK, alignment=TA_CENTER, spaceAfter=3*mm),
        "subtitle": ParagraphStyle("subtitle", parent=base["Normal"], fontName="Helvetica",
                                   fontSize=9, leading=12, textColor=MUTED, alignment=TA_CENTER),
        "section": ParagraphStyle("section", parent=base["Heading2"], fontName="Helvetica-Bold",
                                  fontSize=14, leading=17, textColor=INK, spaceBefore=4*mm, spaceAfter=2*mm),
        "meta": ParagraphStyle("meta", parent=base["Normal"], fontName="Helvetica",
                               fontSize=10, leading=14, textColor=INK, spaceAfter=1*mm),
        "meta_stats": ParagraphStyle("meta_stats", parent=base["Normal"], fontName="Helvetica-Bold",
                                      fontSize=9.5, leading=13, textColor=INK),
        "cell": ParagraphStyle("cell", parent=base["Normal"], fontName="Helvetica",
                               fontSize=7.5, leading=9, textColor=INK),
        "cell_bold": ParagraphStyle("cell_bold", parent=base["Normal"], fontName="Helvetica-Bold",
                                    fontSize=7.5, leading=9, textColor=INK),
        "empty": ParagraphStyle("empty", parent=base["Normal"], fontName="Helvetica-Oblique",
                                fontSize=9.5, leading=13, textColor=INK),
        "legend": ParagraphStyle("legend", parent=base["Normal"], fontName="Helvetica",
                                 fontSize=9.5, leading=13, textColor=INK),
    }


def _p(text, style):
    safe = str(text or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return Paragraph(safe, style)


def _table(rows: list[dict], styles, *, engine="", records=None, show_score=True, gs1=False, vg1=False, preserve_media=False):
    if not rows:
        return _p("NESSUN PRONOSTICO OGGI", styles["empty"])

    times = kickoff_times.index()
    if gs1:
        headers = ["Ora", "Lega", "Partita", "Fascia", "MinOver", "DeltaGA"]
        data = [[
            kickoff_times.kickoff(r, times) or "-",
            _p(r.get("LeagueId"), styles["cell"]),
            _p(_match(r), styles["cell_bold"]),
            _p(r.get("Band"), styles["cell_bold"]),
            f"{_num(r.get('MinOverRateFull')):.2f}",
            f"{_num(r.get('DeltaGA')):+.2f}",
        ] for r in rows]
        widths = [13*mm, 32*mm, 68*mm, 20*mm, 21*mm, 21*mm]
    elif show_score:
        headers = ["Ora", "Lega", "Partita", "Score", "Fascia"]
        data = [[
            kickoff_times.kickoff(r, times) or "-",
            _p(r.get("LeagueId"), styles["cell"]),
            _p(_match(r), styles["cell_bold"]),
            f"{_num(r.get('Score')):.1f}",
            _p(_display_band(r, preserve_media=preserve_media), styles["cell_bold"]),
        ] for r in rows]
        widths = [13*mm, 35*mm, 82*mm, 18*mm, 27*mm]
    else:
        headers = ["Ora", "Lega", "Partita", "Fascia"]
        data = [[
            kickoff_times.kickoff(r, times) or "-",
            _p(r.get("LeagueId"), styles["cell"]),
            _p(_match(r), styles["cell_bold"]),
            _p(_display_band(r, preserve_media=preserve_media), styles["cell_bold"]),
        ] for r in rows]
        widths = [13*mm, 37*mm, 98*mm, 27*mm]

    records = records or {}
    metrics = [empirical_bands.lookup(engine, r, records,
               _parse_date(r.get("PredictionDate")) or _parse_date(r.get("MatchDate"))) for r in rows]
    headers.append("Verifica")
    for cells, metric in zip(data, metrics):
        cells.append(f"{float(metric['HitRate']):.0f}% ({metric['TestOK']}/{metric['TestTotal']}){'*' if metric.get('BestTrain') == 'YES' else ''}" if metric else "-")
    # The report area is 190 mm wide; reserve space for the empirical result.
    widths = [w * (159 / 175) for w in widths] + [26*mm]
    table = Table([headers] + data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0,0), (-1,0), INK),
        ("TEXTCOLOR", (0,0), (-1,0), colors.white),
        ("FONTNAME", (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE", (0,0), (-1,0), 7.5),
        ("ALIGN", (2,1), (-1,-1), "CENTER"),
        ("VALIGN", (0,0), (-1,-1), "MIDDLE"),
        ("GRID", (0,0), (-1,-1), 0.35, LINE),
        ("ROWBACKGROUNDS", (0,1), (-1,-1), [colors.white, LIGHT]),
        ("TOPPADDING", (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LEFTPADDING", (0,0), (-1,-1), 4),
        ("RIGHTPADDING", (0,0), (-1,-1), 4),
    ]
    for idx, metric in enumerate(metrics, start=1):
        if metric:
            rate = float(metric["HitRate"])
            bg = colors.HexColor("#B5E4C5" if rate >= 80 else "#D0EDDA" if rate >= 70 else "#E6F4EA" if rate >= 60 else "#F2F4F7")
            commands.append(("BACKGROUND", (0,idx), (-1,idx), bg))
    table.setStyle(TableStyle(commands))
    return table


def _performance(engine: str, report_date: date, *, market="Over25", min_score=None, selected_only=False) -> str:
    rows = _history(engine)
    def calc(start=None):
        ok = ko = 0
        for row in rows:
            d = _parse_date(row.get("MatchDate"))
            if d is None or d >= report_date or (start is not None and d < start):
                continue
            if min_score is not None and _num(row.get("Score")) <= min_score:
                continue
            if selected_only and str(row.get("Band", "") or "").strip().upper() != "ALTA":
                continue
            outcome = str(row.get(market, "") or "").strip().upper()
            if outcome == "OK": ok += 1
            elif outcome == "KO": ko += 1
        total = ok + ko
        return ok, total, (ok / total * 100.0 if total else 0.0)
    w = calc(report_date - timedelta(days=7))
    a = calc()
    weekly = f"7 gg: {w[0]}/{w[1]} ({w[2]:.1f}%)" if w[1] else "7 gg: n.d."
    overall = f"storico: {a[0]}/{a[1]} ({a[2]:.1f}%)" if a[1] else "storico: n.d."
    return f"{weekly} | {overall}"


def _alta_performance(engine: str, report_date: date) -> str:
    weekly = _weekly_stats(engine, report_date)
    overall = _alta_stats(engine, None, report_date)
    def fmt(label, stats):
        return (f"{label}: {stats['ok']}/{stats['total']} ({stats['pct']:.1f}%)"
                if stats["total"] else f"{label}: n.d.")
    return f"ALTA Over 2.5 | {fmt('7 gg', weekly)} | {fmt('storico', overall)}"


def _gs1_performance(report_date: date) -> str:
    rows = _read_csv(Path("data/storico/gs1_over/storico_gs1_over.csv"))
    def calc(start=None):
        ok = total = 0
        for row in rows:
            d = _parse_date(row.get("MatchDate"))
            if d is None or d >= report_date or (start is not None and d < start):
                continue
            outcome = str(row.get("Outcome", "") or "").strip().upper()
            if outcome in {"OK", "KO"}:
                total += 1
                if outcome == "OK": ok += 1
        return ok, total, (ok / total * 100.0 if total else 0.0)
    w = calc(report_date - timedelta(days=7))
    a = calc()
    weekly = f"7 gg: {w[0]}/{w[1]} ({w[2]:.1f}%)" if w[1] else "7 gg: n.d."
    overall = f"storico: {a[0]}/{a[1]} ({a[2]:.1f}%)" if a[1] else "storico: n.d."
    if not w[1] and not a[1]:
        return ""
    return f"{weekly} | {overall}"


def _description(text: str, stats: str, styles):
    # Nessun markup inline: evita che tag ReportLab possano comparire nel PDF.
    rows = [[_p(text, styles["meta"])]]
    if stats:
        rows.append([_p(f"Rendimento: {stats}", styles["meta_stats"])])
    box = Table(rows, colWidths=[185*mm])
    box.setStyle(TableStyle([
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2*mm),
    ]))
    return box


def _engine_meta(stats: dict, styles, label: str):
    if not stats.get("engine"):
        return _p(f"{label}: nessun engine disponibile.", styles["meta"])
    if stats["total"]:
        text = (f"{label}: {stats['engine']} - ultimi 7 giorni: "
                f"{stats['ok']} OK / {stats['ko']} KO ({stats['pct']:.1f}%, n={stats['total']})")
    else:
        text = f"{label}: {stats['engine']} - nessun esito concluso negli ultimi 7 giorni"
    return _p(text, styles["meta"])


def generate_daily_report(*, results_by_engine: dict[str, list[dict]], gs1_rows: list[dict],
                          gs1_near_rows: list[dict] | None = None,
                          report_date: date | None = None) -> Path:
    # The PDF identifies the fixtures it actually contains, not its creation day.
    # Multiple MatchDates are represented by an inclusive date range.
    match_dates = set()
    for engine_rows in results_by_engine.values():
        for row in engine_rows:
            parsed = _parse_date(row.get("MatchDate"))
            if parsed is not None:
                match_dates.add(parsed)
    for row in list(gs1_rows) + list(gs1_near_rows or []):
        parsed = _parse_date(row.get("MatchDate"))
        if parsed is not None:
            match_dates.add(parsed)
    if not match_dates:
        raise ValueError("PDF pronostici: nessuna MatchDate valida negli output")
    first_day, last_day = min(match_dates), max(match_dates)
    report_date = last_day  # Historical statistics must not use a later generation date.
    date_label = (first_day.isoformat() if first_day == last_day
                  else f"{first_day.isoformat()}_{last_day.isoformat()}")
    display_date = (first_day.strftime("%d/%m/%Y") if first_day == last_day
                    else f"{first_day.strftime('%d/%m/%Y')} - {last_day.strftime('%d/%m/%Y')}")
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    organize_reports()
    output = OUTPUT_DIR / f"GioOver_{date_label}.pdf"
    styles = _styles()
    band_records = empirical_bands.load_records()

    cautious_ranked = _rank_engines(V20_FAMILY, report_date)
    if cautious_ranked:
        cautious_best = cautious_ranked[0]
    else:
        cautious_best = _best_engine(V20_FAMILY, report_date, fallback="v20plus")

    def has_high_today(engine_name: str) -> bool:
        for row in results_by_engine.get(engine_name, []):
            band = str(row.get("Band", "") or "").strip().upper()
            if band == "ALTA" or band.startswith("IMM-ALTA-"):
                return True
        return False

    cautious = cautious_best
    for candidate in cautious_ranked:
        if has_high_today(candidate["engine"]):
            cautious = candidate
            break
    permissive_ranked = _rank_engines(_permissive_candidates(), report_date)
    permissive = (
        permissive_ranked[0]
        if permissive_ranked
        else {"engine": "", "ok": 0, "ko": 0, "total": 0, "pct": 0.0}
    )
    permissive_second = (
        permissive_ranked[1]
        if permissive.get("engine") == "v31" and len(permissive_ranked) > 1
        else None
    )

    # A regenerated report must match the choices frozen in its results report.
    # A correction to an existing day's choice requires explicitly replacing its manifest.
    selection_path = Path("data/storico/report_selections") / f"{report_date.isoformat()}.csv"
    frozen = ({row.get("Role"): row.get("Engine") for row in _read_csv(selection_path)}
              if first_day == last_day and selection_path.exists() else {})
    if frozen.get("cautious"):
        cautious = _weekly_stats(frozen["cautious"], report_date)
    if frozen.get("permissive"):
        permissive = _weekly_stats(frozen["permissive"], report_date)
        second_engine = frozen.get("permissive_second", "")
        permissive_second = _weekly_stats(second_engine, report_date) if second_engine else None

    # Never silently replace the choices originally shown for the same date.
    if first_day == last_day:
        if not selection_path.exists():
            selection_path.parent.mkdir(parents=True, exist_ok=True)
            with selection_path.open("w", newline="", encoding="utf-8-sig") as fh:
                writer = csv.DictWriter(fh, fieldnames=["Role", "Engine"], delimiter=";")
                writer.writeheader()
                writer.writerow({"Role": "cautious", "Engine": cautious["engine"]})
                writer.writerow({"Role": "permissive", "Engine": permissive["engine"]})
                writer.writerow({"Role": "permissive_second", "Engine": permissive_second["engine"] if permissive_second else ""})

    doc = SimpleDocTemplate(
        str(output), pagesize=A4, rightMargin=10*mm, leftMargin=10*mm,
        topMargin=10*mm, bottomMargin=11*mm,
        title=f"GioOver - Pronostici {date_label}",
        author="GioOver",
    )
    story = [
        _p("GioOver - Pronostici giornalieri", styles["title"]),
        _p(display_date, styles["subtitle"]),
        _p("Fasce: snapshot " + (next(iter(band_records.values())).get("AsOf", "sconosciuto") if band_records else "non disponibile"), styles["meta"]),
        Spacer(1, 4*mm),
    ]

    def section(title, body, meta=None):
        if isinstance(body, Paragraph) and body.text == "NESSUN PRONOSTICO OGGI":
            meta = None  # Evita descrizioni prolisse quando la tabella e vuota.
        block = [_p(title, styles["section"])]
        if meta is not None:
            block += [meta, Spacer(1, 1.5*mm)]
        block += [body, Spacer(1, 2*mm)]
        story.append(KeepTogether(block[:2]) if len(block) >= 2 else block[0])
        story.extend(block[2:] if len(block) >= 2 else [])

    c_rows = _over_rows(results_by_engine.get(cautious["engine"], []))
    if frozen.get("cautious"):
        cautious_text = f"Selezione prudente della famiglia V20 registrata per questa giornata: {cautious['engine']}."
    elif cautious["engine"] != cautious_best["engine"]:
        cautious_text = (
            f"Il migliore della settimana e' {cautious_best['engine']}, ma oggi non produce "
            f"selezioni ALTA. Per la selezione odierna usiamo quindi {cautious['engine']}, "
            "primo engine successivo della famiglia V20 con almeno una ALTA."
        )
    elif has_high_today(cautious["engine"]):
        cautious_text = (
            f"Selezione prudente della famiglia V20. {cautious['engine']} e' il migliore "
            "della settimana e oggi produce almeno una selezione ALTA."
        )
    else:
        cautious_text = (
            f"Il migliore della settimana e' {cautious_best['engine']}. Nessun engine della "
            "famiglia V20 disponibile oggi produce selezioni ALTA; viene mantenuto il migliore "
            "settimanale come riferimento."
        )
    section("ALGORITMO CAUTO", _table(c_rows, styles, engine=cautious["engine"], records=band_records),
            _description(cautious_text,
                         _alta_performance(cautious["engine"], report_date), styles))

    p_rows = _over_rows(results_by_engine.get(permissive["engine"], []))
    permissive_text = (
        f"Selezione registrata per questa giornata: {permissive['engine']}. "
        "Il rendimento ALTA indicato e' aggiornato agli esiti attualmente disponibili."
        if frozen.get("permissive") else
        f"Selezione fuori dalla famiglia V20: {permissive['engine']}, scelto sulle ALTA "
        "Over 2.5 degli ultimi 7 giorni tra gli engine ammessi; almeno 5 esiti quando disponibili."
    )
    section("ALGORITMO PERMISSIVO", _table(p_rows, styles, engine=permissive["engine"], records=band_records),
            _description(permissive_text,
                         _alta_performance(permissive["engine"], report_date), styles))
    if permissive_second is not None:
        second_rows = _over_rows(
            results_by_engine.get(permissive_second["engine"], [])
        )
        first_keys = {
            (r.get("LeagueId"), r.get("MatchDate"), r.get("Home"), r.get("Away"))
            for r in p_rows
        }
        second_rows = [
            r for r in second_rows
            if (r.get("LeagueId"), r.get("MatchDate"), r.get("Home"), r.get("Away"))
            not in first_keys
        ]
        section(
            "PERMISSIVO - SECONDA SCELTA",
            _table(second_rows, styles, engine=permissive_second["engine"], records=band_records),
            _description(f"{permissive_second['engine']} affianca V31 per aumentare il numero di opportunita'; sono escluse le partite gia' indicate da V31.",
                         _alta_performance(permissive_second["engine"], report_date), styles),
        )

    special_descriptions = {
        "v27": (
            "Over 2.5 molto selettivo: richiede forte attacco della squadra di casa "
            "(HomeAttack >=12.428) e almeno 2.20 gol subiti di media dall'ospite nelle ultime 5. "
            "MEDIA sperimentale: HomeAttack >=11 e gol subiti ospite >=1.70."
        ),
        "v28": (
            "Over 2.5 sperimentale: HomeAttack >=12.428 e almeno 3.00 gol subiti "
            "di media dall'ospite nelle ultime 5; soglia da validare prospetticamente."
        ),
        "v30": (
            "Over 2.5 specializzato negli storici giovani: lavora con maturita' 7-8 gare, "
            "forte tendenza Over recente e crescita dei gol fatti rispetto allo storico."
        ),
        "veg90": (
            "ALTA invariata; quattro MEDIE sperimentali. Una partita puo appartenere "
            "a piu MEDIE: le statistiche per fascia non sono sommabili."
        ),
        "vg2.2": (
            "Filtro GOL selettivo derivato da VG1: mantiene segnali VG1 ALTA con "
            "MinGF nelle ultime 5 superiore a 2.2."
        ),
        "vg2.6": (
            "Filtro GOL ancora piu' restrittivo: segnale VG1 ALTA e MinGF nelle "
            "ultime 5 superiore a 2.6. E' pensato per produrre poche selezioni molto mirate."
        ),
        "vg3strict": (
            "Selezione GOL condivisa dalle prime due ALTA di VG3 e dalle prime due "
            "del modello BTTS sui driver V25, con MinVenue almeno 7.5."
        ),
    }
    report_predictions = {}
    for engine in SPECIAL_ENGINES:
        rows = results_by_engine.get(engine, [])
        if engine == "v27":
            rows = sorted(rows, key=_v27_sort_key)
        market = "BTTS" if engine.startswith("vg") else "Over25"
        meta = _description(
            special_descriptions[engine],
            _performance(engine, report_date, market=market, selected_only=engine in {"v27", "veg90", "vg2.2", "vg2.6", "vg3strict"}),
            styles,
        )
        if engine == "veg90":
            rows = veg90_monitor.unique_rows(rows)
            report_predictions[engine] = rows
            performance = veg90_monitor.windows(_history(engine), report_date)
            section(engine.upper(), _table(rows, styles, engine=engine, records=band_records, show_score=True, preserve_media=True), meta)
            for label in (*veg90_monitor.BANDS, "COMPLESSIVO"):
                line = " | ".join(
                    f"{period}: {veg90_monitor.format_market(groups[label]['Over25'])}"
                    for period, groups in performance.items()
                )
                story.append(_p(f"{label} - Over 2.5 | {line}", styles["meta_stats"]))
            story.append(Spacer(1, 2*mm))
        else:
            report_predictions[engine] = rows
            section(SPECIAL_ENGINE_LABELS.get(engine, engine.upper()), _table(rows, styles, engine=engine, records=band_records, show_score=True, preserve_media=engine == "v27"), meta)

    # Le sezioni BTTS vengono dopo tutti gli engine Over (V27, V28, V30, VEG90).
    goal_rows = _vg1_rows(results_by_engine.get("vg1", []))
    section("GOL - VG1", _table(goal_rows, styles, engine="vg1", records=band_records, vg1=True),
            _description("Engine dedicato al mercato GOL/BTTS.",
                         _performance("vg1", report_date, market="BTTS", min_score=65), styles))

    section(
        "GS1 - OVER 2.5",
        _table(gs1_rows, styles, engine="gs1_over", records=band_records, gs1=True),
        _description(
            "GS1 e' un selettore Over 2.5 indipendente dagli engine di ranking, progettato per "
            "mettere a disposizione un gruppo ristretto di partite affidabili con cui costruire, "
            "una schedina da 2 o 3 Over 2.5, secondo le selezioni disponibili. Combina la "
            "frequenza Over storica minima delle due squadre con il peggioramento recente dei gol "
            "subiti (DeltaGA). Le ALTA costituiscono il nucleo piu' forte; MEDIA e Near ampliano "
            "il bacino quando servono alternative per completare il ticket.",
            _gs1_performance(report_date),
            styles,
        ),
    )
    section(
        "GS1 OVER - NEAR",
        _table(gs1_near_rows or [], styles, engine="gs1_over", records=band_records, gs1=True),
        _p(
            "Zona di osservazione vicina alle soglie GS1: MinOverFull >=0.70 e DeltaGA >=0.22. "
            "Non e' una selezione ufficiale GS1: e' il bacino di supporto per individuare possibili "
            "alternative per completare la schedina di 2 o 3 partite.",
            styles["meta"],
        ),
    )

    story += [
        Spacer(1, 3*mm),
        _p("LEGENDA", styles["section"]),
        _p("Verifica: OK e totale nel periodo cronologico di verifica retrospettiva della fascia; verde piu intenso indica rendimento storico piu alto. L'asterisco indica la fascia candidata migliore nel periodo precedente, confermata dai requisiti minimi di verifica. Il trattino indica dati insufficienti o non confrontabili. Non e una probabilita garantita.", styles["legend"]),
        _p("ALTA = confidenza elevata. MEDIA-ALTA = fascia MEDIA con score >70. "
           "IMM = almeno una squadra ha meno di 5 partite pregresse; il numero finale e' il totale "
           "delle gare pregresse delle due squadre. GOL = entrambe le squadre segnano. "
           "OVER 2.5 = almeno 3 gol complessivi.", styles["legend"]),
    ]

    def footer(canvas, doc):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(MUTED)
        canvas.drawString(10*mm, 6*mm, f"GioOver | {display_date}")
        canvas.drawRightString(A4[0]-10*mm, 6*mm, f"Pagina {doc.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    _save_report_predictions(match_dates, report_predictions)
    organize_reports()
    final_output = output if output.exists() else OUTPUT_DIR / "OLD" / output.name
    print(f"[REPORT] PDF giornaliero generato: {final_output}")
    return final_output

