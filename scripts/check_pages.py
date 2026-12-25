"""Fetch every page in the school list and report which ones can be read."""

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from japply.fetcher import fetch_all, load_targets  # noqa: E402

OUTPUT_DIR = ROOT / "output"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--list",
        type=Path,
        default=ROOT / "data" / "italy_call_pages.json",
        help="school list to check",
    )
    args = parser.parse_args()

    targets = load_targets(args.list)
    print(f"Checking {len(targets)} links, please wait...\n")
    rows = fetch_all(targets)

    print(f"{'RESULT':<9} {'HTTP':<5} {'SIZE':>8}  {'TYPE':<5} SCHOOL")
    for row in rows:
        detail = f"  [{row['detail']}]" if row["detail"] else ""
        print(
            f"{row['result']:<9} {row['status'] or '-':<5} {row['size']:>8}  "
            f"{row['kind']:<5} {row['school']} ({', '.join(row['covers'])}){detail}"
        )

    failed = [row for row in rows if row["result"] != "OK"]
    if failed:
        print("\nLinks to look at:")
        for row in failed:
            print(f"- {row['result']} [{row['detail']}]: {row['url']}")
            if row.get("error"):
                print(f"    {row['error'][-200:]}")

    counts = Counter(row["result"] for row in rows)
    print("\n" + ", ".join(f"{name}: {count}" for name, count in counts.most_common()))

    OUTPUT_DIR.mkdir(exist_ok=True)
    report = OUTPUT_DIR / "check_pages.json"
    report.write_text(json.dumps(rows, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Full results: {report}")

    # Short lines at the very end, so all failures fit in one photo of the screen.
    for row in failed:
        print(f"{row['result']} [{row['detail'][:24]}] {row['school'][:45]}")


if __name__ == "__main__":
    main()
