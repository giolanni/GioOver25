import unittest

from gioover25_gui import Dashboard


class V27GuiOrderingTests(unittest.TestCase):
    def test_v27_order_prioritizes_band_then_descending_score(self):
        rows = [
            {"Home": "media90", "Band": "MEDIA", "Score": "90"},
            {"Home": "alta70", "Band": "ALTA", "Score": "70"},
            {"Home": "alta80", "Band": "ALTA", "Score": "80"},
            {"Home": "imm", "Band": "IMM-ALTA-8", "Score": "75"},
            {"Home": "media_invalid", "Band": "MEDIA", "Score": "?"},
            {"Home": "media89", "Band": "MEDIA", "Score": "89,5"},
        ]
        ordered = Dashboard.ordered_ranking_rows(rows, "V27")
        self.assertEqual([r["Home"] for r in ordered],
                         ["alta80", "imm", "alta70", "media90", "media89", "media_invalid"])

    def test_other_engines_keep_descending_score_order(self):
        rows = [{"Home": "media", "Band": "MEDIA", "Score": "90"},
                {"Home": "alta", "Band": "ALTA", "Score": "70"}]
        ordered = Dashboard.ordered_ranking_rows(rows, "v28")
        self.assertEqual([r["Home"] for r in ordered], ["media", "alta"])


if __name__ == "__main__":
    unittest.main()
