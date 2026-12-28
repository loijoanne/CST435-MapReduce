"""Check that every included JPEG matches the downloaded Imagenette source."""

import csv
import hashlib
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def verify():
    with (ROOT / "image_index.csv").open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    expected = {f"{i:05d}.jpg" for i in range(13394)}
    if {row["file"] for row in rows} != expected or len(rows) != len(expected):
        raise SystemExit("The image index is incomplete or has duplicate entries.")
    actual = {p.name for p in (ROOT / "data").glob("*.jpg")}
    if actual != expected:
        raise SystemExit(
            f"Found {len(expected - actual)} missing and {len(actual - expected)} extra JPEGs."
        )
    errors = []
    splits = Counter()
    for row in rows:
        data = (ROOT / "data" / row["file"]).read_bytes()
        if hashlib.sha256(data).hexdigest() != row["sha256"]:
            errors.append(row["file"])
        splits[row["split"]] += 1
    if errors:
        raise SystemExit(f"Changed or damaged images: {len(errors)}. First files: {errors[:5]}")
    if splits != {"train": 9469, "val": 3925}:
        raise SystemExit("Unexpected split counts in image_index.csv")
    print("PASS. All 13,394 JPEGs match the source checksums.")
    print("Training: 9,469   Validation: 3,925   Categories: 10")


if __name__ == "__main__":
    verify()
