"""
archive_excluded_symbols.py -- reduce the corpus to the 250-symbol universe.

Moves every non-selected CSV out of the active corpus into a dated sibling
directory. Nothing is deleted, so the operation is a rename on the same volume
and can be reversed by moving the files back.

Usage:
    python archive_excluded_symbols.py --dry-run
    python archive_excluded_symbols.py --apply
"""
import argparse
import csv
import os
import shutil

CORPUS = r"D:\0dot1_Aug_2016_master\data\mstock_mtf_daily_data"
KEEP_LIST = r"E:\github\ohlcv\data_list\backtest_universe_250.csv"
SCORECARD = r"E:\github\ohlcv\data\backtest_safety_scorecard.csv"
ARCHIVE = r"D:\0dot1_Aug_2016_master\data\mstock_mtf_daily_data_excluded_20261003"

MIN_RECORDS = 1500
MIN_CLEAN = 0.97
MAX_GAP = 10


def load_scores():
    scores = {}
    if not os.path.isfile(SCORECARD):
        return scores
    with open(SCORECARD, newline="", encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            scores[row["Symbol"]] = row
    return scores


def reason(symbol, scores):
    """Why this symbol is not in the 250. First failing gate wins."""
    row = scores.get(symbol)
    if row is None:
        return "not_in_scorecard"
    if int(row["Jumps"]) > 0:
        return "price_break"
    if int(row["NullClose"]) > 0:
        return "null_close"
    if int(row["Records"]) < MIN_RECORDS:
        return "short_history"
    if float(row["CleanFraction"]) < MIN_CLEAN:
        return "stale_or_zero_volume"
    if int(row["MaxGapDays"]) > MAX_GAP:
        return "calendar_gap"
    if row.get("Class") == "ETF":
        return "etf_class"
    return "outside_top250"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true",
                        help="perform the move; without it nothing changes")
    parser.add_argument("--archive", default=ARCHIVE)
    args = parser.parse_args()

    with open(KEEP_LIST, newline="", encoding="utf-8") as fh:
        keep = {row["Symbol"].strip() for row in csv.DictReader(fh)}
    scores = load_scores()

    present = sorted(f for f in os.listdir(CORPUS) if f.lower().endswith(".csv"))
    move = [f for f in present if f[:-4] not in keep]
    stay = [f for f in present if f[:-4] in keep]

    print("=" * 70)
    print("corpus        : %s" % CORPUS)
    print("keep list     : %d symbols" % len(keep))
    print("csv present   : %d" % len(present))
    print("staying       : %d" % len(stay))
    print("moving out    : %d" % len(move))
    print("archive target: %s" % args.archive)

    missing = sorted(keep - {f[:-4] for f in present})
    if missing:
        print("\nABORT: keep list references %d absent files: %s"
              % (len(missing), missing[:10]))
        return 1

    tally = {}
    for name in move:
        r = reason(name[:-4], scores)
        tally[r] = tally.get(r, 0) + 1
    print("\nreasons for removal:")
    for r, c in sorted(tally.items(), key=lambda kv: -kv[1]):
        print("  %-22s %4d" % (r, c))

    if not args.apply:
        print("\nDRY RUN. re-run with --apply to move the files.")
        return 0

    os.makedirs(args.archive, exist_ok=True)

    manifest_path = os.path.join(args.archive, "_excluded_manifest.csv")
    with open(manifest_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(["Symbol", "Reason", "Records", "CleanFraction",
                         "Jumps", "NullClose", "MaxGapDays", "Class",
                         "OriginalPath", "ArchivedPath"])
        for name in move:
            symbol = name[:-4]
            row = scores.get(symbol, {})
            src = os.path.join(CORPUS, name)
            dst = os.path.join(args.archive, name)
            writer.writerow([
                symbol, reason(symbol, scores),
                row.get("Records", ""), row.get("CleanFraction", ""),
                row.get("Jumps", ""), row.get("NullClose", ""),
                row.get("MaxGapDays", ""), row.get("Class", ""),
                src, dst,
            ])

    moved = 0
    failed = []
    for name in move:
        src = os.path.join(CORPUS, name)
        dst = os.path.join(args.archive, name)
        try:
            shutil.move(src, dst)
            moved += 1
        except Exception as error:
            failed.append((name, str(error)))

    after = [f for f in os.listdir(CORPUS) if f.lower().endswith(".csv")]
    after_set = {f[:-4] for f in after}

    print()
    print("=" * 70)
    print("RESULT")
    print("=" * 70)
    print("moved        : %d" % moved)
    print("failed       : %d %s" % (len(failed), failed[:5]))
    print("corpus now   : %d csv" % len(after))
    print("archive now  : %d csv" % len([f for f in os.listdir(args.archive)
                                        if f.lower().endswith('.csv')]))
    print("keep satisfied: %s" % (keep == after_set))
    if keep - after_set:
        print("  MISSING: %s" % sorted(keep - after_set)[:10])
    if after_set - keep:
        print("  EXTRA  : %s" % sorted(after_set - keep)[:10])
    print("manifest     : %s" % manifest_path)
    print()
    print("revert with:")
    print('  python -c "import glob,shutil,os;'
          ' [shutil.move(p, os.path.join(r\'%s\', os.path.basename(p)))'
          ' for p in glob.glob(r\'%s\\*.csv\')]"' % (CORPUS, args.archive))
    return 0 if not failed else 1


if __name__ == "__main__":
    raise SystemExit(main())