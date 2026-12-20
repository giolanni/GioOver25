import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from analysis import vg3_btts as lab
from gioover25.engines import vg3


class InvalidArchiveTests(unittest.TestCase):
    def test_bad_header_is_reported_and_league_is_not_trusted(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'risultati').mkdir()
            (root / 'risultati' / 'Italy_Broken.csv').write_text(
                'Date;Home;Away;HG;AG\n2026-01-01;A;B;1;1\n', encoding='utf-8')
            (root / 'risultati' / 'Italy_Valid.csv').write_text(
                'MatchDate;Home;Away;HG;AG\n2026-01-01;A;B;1;1\n', encoding='utf-8')
            log = io.StringIO()
            with patch.object(lab, 'ROOT', root), contextlib.redirect_stdout(log):
                finals, _, audit = lab.archive()
            self.assertEqual(len(finals), 1)
            self.assertEqual(audit['invalid_results_leagues'], {'Italy_Broken'})
            self.assertIn('Italy_Broken.csv', log.getvalue())
            self.assertIn('MatchDate', log.getvalue())

    def test_vg3_and_strict_cannot_use_unreadable_league(self):
        rows = [dict(MatchDate='2026-02-01', LeagueId='Italy_Broken', Home='A', Away='B')]
        key = lab.key(rows[0], 'Italy_Broken')
        with patch.object(lab, 'archive', return_value=({}, {}, {'invalid_results_leagues': {'Italy_Broken'}})), \
             patch.object(lab, 'replay', return_value=[(key, [0.8] * 5)]):
            result = vg3.rank_day_inputs(rows, '2026-02-01')
        self.assertEqual(result[0]['Band'], 'NESSUN-SEGNALE')
        self.assertEqual(result[0]['Score'], '')
        self.assertIn('non leggibile', result[0]['Reason'])

    def test_void_log_is_not_a_match_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); (root / 'gs1_over').mkdir()
            (root / 'gs1_over' / 'liquidazioni_void.csv').write_text(
                'MatchDate;LeagueId;Home;Away;DeadlineUTC\n2026-01-01;Italy_A;A;B;2026-01-04\n', encoding='utf-8')
            log = io.StringIO()
            with patch.object(lab, 'ROOT', root), contextlib.redirect_stdout(log):
                _, _, audit = lab.archive()
            self.assertNotIn('invalid_schema_files', audit)
            self.assertNotIn('WARN', log.getvalue())

if __name__ == '__main__': unittest.main()
