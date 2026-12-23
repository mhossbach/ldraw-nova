"""Check portable guide links and evidence without running any Nova commands."""
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise SystemExit(message)


def links():
    count = 0
    repo = ROOT.parent
    pages = [repo / "AGENTS.md", repo / "README.md", repo / "docs/play-with-bricks/README.md"]
    for page in [*pages, *ROOT.rglob("*.md")]:
        for target in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8")):
            if target.startswith(("https://", "http://")):
                continue
            name, _, anchor = target.partition("#")
            path = (page.parent / name).resolve() if name else page
            require(not Path(name).is_absolute() and path.is_relative_to(ROOT.parent)
                    and path.is_file(), f"{page.name} has a broken link to {target}")
            if anchor:
                headings = re.findall(r"^#+ (.+)$", path.read_text(encoding="utf-8"), re.M)
                anchors = {re.sub(r"[^\w\s-]", "", h.lower()).replace(" ", "-") for h in headings}
                require(anchor in anchors, f"{page.name} has a missing heading in {target}")
            count += 1
    return count


def main():
    with (ROOT / "evidence.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    cases = {r["case"]: r for r in rows}
    require(rows and len(cases) == len(rows), "Empty ledger or duplicate case")
    files = set()
    for key, row in cases.items():
        require(re.fullmatch(r"s\d+/[\w.-]+", key) and row["fixture"] == f"examples/{key}.mpd",
                f"Unexpected fixture path for {key}")
        path = ROOT / row["fixture"]
        require(path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == row["sha256"],
                f"Missing or changed MPD for {key}")
        files.add(path)
    require(files == set((ROOT / "examples").rglob("*.mpd")), "MPD absent from ledger")
    for file in ("contacts.json", "session03.json"):
        records = json.loads((ROOT / "validation" / "records" / file).read_text(encoding="utf-8"))
        for key, record in records.items():
            row = cases[key]
            require(record["source_sha256"] == row["sha256"]
                    and len(record["nova_contacts"]) == int(row["confirmed"]) + int(row["potential"])
                    and len(record["interference_pairs"]) == int(row["pairs"])
                    and str(record["hold"]["holds"]) == row["held"], f"Excerpt mismatch for {key}")
    print(f"Checked {len(files)} MPDs, evidence excerpts and {links()} local links.")


if __name__ == "__main__":
    main()
