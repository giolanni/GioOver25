import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch
from gioover25 import daily_report as dr
from gioover25 import results_report as rr

class ReportPredictionConsistency(unittest.TestCase):
    day = date(2026, 12, 19)

    def row(self, band='ALTA', home='A', score='80', **extra):
        return {'PredictionDate':'2026-12-19', 'MatchDate':'2026-12-19', 'LeagueId':'Italy_A',
                'Home':home, 'Away':'B', 'Band':band, 'Score':score, **extra}

    def test_selection_only_engines_ignore_old_unselected_history(self):
        for engine in ('v30','v28','vg2.2','vg2.6','vg3strict','v27'):
            with self.subTest(engine=engine):
                self.assertFalse(rr._selected_forecast_row(engine, self.row('BASSA')))
                self.assertTrue(rr._selected_forecast_row(engine, self.row('ALTA')))
                self.assertTrue(rr._selected_forecast_row(engine, self.row('IMM-ALTA-7')))
        self.assertTrue(rr._selected_forecast_row('v27', self.row('MEDIA')))
        self.assertFalse(rr._selected_forecast_row('v30', self.row('MEDIA')))
        self.assertTrue(rr._selected_forecast_row('veg90', self.row('MEDIA A (SCELTA) | MEDIA B')))
        self.assertFalse(rr._selected_forecast_row('veg90', self.row('BASSA')))

    def test_snapshot_matches_pdf_and_preserves_original_score_band(self):
        with tempfile.TemporaryDirectory() as tmp:
            actual=[self.row('BASSA',score='29.46',HG='1',AG='3',Over25='OK',BTTS='OK')]
            shown=[self.row('ALTA',score='75.00')]
            with patch.object(dr,'REPORT_PREDICTIONS_DIR',Path(tmp)), patch.object(dr,'_history',return_value=actual):
                dr._save_report_predictions({self.day},{'v30':shown,'vg2.2':[]})
                result=rr._report_engine_rows('v30',self.day)
                self.assertEqual(len(result),1)
                self.assertEqual((result[0]['Band'],result[0]['Score'],result[0]['Over25']),('ALTA','75.00','OK'))
                self.assertEqual(rr._report_engine_rows('vg2.2',self.day),[])
                self.assertEqual(rr._report_engine_rows('vg2.6',self.day),[])

    def test_legacy_history_never_promotes_bassa_for_special_engines(self):
        with tempfile.TemporaryDirectory() as tmp:
            rows=[self.row('BASSA',home='Velez',score='29.46',BTTS='OK'),self.row('ALTA',home='Selected',BTTS='KO')]
            with patch.object(dr,'REPORT_PREDICTIONS_DIR',Path(tmp)), patch.object(dr,'_history',return_value=rows):
                for engine in ('v30','vg2.2','vg2.6'):
                    self.assertEqual([x['Home'] for x in rr._report_engine_rows(engine,self.day)],['Selected'])
                # Non-selection engines retain their normal score-filter behavior.
                self.assertEqual([x['Home'] for x in rr._report_engine_rows('v20',self.day,70)],['Selected'])

if __name__ == '__main__': unittest.main()
