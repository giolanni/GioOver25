import unittest
from datetime import date
from types import SimpleNamespace
from gioover25.engines import veg90
from gioover25.veg90_monitor import memberships, band_stats, select_band, windows


class VEG90MediaTest(unittest.TestCase):
    def score(self, eg, ga, over):
        team = SimpleNamespace(last5=SimpleNamespace(over25_rate=over))
        return veg90.calculate_score(SimpleNamespace(home=team, away=team), None,
                                     expected_goals=eg, home_ga_last5=ga, away_ga_last5=ga)

    def test_thresholds(self):
        for eg, ga, over, labels in [
            (5, 1.2, .8, ("ALTA",)),
            (4.75, 1.2, .8, ("MEDIA A (SCELTA)", "MEDIA B")),
            (4.5, 1.2, .8, ("MEDIA B",)),
            (5, 1, .8, ("MEDIA C",)),
            (5, 1.2, .6, ("MEDIA D (INSTABILE)",)),
            (4.49, 1.2, .8, ()), (5, .99, .8, ()),
            (5, 1.2, .59, ()), (None, 1.2, .8, ()),
        ]:
            with self.subTest(eg=eg,ga=ga,over=over):
                result = self.score(eg,ga,over)
                self.assertEqual(memberships(result.band), labels)
                self.assertEqual(result.band in veg90.SELECTION_BANDS, bool(labels))
                self.assertEqual(result.score, 90 if labels == ("ALTA",) else 70 if labels else 0)

    def test_old_alta_unchanged(self):
        for eg in (4.49,4.5,4.75,4.99,5,5.1):
            for ga in (.8,1,1.19,1.2,1.6):
                for over in (.4,.6,.79,.8,1):
                    self.assertEqual(self.score(eg,ga,over).band=="ALTA",
                                     eg>=5 and ga>=1.2 and over>=.8)

    def test_dedup_and_independent_stats(self):
        def row(home, band, hg, ag, outcome, prediction="2026-12-19"):
            return dict(MatchDate="2026-12-19",PredictionDate=prediction,LeagueId="Test",
                        Home=home,Away="Away",Band=band,HG=hg,AG=ag,Over25=outcome)
        ab=select_band(4.75,1.2,.8)
        rows=[row("One",ab,"2","1","OK"),row("One",ab,"2","1","OK"),
              row("Two","MEDIA B","2","0","KO"),row("Three","ALTA","4","0","OK"),
              row("Four",ab,"","",""),row("Future",ab,"5","0","OK","2026-12-20")]
        stats=band_stats(rows)
        self.assertEqual(stats["COMPLESSIVO"]["selected"],4)
        self.assertEqual(stats["COMPLESSIVO"]["Over25"]["total"],3)
        self.assertEqual(stats["MEDIA A (SCELTA)"]["Over25"]["ok"],1)
        self.assertEqual(stats["MEDIA B"]["Over25"]["ko"],1)
        self.assertEqual(stats["MEDIA B"]["Over15"]["ok"],2)
        self.assertEqual(stats["MEDIA B"]["BTTS"]["ok"],1)
        self.assertEqual(stats["MEDIA A (SCELTA)"]["Over25"]["perfect"],0)
        self.assertEqual(stats["ALTA"]["Over25"]["perfect"],1)
        self.assertEqual(windows(rows,date(2026,12,19))["7 gg"]["COMPLESSIVO"]["selected"],0)


if __name__ == "__main__":
    unittest.main()
