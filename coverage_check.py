"""Check two image sources before binary evaluation. Read-only, aggregate output."""

import argparse
import json
from collections import Counter
from pathlib import Path
from zipfile import BadZipFile

from inventory import inventory

EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}


def assess(positive, negative):
    counts = {"positive": positive, "negative": negative}
    if any(type(n) is not int or n < 0 for n in counts.values()):
        raise ValueError("Invalid file count")
    return {
        "counts": counts,
        "total": positive + negative,
        "missing_classes": [k for k, n in counts.items() if n == 0],
        "both_classes_present": bool(positive and negative),
    }


def recorded():
    record = json.loads(Path(__file__).with_name("polyp_counts.json").read_text())
    return {
        "source": "saved notebook copy counts",
        "positive_download_http_status": record["positive_download_http_status"],
        "printed_success": record["printed_success"],
        **assess(**record["copied_files"]),
    }


def summarize(index):
    summary, (_, files) = index
    names = Counter()
    empty = 0
    for parts, size in files.items():
        name = parts[-1]
        if Path(name).suffix.lower() not in EXTENSIONS:
            continue
        if not size:
            empty += 1
        else:
            names[name.casefold()] += 1
    return {
        "nonempty_candidates": sum(names.values()),
        "zero_byte_candidates": empty,
        "repeated_basename_groups": sum(n > 1 for n in names.values()),
        "skipped_special_entries": summary["skipped"],
    }


def check(positive, negative):
    paths = [Path(positive), Path(negative)]
    resolved = [p.resolve(strict=True) for p in paths]
    if paths[0].samefile(paths[1]) or any(
        a in b.parents for a, b in (resolved, resolved[::-1])
    ):
        raise ValueError("Choose separate sources")
    pos, neg = (summarize(inventory(path)) for path in paths)
    return {
        "source": "local file metadata",
        **assess(pos["nonempty_candidates"], neg["nonempty_candidates"]),
        "details": {"positive": pos, "negative": neg},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--recorded", action="store_true")
    parser.add_argument("--positive", type=Path)
    parser.add_argument("--negative", type=Path)
    args = parser.parse_args()
    if args.recorded:
        if args.positive or args.negative:
            parser.error("Choose recorded counts or a pair of sources")
        report = recorded()
    else:
        if not args.positive or not args.negative:
            parser.error("Specify both image sources or use --recorded")
        try:
            report = check(args.positive, args.negative)
        except (ValueError, OSError, RuntimeError, BadZipFile, NotImplementedError):
            print(
                json.dumps(
                    {"error": "Check source availability, layout and separation"}
                )
            )
            return 2
    print(json.dumps(report, indent=2))
    return 0 if report["both_classes_present"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
