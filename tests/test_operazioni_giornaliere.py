import csv
import subprocess
from datetime import date

import pytest
from tools import operazioni_giornaliere as op


DAY = date(2026, 12, 15)


def test_scelta_date():
    assert op.target_date('risultati', [], today=DAY).isoformat() == '2026-12-14'
    assert op.target_date('risultati', ['--today'], today=DAY) == DAY
    assert op.target_date('risultati', ['--date', '2026-12-01'], today=DAY) == date(2026, 12, 1)
    assert op.target_date('pronostici', [], today=DAY) == DAY
    assert op.target_date('pronostici', ['--tomorrow'], today=DAY) == date(2026, 12, 16)
    assert op.target_date('pronostici', ['--aftertomorrow'], today=DAY) == date(2026, 12, 17)
    assert op.target_date('pronostici', ['--date', '2026-12-17'], today=DAY) == date(2026, 12, 17)
    with pytest.raises(SystemExit):
        op.target_date('pronostici', ['--date', '2026-12-18'], today=DAY)
    with pytest.raises(SystemExit):
        op.target_date('risultati', ['--date', '2026-12-16'], today=DAY)


def write_rows(path, dates):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('w', encoding='utf-8', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=['MatchDate'], delimiter=';')
        writer.writeheader()
        writer.writerows({'MatchDate': d} for d in dates)


def test_pipeline_risultati_e_pronostici(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(op, 'ROOT', tmp_path)
    monkeypatch.setattr(op, 'run', lambda *args: calls.append(args))
    write_rows(tmp_path / 'data/input_risultati/risultati.csv', ['2026-12-15'])
    op.results(DAY)
    assert calls == [('getresults.py', '--date', '2026-12-15'), ('-m', 'gioover25.append_results', 'data/input_risultati/risultati.csv')]
    calls.clear()
    write_rows(tmp_path / 'data/input_partite/partite.csv', ['2026-12-15'])
    op.predictions(DAY)
    assert calls == [('getmatches.py', '--date', '2026-12-15', '--require-matches'), ('-m', 'gioover25.rank_matches_v2', 'data/input_partite/partite.csv', '--engine', 'all')]


def test_input_vuoto_errato_o_download_fallito(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(op, 'ROOT', tmp_path)
    monkeypatch.setattr(op, 'run', lambda *args: calls.append(args))
    write_rows(tmp_path / 'data/input_risultati/risultati.csv', [])
    op.results(DAY)
    assert calls == [('getresults.py', '--date', '2026-12-15'), ('-m', 'gioover25.results_report', '--date', '2026-12-15')]
    calls.clear()
    write_rows(tmp_path / 'data/input_partite/partite.csv', ['2026-12-14'])
    with pytest.raises(RuntimeError):
        op.predictions(DAY)
    assert len(calls) == 1
    def fail(*args):
        raise subprocess.CalledProcessError(1, args)
    monkeypatch.setattr(op, 'run', fail)
    with pytest.raises(subprocess.CalledProcessError):
        op.predictions(DAY)


def test_getmatches_vuoto_non_riutilizza_input(tmp_path, monkeypatch):
    import getmatches
    import sys
    old = tmp_path / 'data/input_partite/partite.csv'
    old.parent.mkdir(parents=True)
    old.write_text('file precedente', encoding='utf-8')
    monkeypatch.setattr(getmatches, 'ROOT', tmp_path)
    monkeypatch.setattr(getmatches, 'load_registry', lambda *_: {})
    monkeypatch.setattr(getmatches, 'diretta_matches', lambda *args: [])
    monkeypatch.setattr(getmatches, 'sofascore_matches', lambda *args: [])
    monkeypatch.setattr(getmatches, 'merge_matches', lambda *args: [])
    monkeypatch.setattr(sys, 'argv', ['getmatches.py', '--date', '2026-12-15', '--require-matches'])
    with pytest.raises(SystemExit):
        getmatches.main()
    assert old.read_text(encoding='utf-8') == 'file precedente'
