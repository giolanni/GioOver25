from gioover25.daily_report import _v27_sort_key


def test_v27_sort_groups_bands_then_away_goals_and_home_attack():
    rows = [
        {"Home": "media", "Band": "MEDIA", "Reason": "AwayGA5=5.000", "HomeAttackScore": "15"},
        {"Home": "alta_low", "Band": "ALTA", "Reason": "AwayGA5=2.200", "HomeAttackScore": "15"},
        {"Home": "alta_high_attack", "Band": "ALTA", "Reason": "AwayGA5=2.600", "HomeAttackScore": "14"},
        {"Home": "alta_low_attack", "Band": "IMM-ALTA-8", "Reason": "AwayGA5=2.600", "HomeAttackScore": "13"},
        {"Home": "missing", "Band": "ALTA", "Reason": "dato mancante", "HomeAttackScore": "30"},
    ]
    assert [r["Home"] for r in sorted(rows, key=_v27_sort_key)] == [
        "alta_high_attack", "alta_low_attack", "alta_low", "missing", "media",
    ]
