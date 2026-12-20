"""Independent VEG90 band monitoring: python -m analysis.veg90_statistics."""
import argparse
import csv
from datetime import date, timedelta
from pathlib import Path
from gioover25.veg90_monitor import windows

DEFAULT_HISTORY = Path("data/storico/ranking/veg90/storico_ranking_veg90.csv")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--history", type=Path, default=DEFAULT_HISTORY)
    parser.add_argument("--as-of", type=date.fromisoformat, default=date.today(),
                        help="Last included MatchDate, YYYY-MM-DD")
    args = parser.parse_args()
    with args.history.open(encoding="utf-8-sig", newline="") as stream:
        rows = list(csv.DictReader(stream, delimiter=";"))
    for period, groups in windows(rows, args.as_of + timedelta(days=1)).items():
        print(f"\n{period} (fino al {args.as_of})")
        for label, group in groups.items():
            print(f"{label}: selezioni={group['selected']}, attesa={group['pending']}")
            for market in ("Over25", "Over15", "BTTS"):
                stat = group[market]
                pct = f"{stat['pct']:.2f}%" if stat["pct"] is not None else "N/D"
                print(f"  {market}: OK={stat['ok']} KO={stat['ko']} "
                      f"Tot={stat['total']} %={pct} "
                      f"giorni perfetti={stat['perfect']}/{stat['days']}")


if __name__ == "__main__":
    main()
