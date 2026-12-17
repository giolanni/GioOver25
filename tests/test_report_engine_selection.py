"""La scelta dei report deve usare la stessa popolazione della classifica risultati."""
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import patch

from gioover25 import daily_report as dr
from gioover25 import results_report as rr


class RankingSelectionTest(unittest.TestCase):
    def row(self, home, band, score, outcome, day="2026-12-16"):
        return {"LeagueId": "Test", "MatchDate": day, "Home": home, "Away": "Ospite",
                "Band": band, "Score": str(score), "Over25": outcome,
                "HG": "2", "AG": "1"}

    def test_weekly_stats_agree_with_previous_day_results_leaderboard(self):
        rows = [self.row("A", "ALTA", 65, "OK"),
                self.row("B", "ALTA", 80, "KO"),
                self.row("C", "MEDIA", 90, "OK"),
                self.row("D", "ALTA", 90, "OK", "2026-12-17"),
                self.row("E", "ALTA", 90, "OK", "2026-12-09")]
        rows.append(dict(rows[0]))
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "v22def").mkdir()
            with patch.object(dr, "HISTORY_DIR", Path(tmp)), patch.object(dr, "_history", return_value=rows):
                result = dr._weekly_stats("v22def", date(2026, 12, 17))
                ranking = rr.leaderboard(date(2026, 12, 16), "Over25", weekly=True)
        self.assertEqual((result["ok"], result["ko"], result["total"], result["pct"]), (1, 1, 2, 50.0))
        self.assertEqual(ranking, [("v22def", 1, 1, 2, 50.0)])

    def test_deduplication_blocks_disagreeing_outcomes(self):
        a = self.row("A", "ALTA", 80, "OK")
        b = {**a, "Over25": "KO"}
        with patch.object(dr, "_history", return_value=[a, b]):
            with self.assertRaises(ValueError):
                dr._weekly_stats("v22def", date(2026, 12, 17))

    def test_rank_uses_alta_not_high_score_and_consistent_tiebreaker(self):
        histories = {
            "v22def": [self.row(str(i), "ALTA", 65, "OK") for i in range(5)],
            "v25def": [self.row(str(i), "ALTA", 65, "OK") for i in range(5)],
            "v26def": [self.row(str(i), "ALTA", 80, "KO") for i in range(5)]
                      + [self.row("M" + str(i), "MEDIA", 95, "OK") for i in range(20)],
        }
        with patch.object(dr, "_history", side_effect=lambda name: histories[name]), \
             patch.object(dr, "get_available_engines", return_value=list(histories)):
            ranked = dr._rank_engines(list(reversed(histories)), date(2026, 12, 17))
        self.assertEqual([x["engine"] for x in ranked], ["v22def", "v25def", "v26def"])

if __name__ == "__main__":
    unittest.main()
