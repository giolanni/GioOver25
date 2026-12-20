"""Post-results PDF, GS1 frozen tickets and historical ALTA leaderboards."""
from __future__ import annotations

import csv
from datetime import date, datetime, time, timedelta, timezone
from zoneinfo import ZoneInfo
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,PageBreak
from . import daily_report as dr
from . import kickoff_times
from . import veg90_monitor
from .engine_descriptions import description as engine_description
from .team_names import normalize_team_name

TICKETS=Path("data/storico/gs1_over/schedine_gs1.csv")
FIELDS=["MatchDate","Rank","LeagueId","Home","Away","Band","MinOverRateFull","DeltaGA","Status","HG","AG","Outcome","KickoffOriginario"]
VOID_FILE=Path("data/storico/gs1_over/liquidazioni_void.csv")
VOID_FIELDS=["MatchDate","LeagueId","Home","Away","DeadlineUTC","SettledAtUTC","TimeSource"]
ROME=ZoneInfo("Europe/Rome")
STAKE=5.0
ODDS=2.0
INITIAL=100.0

def matchkey(r):
    league=str(r.get("LeagueId","")).strip()
    return (league,str(r.get("MatchDate","")).strip(),normalize_team_name(league,r.get("Home","")),normalize_team_name(league,r.get("Away","")))

def _num(v):
    try:return float(v)
    except (ValueError,TypeError):return 0.0

def freeze_tickets():
    """Persist ticket before results; never replace already frozen choices."""
    existing=dr._read_csv(TICKETS)
    frozen_dates={r["MatchDate"] for r in existing}
    official=dr._read_csv(Path("data/storico/gs1_over/storico_gs1_over.csv"))
    near=dr._read_csv(Path("data/storico/gs1_over/storico_gs1_over_near.csv"))
    by_date={}
    kickoff_index=kickoff_times.index()
    for row in official+near:
        by_date.setdefault(row["MatchDate"],[]).append(row)
    added=0
    for day,rows in sorted(by_date.items()):
        if day in frozen_dates:continue
        # Do not reconstruct past tickets from hindsight. Only freeze today/future.
        if day<date.today().isoformat():continue
        unique={}
        for row in rows:unique.setdefault(matchkey(row),row)
        priority={"ALTA":0,"MEDIA":1,"PROX-ALTA":2,"PROX-MEDIA-DELTA":3,"PROX-MEDIA-OVER":4,"NEAR":3}
        picks=sorted(unique.values(),key=lambda r:(priority.get(r.get("Band"),9),-_num(r.get("MinOverRateFull")),-_num(r.get("DeltaGA")),matchkey(r)))[:3]
        if len(picks)<2:continue
        for i,row in enumerate(picks,1):
            existing.append({**{k:row.get(k,"") for k in FIELDS},"Rank":str(i),
                             "KickoffOriginario":kickoff_times.kickoff(row,kickoff_index) or ""})
            added+=1
    if added:
        TICKETS.parent.mkdir(parents=True,exist_ok=True)
        with TICKETS.open("w",newline="",encoding="utf-8-sig") as fh:
            writer=csv.DictWriter(fh,fieldnames=FIELDS,delimiter=";",extrasaction="ignore")
            writer.writeheader();writer.writerows(existing)
    return added

def _void_deadline(row):
    """72 ore dall'inizio previsto; senza orario, dal termine del giorno di gara."""
    day=dr._parse_date(row.get("MatchDate"))
    if day is None:
        return None, "DATA_MANCANTE"
    raw=str(row.get("KickoffOriginario","") or "").strip()
    try:
        kick=time.fromisoformat(raw) if raw else None
    except ValueError:
        kick=None
    if kick is not None and kick.tzinfo is None:
        origin=datetime.combine(day,kick,tzinfo=ROME)
        source="ORARIO_ORIGINARIO"
    else:
        origin=datetime.combine(day+timedelta(days=1),time.min,tzinfo=ROME)
        source="FINE_GIORNATA"
    return origin.astimezone(timezone.utc)+timedelta(hours=72),source


def ticket_summary(*, now=None):
    """Liquida le quote annullate una volta scaduto il termine, conservando la decisione."""
    now=now or datetime.now(timezone.utc)
    if now.tzinfo is None:
        raise ValueError("now deve includere il fuso orario")
    now=now.astimezone(timezone.utc)
    tickets=dr._read_csv(TICKETS)
    official=dr._read_csv(Path("data/storico/gs1_over/storico_gs1_over.csv"))
    near=dr._read_csv(Path("data/storico/gs1_over/storico_gs1_over_near.csv"))
    lookup={}
    for row in official+near:
        key=matchkey(row)
        prev=lookup.get(key)
        if prev is None:
            lookup[key]=row
            continue
        old_outcome=str(prev.get("Outcome","") or "").strip().upper()
        new_outcome=str(row.get("Outcome","") or "").strip().upper()
        if old_outcome in ("OK","KO") and new_outcome in ("OK","KO") and old_outcome!=new_outcome:
            raise ValueError(f"GS1: esiti discordanti per {key}; liquidazione bloccata")
        if new_outcome in ("OK","KO") and old_outcome not in ("OK","KO"):
            lookup[key]=row

    ledger=dr._read_csv(VOID_FILE)
    void_keys={matchkey(row) for row in ledger}
    days={}
    added=[]
    ticket_sizes={}
    for row in tickets:
        ticket_sizes[row.get("MatchDate","")]=ticket_sizes.get(row.get("MatchDate",""),0)+1
    for r in tickets:
        if ticket_sizes.get(r.get("MatchDate","")) not in (2,3):
            continue
        key=matchkey(r)
        actual=lookup.get(key,{})
        outcome=str(actual.get("Outcome","") or "").strip().upper()
        if key in void_keys:
            outcome="VOID"
        elif outcome not in ("OK","KO"):
            deadline,source=_void_deadline(r)
            if deadline is not None and now>=deadline:
                entry={field:r.get(field,"") for field in ("MatchDate","LeagueId","Home","Away")}
                entry.update(DeadlineUTC=deadline.isoformat(),SettledAtUTC=now.isoformat(),TimeSource=source)
                added.append(entry)
                void_keys.add(key)
                outcome="VOID"
            else:
                outcome=""
        days.setdefault(r["MatchDate"],[]).append({
            **r,"Outcome":outcome,"Status":actual.get("Status",r.get("Status","")),
            "HG":actual.get("HG",""),"AG":actual.get("AG",""),
        })

    if added:
        import os
        VOID_FILE.parent.mkdir(parents=True,exist_ok=True)
        temporary=VOID_FILE.with_suffix(".tmp")
        with temporary.open("w",newline="",encoding="utf-8-sig") as fh:
            writer=csv.DictWriter(fh,fieldnames=VOID_FIELDS,delimiter=";",extrasaction="ignore")
            writer.writeheader()
            writer.writerows(ledger+added)
        os.replace(temporary,VOID_FILE)

    wins=losses=pending=refunded=0
    profit=0.0
    outcomes={}
    # Quota totale 2.0 stimata ripartendo equamente le quote sulle 3 partite.
    per_leg=ODDS**(1.0/3.0)
    for day,rows in sorted(days.items()):
        if len(rows) not in (2,3):
            continue
        statuses=[r["Outcome"] for r in rows]
        if "KO" in statuses:
            status="PERSA";losses+=1;profit-=STAKE
        elif any(x not in ("OK","VOID") for x in statuses):
            status="IN ATTESA";pending+=1
        elif all(x=="VOID" for x in statuses):
            status="RIMBORSATA";refunded+=1
        else:
            status="VINTA";wins+=1
            payout=STAKE*(per_leg**statuses.count("OK"))
            profit+=payout-STAKE
        outcomes[day]=(status,sorted(rows,key=lambda r:int(r["Rank"])))
    return outcomes,{"wins":wins,"losses":losses,"pending":pending,"refunded":refunded,
                     "profit":profit,"balance":INITIAL+profit}

def reconstruct_two_pick_ticket(day):
    """Show a retrospective view only when the archived candidate set has two rows.

    This is not a frozen ticket: timestamps and 72-hour settlement are unknown,
    so it must never be written to the ticket history or the virtual balance.
    """
    if day >= date.today():
        return None
    iso=day.isoformat()
    if any(r.get("MatchDate")==iso for r in dr._read_csv(TICKETS)):
        return None
    official=dr._read_csv(Path("data/storico/gs1_over/storico_gs1_over.csv"))
    near=dr._read_csv(Path("data/storico/gs1_over/storico_gs1_over_near.csv"))
    unique={}
    for row in official+near:
        if row.get("MatchDate")!=iso:
            continue
        key=matchkey(row)
        previous=unique.get(key)
        outcome=str(row.get("Outcome","") or "").strip().upper()
        if previous is not None:
            old=str(previous.get("Outcome","") or "").strip().upper()
            if old in ("OK","KO") and outcome in ("OK","KO") and old!=outcome:
                raise ValueError(f"GS1: esiti discordanti per {key}; ricostruzione bloccata")
            if old in ("OK","KO"):
                continue
        unique[key]=row
    rows=list(unique.values())
    if len(rows)!=2 or any(dr._parse_date(r.get("PredictionDate")) is None or
                           dr._parse_date(r.get("PredictionDate"))>day for r in rows):
        return None
    rows=_gs1_order(rows)
    results=[str(r.get("Outcome","") or "").strip().upper() for r in rows]
    state="PERSA" if "KO" in results else "VINTA" if all(x=="OK" for x in results) else "IN ATTESA"
    return state,rows


def _selected_forecast_row(engine, row):
    """Historical fallback mirrors the engine's selection-only output policy."""
    from .engines.factory import get_engine
    module=get_engine(engine)
    if engine=="vg3strict":
        allowed=("ALTA",)
    elif getattr(module,"SELECTION_ONLY",False):
        allowed=getattr(module,"SELECTION_BANDS",("ALTA",))
    else:
        return True
    band=str(row.get("Band","") or "").strip().upper()
    if band.startswith("IMM-"):
        base, _, suffix=band[4:].rpartition("-")
        if suffix.isdigit():
            band=base
    return band in allowed


def _report_engine_rows(engine, day, minimum=None):
    history=[r for r in dr._history(engine) if r.get("MatchDate")==day.isoformat()]
    path=dr.REPORT_PREDICTIONS_DIR / f"{day.isoformat()}.csv"
    snapshot=dr._read_csv(path) if path.exists() else []
    entries=[r for r in snapshot if r.get("Engine")==engine]
    if path.exists() and engine in dr.SPECIAL_ENGINES:
        if not entries:
            print(f"[REPORT WARN] Manifest pronostici incompleto per {engine}: {path}")
            return []
        by_key={}
        for row in history:
            key=matchkey(row)
            previous=by_key.get(key)
            if previous is not None:
                combined=dict(previous)
                for field in ("HG","AG","Goals","Over25","BTTS"):
                    old=str(previous.get(field,"") or "").strip().upper()
                    new=str(row.get(field,"") or "").strip().upper()
                    if old and new and old!=new:
                        raise ValueError(f"Storico {engine}: risultati discordanti per {key}")
                    if new:
                        combined[field]=row[field]
                by_key[key]=combined
            else:
                by_key[key]=row
        output=[]
        for forecast in entries:
            if forecast.get("Kind")!="PICK":
                continue
            actual=by_key.get(matchkey(forecast),{})
            # Keep band and score as shown in the forecast; only outcomes are updated.
            output.append({**forecast, **{k:actual.get(k,"") for k in
                           ("MatchStatus","HG","AG","Goals","Over25","BTTS")}})
        return output
    return [r for r in history if r.get("PredictionDate","")<=day.isoformat()
            and (minimum is None or _num(r.get("Score"))>minimum)
            and _selected_forecast_row(engine,r)]


def leaderboard(day,market,weekly=False):
    start=day-timedelta(days=6) if weekly else day
    stats=[]
    for folder in sorted(dr.HISTORY_DIR.glob("*")):
        if not folder.is_dir():continue
        engine=folder.name
        if market=="BTTS" and not engine.startswith("vg"):continue
        unique={}
        for r in dr._history(engine):
            d=dr._parse_date(r.get("MatchDate"))
            if d is None or not(start<=d<=day):continue
            if str(r.get("Band","")).strip().upper()!="ALTA":continue
            k=matchkey(r)
            if k in unique:
                old=unique[k]
                if (old.get(market),old.get("HG"),old.get("AG"))!=(r.get(market),r.get("HG"),r.get("AG")):
                    raise ValueError(f"Storico {engine}: duplicato discordante {k}; classifica bloccata")
                continue
            unique[k]=r
        ok=ko=0
        for r in unique.values():
            outcome=str(r.get(market,"")).strip().upper()
            if outcome=="OK":ok+=1
            elif outcome=="KO":ko+=1
        if ok+ko:stats.append((engine,ok,ko,ok+ko,100*ok/(ok+ko)))
    return sorted(stats,key=lambda x:(-x[4],-x[3],x[0]))

def perfect_days_leaderboard(day,market):
    """Cumulative 100%-OK ALTA days, excluding incomplete days and duplicates."""
    stats=[]
    for folder in sorted(dr.HISTORY_DIR.glob("*")):
        if not folder.is_dir():continue
        engine=folder.name
        if market=="BTTS" and not engine.startswith("vg"):continue
        unique={}
        for r in dr._history(engine):
            d=dr._parse_date(r.get("MatchDate"))
            if d is None or d>day:continue
            if str(r.get("Band","")).strip().upper()!="ALTA":continue
            k=matchkey(r)
            if k in unique:
                old=unique[k]
                if (str(old.get(market,"")).strip().upper(),old.get("HG"),old.get("AG")) != (
                    str(r.get(market,"")).strip().upper(),r.get("HG"),r.get("AG")):
                    raise ValueError(f"Storico {engine}: duplicato discordante {k}; classifica giornate bloccata")
                continue
            unique[k]=r
        by_day={}
        for r in unique.values():
            by_day.setdefault(r["MatchDate"],[]).append(str(r.get(market,"")).strip().upper())
        completed=[outcomes for outcomes in by_day.values()
                   if outcomes and all(o in ("OK","KO") for o in outcomes)]
        total=len(completed)
        perfect=sum(all(o=="OK" for o in outcomes) for outcomes in completed)
        if total:
            stats.append((engine,perfect,total,100*perfect/total))
    return sorted(stats,key=lambda x:(-x[3],-x[2],x[0]))


def _perfect_days_table(rows,styles):
    if not rows:
        return dr._p("Nessuna giornata ALTA completamente risolta.",styles["empty"])
    data=[["Engine","Giorni 100% OK / Totale","% giorni 100% OK"]]
    for engine,perfect,total,pct in rows:
        data.append([engine,f"{perfect}/{total}",f"{pct:.2f}%"])
    t=Table(data,colWidths=[60*mm,60*mm,55*mm],repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND",(0,0),(-1,0),dr.INK),
        ("TEXTCOLOR",(0,0),(-1,0),colors.white),
        ("GRID",(0,0),(-1,-1),.25,dr.LINE),
        ("FONTSIZE",(0,0),(-1,-1),8),
        ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,dr.LIGHT]),
    ]))
    return t


def _engine_legend(market,styles):
    """Compact legend for the rankings; maximum two short lines per entry."""
    if market=="BTTS":
        lines=[
            "VG1: modello BTTS originale; selezioni secondo le fasce native.",
            "VG1.2: score 65-<70; solo selezioni aggiuntive rispetto alle ALTA VG1.",
            "VG1.3: score 68-<72; solo selezioni aggiuntive rispetto alle ALTA VG1.",
            "VG1.4: score 65-<72; solo selezioni aggiuntive rispetto alle ALTA VG1.",
            "VG2.2 / VG2.6: varianti VG1 con MinGFL5 rispettivamente >=2.2 / >=2.6.",
        ]
    else:
        lines=[
            "V20: engine originale; famiglia V20 plus/select = promozioni o sottoinsiemi.",
            "Suffisso def: variante con penalizzazione delle difese forti.",
            "V30 / V31: engine dedicati a campioni con storico giovane.",
            "Altri V*: versioni autonome del ranking Over 2.5.",
            "VG: selezioni BTTS valutate qui anche sul risultato Over 2.5.",
        ]
    return dr._p("Legenda engine - "+" | ".join(lines),styles["meta"])


def _gs1_order(rows):
    """Same priority as freeze_tickets: ALTA, MEDIA, then NEAR."""
    priority={"ALTA":0,"MEDIA":1,"PROX-ALTA":2,"PROX-MEDIA-DELTA":3,
              "PROX-MEDIA-OVER":4,"NEAR":3,"OSSERVAZIONE":3}
    return sorted(rows,key=lambda r:(
        priority.get(str(r.get("Band","")).strip().upper(),9),
        -_num(r.get("MinOverRateFull")),
        -_num(r.get("DeltaGA")),
        matchkey(r)))


def _results_table(rows,market,styles,gs1=False,ticket_keys=None,preserve_media=False,ticket_void_keys=None):
    ticket_keys=ticket_keys or set()
    ticket_void_keys=ticket_void_keys or set()
    headers=["Ora","Lega","Partita","Score","Fascia","Ris.","Esito"]
    times=kickoff_times.index()
    data=[headers]
    for r in rows:
        outcome=str(r.get("Outcome" if gs1 else market,"") or "").strip().upper()
        hg,ag=r.get("HG",""),r.get("AG","")
        score=f"{hg}-{ag}" if str(hg).strip() and str(ag).strip() else "-"
        data.append([kickoff_times.kickoff(r,times) or "-",dr._p(r.get("LeagueId",""),styles["cell"]),
                     dr._p(dr._match(r),styles["cell_bold"]),
                     dr._p((f"{_num(r.get('MinOverRateFull')):.3f} / {_num(r.get('DeltaGA')):+.3f}" if gs1 else str(r.get("Score","") or "N/D")),styles["cell"]),
                     dr._p(("OSSERVAZIONE" if gs1 and str(r.get("Band","")).startswith(("PROX-","NEAR")) else dr._display_band(r, preserve_media=preserve_media)),styles["cell"]),
                     score,((f"ANN/{outcome}" if outcome in ("OK","KO") else "ANNULL.")
                            if gs1 and matchkey(r) in ticket_void_keys
                            else outcome if outcome in ("OK","KO") else "ATTESA")])
    if len(data)==1:return dr._p("NESSUN PRONOSTICO",styles["empty"])
    table=Table(data,colWidths=[13*mm,28*mm,57*mm,29*mm,23*mm,12*mm,13*mm],repeatRows=1)
    commands=[("BACKGROUND",(0,0),(-1,0),dr.INK),("TEXTCOLOR",(0,0),(-1,0),colors.white),
              ("FONTNAME",(0,0),(-1,0),"Helvetica-Bold"),("FONTSIZE",(0,0),(-1,-1),7),
              ("VALIGN",(0,0),(-1,-1),"MIDDLE"),("GRID",(0,0),(-1,-1),.25,dr.LINE)]
    for i,r in enumerate(rows,1):
        if gs1 and matchkey(r) in ticket_keys:
            commands.extend([("LINEBELOW",(0,i),(-1,i),1.8,colors.HexColor("#B7791F")),
                             ("LINEBEFORE",(0,i),(0,i),3,colors.HexColor("#B7791F"))])
        outcome=str(r.get("Outcome" if gs1 else market,"") or "").strip().upper()
        shade=(colors.HexColor("#FFF0C2") if gs1 and matchkey(r) in ticket_void_keys else
               colors.HexColor("#B7EBC9") if outcome=="OK" else
               colors.HexColor("#FFC5C5") if outcome=="KO" else colors.HexColor("#F2F4F7"))
        commands.append(("BACKGROUND",(0,i),(-1,i),shade))
    table.setStyle(TableStyle(commands))
    return table

def _results_summary(rows, market, styles, gs1=False, include_media=False):
    """GS1: all proposals and each populated band; other engines: ALTA separately."""
    def summary(label, group):
        outcomes = [str(r.get("Outcome" if gs1 else market, "") or "").strip().upper()
                    for r in group]
        ok, ko = outcomes.count("OK"), outcomes.count("KO")
        pending = len(group) - ok - ko
        text = f"Totale {label} {len(group)}  |  OK {ok}  |  KO {ko}"
        if pending:
            text += f"  |  In attesa {pending}"
        if gs1 or include_media:
            pct = f"{100 * ok / (ok + ko):.2f}%".replace(".", ",") if ok + ko else "N/D"
            text += f"  |  % OK {pct}"
        return text

    def band(row):
        return str(row.get("Band", "") or "").strip().upper()

    if gs1:
        groups = {}
        for row in rows:
            name = band(row)
            if name.startswith(("PROX-", "NEAR")):
                name = "OSSERVAZIONE"
            groups.setdefault(name or "NON CLASSIFICATA", []).append(row)
        labels = [summary("COMPLESSIVO", rows)]
        priority = {"ALTA": 0, "MEDIA": 1, "OSSERVAZIONE": 2}
        for name in sorted(groups, key=lambda n: (priority.get(n, 9), n)):
            labels.append(summary(name, groups[name]))
    else:
        high = [r for r in rows if band(r) == "ALTA"]
        immature = [r for r in rows if band(r).startswith("IMM-ALTA-")]
        labels = [summary("ALTA", high)]
        if include_media:
            labels.append(summary("MEDIA", [r for r in rows if band(r) == "MEDIA"]))
        if immature:
            labels.append(summary("IMM-ALTA", immature))
    return [dr._p(label, styles["meta_stats"]) for label in labels]


def _results_with_summary(rows, market, styles, gs1=False, ticket_keys=None, include_media=False, ticket_void_keys=None):
    if not rows:
        return dr._p("NESSUN PRONOSTICO", styles["empty"])
    return [*_results_summary(rows, market, styles, gs1=gs1, include_media=include_media),
            Spacer(1, 1.5*mm),
            _results_table(rows, market, styles, gs1=gs1, ticket_keys=ticket_keys, preserve_media=include_media, ticket_void_keys=ticket_void_keys)]

def _ranking_table(rows,styles):
    if not rows:return dr._p("Nessun esito ALTA definitivo.",styles["empty"])
    data=[["Engine","OK","KO","Totale","% OK"]]
    for e,ok,ko,total,pct in rows:
        data.append([e,str(ok),str(ko),str(total),f"{pct:.2f}%"])
    t=Table(data,colWidths=[70*mm,25*mm,25*mm,25*mm,30*mm],repeatRows=1)
    t.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),dr.INK),("TEXTCOLOR",(0,0),(-1,0),colors.white),
                          ("GRID",(0,0),(-1,-1),.25,dr.LINE),("FONTSIZE",(0,0),(-1,-1),8),
                          ("ROWBACKGROUNDS",(0,1),(-1,-1),[colors.white,dr.LIGHT])]))
    return t

def generate_results_report(day:date):
    dr.organize_reports()
    styles=dr._styles()
    path=dr.OUTPUT_DIR/f"GioOver_Risultati_{day.isoformat()}.pdf"
    path.parent.mkdir(parents=True,exist_ok=True)
    story=[dr._p("GioOver - Consuntivo risultati",styles["title"]),
           dr._p(day.strftime("%d/%m/%Y"),styles["subtitle"]),Spacer(1,4*mm)]
    def section(title,content):
        story.append(dr._p(title,styles["section"]))
        if isinstance(content, list):
            story.extend(content)
        else:
            story.append(content)
        story.append(Spacer(1,3*mm))
    # Reuse the morning report's sections, filtering by the original PredictionDate.
    # Mirror the morning report's fallback and second permissive choice.
    # Prefer a frozen selection manifest when available, to avoid look-ahead.
    selection_file=Path("data/storico/report_selections") / f"{day.isoformat()}.csv"
    frozen={r.get("Role"):r.get("Engine") for r in dr._read_csv(selection_file)}
    def day_rows(engine,minimum=70):
        return [r for r in dr._history(engine) if r.get("MatchDate")==day.isoformat()
                and r.get("PredictionDate","")<=day.isoformat()
                and _num(r.get("Score"))>minimum]
    cautious_ranked=dr._rank_engines(dr.V20_FAMILY,day)
    cautious_best=cautious_ranked[0]["engine"] if cautious_ranked else ""
    cautious=frozen.get("cautious") or next(
        (c["engine"] for c in cautious_ranked if any(
            str(r.get("Band","")).upper()=="ALTA" or
            str(r.get("Band","")).upper().startswith("IMM-ALTA-")
            for r in day_rows(c["engine"]))),cautious_best)
    permissive_ranked=dr._rank_engines(dr._permissive_candidates(),day)
    permissive=frozen.get("permissive") or (permissive_ranked[0]["engine"] if permissive_ranked else "")
    second=frozen.get("permissive_second") or (
        permissive_ranked[1]["engine"] if permissive=="v31" and len(permissive_ranked)>1 else "")
    def engine_section(title,engine,market="Over25",minimum=None,exclude=None,*,show_engine=True):
        if not engine:return
        rows=_report_engine_rows(engine,day,minimum)
        if exclude:
            rows=[r for r in rows if matchkey(r) not in exclude]
        if engine=="v27":
            rows=sorted(rows,key=dr._v27_sort_key)
        if engine == "veg90":
            rows = veg90_monitor.unique_rows(rows)
            stats = veg90_monitor.band_stats(rows)
            summary = []
            for label in (*veg90_monitor.BANDS, "COMPLESSIVO"):
                group = stats[label]
                parts = []
                for key in ("Over25", "Over15", "BTTS"):
                    item = group[key]
                    parts.append(f"{key}: OK {item['ok']} KO {item['ko']} "
                                 f"{veg90_monitor.format_market(item)}")
                summary.append(dr._p(f"{label} | " + " | ".join(parts)
                                     + f" | Attesa {group['pending']}", styles["meta_stats"]))
            section(title, [*summary, Spacer(1, 1.5*mm),
                            _results_table(rows, market, styles, preserve_media=True)])
        else:
            section(f"{title} - {engine}" if show_engine else title,_results_with_summary(rows,market,styles,include_media=engine=="v27"))
        if rows:
            story.extend([dr._p(engine_description(engine),styles["meta"]),Spacer(1,2*mm)])
    engine_section("ALGORITMO CAUTO",cautious,minimum=70)
    engine_section("ALGORITMO PERMISSIVO",permissive,minimum=70)
    if second:
        engine_section("PERMISSIVO - SECONDA SCELTA",second,minimum=70,
                       exclude={matchkey(r) for r in day_rows(permissive)})
    for engine in dr.SPECIAL_ENGINES:
        if not engine.startswith("vg"):
            engine_section(engine.upper(),engine,"Over25")
    tickets,summary=ticket_summary()
    state,rows=tickets.get(day.isoformat(),("NON FORMATA",[]))
    reconstructed=reconstruct_two_pick_ticket(day) if not rows else None
    if reconstructed:
        state,rows=reconstructed
    ticket_keys={matchkey(r) for r in rows}
    for label,file in [("GS1 - OVER 2.5",Path("data/storico/gs1_over/storico_gs1_over.csv")),
                       ("GS1 - NEAR",Path("data/storico/gs1_over/storico_gs1_over_near.csv"))]:
        gs1_rows=_gs1_order([r for r in dr._read_csv(file) if r.get("MatchDate")==day.isoformat()])
        void_keys={matchkey(r) for r in rows if r.get("Outcome")=="VOID"}
        section(label,_results_with_summary(gs1_rows,"Outcome",styles,gs1=True,
                                            ticket_keys=ticket_keys,ticket_void_keys=void_keys))
    if rows:
        story.append(dr._p(f"Le {len(rows)} selezioni della schedina sono evidenziate con una linea color oro.",styles["meta"]))
    void_matches=[f"{r.get('Home','')} - {r.get('Away','')}" for r in rows if r.get("Outcome")=="VOID"]
    void_text=(f" Partite annullate (quota 1): {', '.join(void_matches)}." if void_matches else "")
    if reconstructed:
        ticket_text=(f"Ricostruzione a posteriori di 2 selezioni archiviate; esito sportivo attuale: {state}. "
                     "Non e' una schedina congelata: non sono verificabili l'orario della giocata o "
                     "eventuali recuperi dopo 72 ore. Ricostruzione esclusa dal bilancio virtuale. ")
    elif rows:
        ticket_text=f"Esito: {state}.{void_text} {len(rows)} selezioni congelate prima dei risultati. "
    else:
        ticket_text="Esito: NON FORMATA. Nessuna schedina di almeno 2 selezioni registrata. "
    section("GS1 - SCHEDINA",dr._p(
        ticket_text + "ANN/OK o ANN/KO indica un evento annullato nella schedina con esito sportivo disponibile. "
        "Il riepilogo delle selezioni resta basato sugli esiti sportivi. "
        "Le partite sono già elencate nella sezione GS1 - OVER 2.5 o GS1 - NEAR.",
        styles["meta"]))
    section("GS1 - BILANCIO VIRTUALE",dr._p(
        f"Vinte {summary['wins']} | Perse {summary['losses']} | Rimborsate {summary['refunded']} | "
        f"In attesa {summary['pending']} | Puntata EUR {STAKE:.2f} | Quota stimata per selezione {ODDS**(1/3):.3f} | "
        f"Utile EUR {summary['profit']:+.2f} | Saldo EUR {summary['balance']:.2f}. "
        "Se una partita non risulta conclusa entro 72 ore, quota 1; senza orario originario "
        "il termine decorre dalla fine del giorno previsto. Quote virtuali stimate: "
        "quota totale indicativa 2,00 con 3 selezioni o circa 1,59 con 2; "
        "gli eventi annullati hanno quota 1.",
        styles["meta"]))
    story.extend([_engine_legend("Over25",styles),Spacer(1,2*mm)])
    section("CLASSIFICA OVER 2.5 - GIORNATA",_ranking_table(leaderboard(day,"Over25"),styles))
    section("CLASSIFICA OVER 2.5 - 7 GIORNI",_ranking_table(leaderboard(day,"Over25",weekly=True),styles))
    section("OVER 2.5 - GIORNATE ALTA 100% OK (STORICO)",_perfect_days_table(perfect_days_leaderboard(day,"Over25"),styles))
    story.append(PageBreak())
    story.append(dr._p("GOL / BTTS",styles["section"]))
    engine_section("GOL - VG1","vg1","BTTS",minimum=65)
    for variant in ("vg1.2","vg1.3","vg1.4"):
        engine_section(variant.upper()+" - FASCIA AGGIUNTIVA",variant,"BTTS")
    for engine in dr.SPECIAL_ENGINES:
        if engine.startswith("vg"):
            label=dr.SPECIAL_ENGINE_LABELS.get(engine)
            engine_section(label or engine.upper(),engine,"BTTS",show_engine=label is None)
    story.extend([_engine_legend("BTTS",styles),Spacer(1,2*mm)])
    section("CLASSIFICA BTTS - GIORNATA",_ranking_table(leaderboard(day,"BTTS"),styles))
    section("CLASSIFICA BTTS - 7 GIORNI",_ranking_table(leaderboard(day,"BTTS",weekly=True),styles))
    section("BTTS - GIORNATE ALTA 100% OK (STORICO)",_perfect_days_table(perfect_days_leaderboard(day,"BTTS"),styles))
    doc=SimpleDocTemplate(str(path),pagesize=A4,rightMargin=10*mm,leftMargin=10*mm,
                          topMargin=10*mm,bottomMargin=11*mm)
    doc.build(story)
    dr.organize_reports()
    final_path = path if path.exists() else dr.OUTPUT_DIR / "OLD" / path.name
    print(f"[REPORT] Consuntivo generato: {final_path}")
    return final_path

def update_reports(input_file):
    # Snapshot only future/current fixtures; no retroactive ticket construction.
    freeze_tickets()
    dates=set()
    for r in dr._read_csv(Path(input_file)):
        d=dr._parse_date(r.get("MatchDate"))
        if d:dates.add(d)
    if not dates:
        # The results input may have been archived/emptied after a previous run.
        # Regenerate yesterday's report from the persistent ranking histories.
        dates.add(date.today()-timedelta(days=1))
        print("[REPORT] Nessuna data nel CSV risultati: rigenero il consuntivo di ieri.")
    for day in sorted(dates):
        generate_results_report(day)


def main():
    import argparse
    parser=argparse.ArgumentParser(description="Rigenera il PDF dei risultati senza reimportare risultati")
    parser.add_argument("--date", help="Data del report YYYY-MM-DD; predefinita: ieri")
    args=parser.parse_args()
    day=date.fromisoformat(args.date) if args.date else date.today()-timedelta(days=1)
    generate_results_report(day)


if __name__=="__main__":
    main()
