"""Calibrazione descrittiva delle fasce: dati antecedenti, verifica cronologica.

Non modifica engine o ranking. I tassi sono frequenze, non probabilita garantite.
"""
from __future__ import annotations

import csv
import math
import re
from collections import defaultdict
from datetime import date
from pathlib import Path

HISTORY = Path('data/storico/ranking')
GS1 = Path('data/storico/gs1_over')
OUTPUT = Path('data/analysis/score_bands/empirical_bands.csv')
KEY = ('MatchDate', 'LeagueId', 'Home', 'Away')
FIELDS = ('Engine', 'Market', 'Group', 'AsOf', 'TrainEnd', 'TrainOK', 'TrainTotal',
          'TestOK', 'TestTotal', 'TotalOK', 'Total', 'HitRate', 'Stable', 'BestTrain')
MIN_TRAIN, MIN_TEST, MAX_GAP = 20, 10, 20.0


def number(value):
    try:
        x = float(str(value).strip().replace(',', '.'))
        return x if math.isfinite(x) else None
    except (ValueError, TypeError):
        return None


def day(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (ValueError, TypeError):
        return None


def reason_number(row, field):
    m = re.search(r'(?<![A-Za-z0-9_])' + re.escape(field) + r'\s*=\s*([+-]?\d+(?:\.\d+)?)', str(row.get('Reason') or ''))
    return number(m.group(1)) if m else None


def group_for(engine, row):
    engine = engine.lower()
    band = str(row.get('Band') or '').strip().upper()
    if engine == 'gs1_over':
        over = number(row.get('MinOverRateFull'))
        delta = number(row.get('DeltaGA'))
        if over is None or delta is None or not band:
            return None
        # Driver labels, defined before the outcomes are examined.
        return f'{band}|over:{"80+" if over >= .8 else "70-80" if over >= .7 else "<70"}'
    if engine in ('v27', 'v28'):
        attack = number(row.get('HomeAttackScore'))
        ga = reason_number(row, 'AwayGA5')
        if attack is None or ga is None or band not in ('ALTA', 'MEDIA'):
            return None
        return f'{band}|awayga:{"3+" if ga >= 3 else "2.2-3" if ga >= 2.2 else "1.7-2.2"}'
    if engine == 'veg90':
        eg = number(row.get('ExpectedGoals'))
        if eg is None or not band or band == 'BASSA':
            return None
        # Keep overlapping experimental media combinations distinct.
        return f'{band}|eg:{"5.5+" if eg >= 5.5 else "5-5.5" if eg >= 5 else "<5"}'
    if engine in ('vg2.2', 'vg2.6'):
        gf = reason_number(row, 'MinGFL5')
        if gf is None or not band:
            return None
        return f'{band}|mingf:{"3+" if gf >= 3 else "2.6-3" if gf > 2.6 else "2.2-2.6" if gf > 2.2 else "<=2.2"}'
    if engine == 'vg3strict':
        venue = reason_number(row, 'MinVenue')
        if band != 'ALTA' or venue is None:
            return None
        return f'{band}|venue:{"9+" if venue >= 9 else "8-9" if venue >= 8 else "7.5-8"}'
    score = number(row.get('Score'))
    if score is None or not 0 <= score <= 100:
        return None
    lower = min(int(score // 5) * 5, 95)
    return f'score:{lower}-{lower+5}'


def read_csv(path):
    if not path.exists():
        return []
    with path.open(encoding='utf-8-sig', newline='') as fh:
        return list(csv.DictReader(fh, delimiter=';'))


def calculate(engine, rows, as_of):
    market = 'BTTS' if engine.startswith('vg') else 'Over25'
    gs1 = engine == 'gs1_over'
    unique, conflicts = {}, set()
    for row in rows:
        d = day(row.get('MatchDate'))
        predicted = day(row.get('PredictionDate'))
        outcome = str(row.get('Outcome' if gs1 else market) or '').strip().upper()
        key = tuple(str(row.get(k) or '').strip() for k in KEY)
        group = group_for(engine, row)
        if (d is None or d >= as_of or predicted is None or predicted > d or
            outcome not in ('OK', 'KO') or not all(key) or not group or
            key[1].startswith('Australia_')):
            continue
        value = (d, group, outcome)
        if key in unique and unique[key] != value:
            conflicts.add(key)
        else:
            unique[key] = value
    values = [v for k, v in unique.items() if k not in conflicts]
    dates = sorted({v[0] for v in values})
    if len(dates) < 2:
        return []
    # Split on calendar days, so matches from one day never appear in both parts.
    cutoff = dates[max(0, math.ceil(len(dates) * .7) - 1)]
    groups = defaultdict(list)
    for d, group, outcome in values:
        groups[group].append((d, outcome))
    out = []
    for group, items in sorted(groups.items()):
        train = [o for d, o in items if d <= cutoff]
        test = [o for d, o in items if d > cutoff]
        tok, vok = train.count('OK'), test.count('OK')
        rate = 100 * vok / len(test) if test else 0
        stable = (len(train) >= MIN_TRAIN and len(test) >= MIN_TEST and
                  abs(100 * tok / len(train) - rate) <= MAX_GAP)
        out.append(dict(zip(FIELDS, (engine, market, group, as_of.isoformat(), cutoff.isoformat(),
                                     tok, len(train), vok, len(test), tok+vok, len(items),
                                     f'{rate:.2f}', 'YES' if stable else 'NO', 'NO'))))
    # Choose the candidate on the training period only. Wilson's lower bound
    # penalises small groups; the later period never chooses the candidate.
    candidates = [r for r in out if r['TrainTotal'] >= MIN_TRAIN]
    if candidates:
        def lower(r):
            n, p, z = r['TrainTotal'], r['TrainOK'] / r['TrainTotal'], 1.96
            return (p + z*z/(2*n) - z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))) / (1 + z*z/n)
        max(candidates, key=lambda r: (lower(r), r['TrainTotal'], r['Group']))['BestTrain'] = 'YES'
    return out


def build(as_of=None):
    as_of = as_of or date.today()
    result = []
    for path in sorted(HISTORY.glob('*/storico_ranking_*.csv')):
        engine = path.parent.name.lower()
        result.extend(calculate(engine, read_csv(path), as_of))
    rows = read_csv(GS1 / 'storico_gs1_over.csv') + read_csv(GS1 / 'storico_gs1_over_near.csv')
    result.extend(calculate('gs1_over', rows, as_of))
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUTPUT.with_suffix('.tmp')
    with tmp.open('w', encoding='utf-8-sig', newline='') as fh:
        writer = csv.DictWriter(fh, fieldnames=FIELDS, delimiter=';')
        writer.writeheader(); writer.writerows(result)
    tmp.replace(OUTPUT)
    return result


def lookup(engine, row, records, prediction_date):
    if str(row.get('LeagueId') or '').startswith('Australia_'):
        return None
    group = group_for(engine, row)
    record = records.get((engine.lower(), group))
    as_of = day(record.get('AsOf')) if record else None
    # A contemporary snapshot cannot be used to colour a historical forecast.
    if not record or record.get('Stable') != 'YES' or not as_of or not prediction_date or as_of > prediction_date:
        return None
    return record


def load_records():
    return {(r['Engine'], r['Group']): r for r in read_csv(OUTPUT)}


if __name__ == '__main__':
    rows = build()
    print(f'[FASCE] {len(rows)} gruppi aggiornati; {sum(r["Stable"] == "YES" for r in rows)} con campione e verifica sufficienti. {OUTPUT}')
