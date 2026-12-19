import unittest
from unittest.mock import patch
from tools import run_scheduled_pipeline as pipeline

class TestScheduledEmpty(unittest.TestCase):
    def test_empty_results_still_updates_gs1_report(self):
        calls=[]
        with patch.object(pipeline,'run',side_effect=lambda *args:calls.append(args)), patch.object(pipeline,'has_result_rows',return_value=False):
            pipeline.acquire_results('--date','2026-12-15')
        self.assertEqual(calls,[('getresults.py','--date','2026-12-15'),('-m','gioover25.results_report','--date','2026-12-15')])

if __name__=='__main__':unittest.main()
