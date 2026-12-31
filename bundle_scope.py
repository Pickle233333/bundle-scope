"""Account for every byte of growth in a ZIP-based release artifact."""
import argparse
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path


def inventory(path):
    """Read the central directory only. Never extract or execute a bundle."""
    entries = {}
    with zipfile.ZipFile(path) as archive:
        for item in archive.infolist():
            if item.is_dir():
                continue
            if item.filename in entries:
                raise ValueError(f"duplicate member: {item.filename!r}")
            entries[item.filename] = (item.compress_size, item.file_size, item.CRC)
    overhead = path.stat().st_size - sum(row[0] for row in entries.values())
    if overhead < 0:
        raise ValueError("impossible compressed size")
    return entries, overhead


def kind(name):
    ext = Path(name).suffix.lower()
    for group, types in {
        "audio": {".aac", ".wav", ".m4a", ".mp3", ".ogg"},
        "images": {".car", ".jpg", ".png", ".webp", ".svg"},
        "data": {".json", ".sqlite", ".db", ".csv", ".xml"},
        "code": {".so", ".dex", ".dylib", ".js", ".wasm"},
        "fonts": {".ttf", ".otf", ".woff2"},
    }.items():
        if ext in types:
            return group
    return "other"


def compare(before, after):
    old, start = inventory(before)
    new, end = inventory(after)
    groups = Counter()
    changes = []
    for name in sorted(old.keys() | new.keys()):
        a, b = old.get(name), new.get(name)
        if a == b:
            continue
        status = ("added" if a is None else "removed" if b is None
                  else "repacked" if a[1:] == b[1:] else "changed")
        previous, current = a or (0, 0, 0), b or (0, 0, 0)
        delta = current[0] - previous[0]
        groups[kind(name)] += delta
        changes.append(dict(path=name, status=status, packed=delta,
                            raw=current[1] - previous[1]))
    groups["container"] = end - start
    growth = after.stat().st_size - before.stat().st_size
    if sum(groups.values()) != growth:
        raise ValueError("input changed while reading")
    changes.sort(key=lambda row: -abs(row["packed"]))
    return dict(schema=1, before=before.stat().st_size, after=after.stat().st_size,
                growth=growth, groups=dict(sorted(groups.items())), changes=changes)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("before", type=Path)
    parser.add_argument("after", type=Path)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--max-growth", type=int, metavar="BYTES")
    parser.add_argument("--max-size", type=int, metavar="BYTES")
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args(argv)
    if args.top < 0 or (args.max_size is not None and args.max_size < 0):
        parser.error("top and size must be nonnegative")
    try:
        report = compare(args.before, args.after)
    except (ValueError, OSError, zipfile.BadZipFile, NotImplementedError) as exc:
        print(f"Cannot compare: {exc!r}", file=sys.stderr)
        return 2
    over = []
    for field, limit in (("growth", args.max_growth), ("after", args.max_size)):
        if limit is not None and report[field] > limit:
            over.append(dict(metric=field, limit=limit, actual=report[field]))
    report["violations"] = over
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print("OVER BUDGET" if over else "OK",
              f"{report['before']:,} -> {report['after']:,} bytes ({report['growth']:+,})")
        for key, size in report["groups"].items():
            print(f"{key:<12} {size:+13,}")
        for row in report["changes"][:args.top]:
            print(f"{row['packed']:+13,}  {row['status']:10} {ascii(row['path'])}")
        for item in over:
            print(f"{item['metric']} exceeds {item['limit']} by {item['actual']-item['limit']} bytes")
    return int(bool(over))


if __name__ == "__main__":
    sys.exit(main())
