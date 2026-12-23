"""Local play-session bookkeeping. Uses the standard library and never invokes Git or Nova."""
import argparse
import csv
import hashlib
import json
import platform
import random
import re
import secrets
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "output/play-with-bricks"


def positive(text):
    value = int(text)
    if value <= 0:
        raise argparse.ArgumentTypeError("Use a positive integer.")
    return value


def next_number():
    """Account for published sessions even in a clone with an empty output tree."""
    with (ROOT / "knowledge/evidence.csv").open(encoding="utf-8", newline="") as stream:
        used = {int(row["case"].split("/")[0][1:]) for row in csv.DictReader(stream)}
    history = (ROOT / "knowledge/CHANGELOG.md").read_text(encoding="utf-8")
    used.update(map(int, re.findall(r"^## Session (\d+)\b", history, re.M)))
    for base in (OUTPUT, OUTPUT / "archives"):
        for path in base.glob("session-*"):
            match = re.match(r"session-(\d+)", path.name)
            if match:
                used.add(int(match[1]))
    return max(used, default=0) + 1


def save(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def start(args):
    folder = OUTPUT / f"session-{next_number():02d}"
    folder.mkdir(parents=True, exist_ok=False)
    for name in ("models", "images", "evidence", "draws"):
        (folder / name).mkdir()
    save(folder / "session.json", dict(started=datetime.now(timezone.utc).isoformat(),
                                      count=args.count, minutes=args.minutes))
    print(folder.relative_to(ROOT))


def sample(seed, size):
    library = ROOT / "data/ldraw/parts"
    uri = (ROOT / "data/ldraw-info.db").as_uri() + "?mode=ro&immutable=1"
    db = sqlite3.connect(uri, uri=True)
    try:
        rows = db.execute("SELECT part, description FROM parts_descriptions ORDER BY part")
        pool = [(p, d) for p, d in rows if re.fullmatch(r"[0-9]+[a-z]?\.dat", p)
                and d and d[0].isalpha() and not re.search("sticker|pattern|assembly", d, re.I)
                and (library / p).is_file()]
    finally:
        db.close()
    if len(pool) < size:
        raise SystemExit("Insufficient installed parts. Check setup and the local library.")
    return dict(seed=seed, size=size, python=platform.python_version(),
                method="Random(seed).sample(pool, size) without replacement. See session.py sample().",
                population=len(pool), pool_sha256=hashlib.sha256(json.dumps(pool).encode()).hexdigest(),
                parts=dict(random.Random(seed).sample(pool, size)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="action", required=True)
    new = commands.add_parser("start", help="Reserve a new directory and print its relative path")
    limit = new.add_mutually_exclusive_group()
    limit.add_argument("--count", type=positive)
    limit.add_argument("--minutes", type=positive)
    status = commands.add_parser("status", help="Report elapsed wall time and draw quota")
    status.add_argument("folder", type=Path)
    status.add_argument("--completed", type=int, default=0)
    draw = commands.add_parser("draw", help="Save a new independent assortment before an experiment")
    draw.add_argument("folder", type=Path)
    draw.add_argument("experiment", type=positive)
    draw.add_argument("--size", choices=range(3, 9), default=6, type=int)
    args = parser.parse_args()
    if args.action == "start":
        start(args)
        return
    folder = args.folder.resolve()
    if folder.parent != OUTPUT.resolve() or not re.fullmatch(r"session-\d+", folder.name):
        parser.error("Use the directory printed by start.")
    info = json.loads((folder / "session.json").read_text(encoding="utf-8"))
    draws = folder / "draws"
    if args.action == "draw":
        result = sample(secrets.randbits(64), args.size)
        result["experiment"] = args.experiment
        save(draws / f"{args.experiment:02d}.json", result)
        print(json.dumps(result, indent=2))
        return
    if args.completed < 0:
        parser.error("Completed experiment count cannot be negative.")
    elapsed = (datetime.now(timezone.utc) - datetime.fromisoformat(info["started"])).total_seconds()
    print(f"Elapsed {elapsed / 60:.2f} minutes")
    if info["minutes"]:
        print(f"Remaining {info['minutes'] - elapsed / 60:.2f} minutes including reporting")
    count = max(args.completed, info["count"] or 0)
    required = (count + 19) // 20
    print(f"Draw files {len(list(draws.glob('*.json')))}, minimum random starts for {count} experiments {required}")
    print("Verify actual random starts in the journal. A file alone is insufficient.")


if __name__ == "__main__":
    main()
