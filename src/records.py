"""Shared experiment settings and small, human-readable output tables."""

import csv
import json
import random
from pathlib import Path

SEED = 435
COUNTS = (1, 2, 4)
DEMO = (8, 100)
BENCHMARK = (100, 1000, 5000, 10000)


def read_csv(path):
    with Path(path).open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def write_csv(path, records):
    if not records:
        raise ValueError(f"No rows for {path}")
    with Path(path).open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)


def save_json(path, data):
    Path(path).write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def catalogue(index="image_index.csv"):
    """A common category order turns a category ID into an MPI buffer row."""
    records = read_csv(index)
    names = {row["class_id"]: row["category"] for row in records}
    keys = sorted(names)
    if len(keys) != 10 or len({r["file"] for r in records}) != 13394:
        raise ValueError("Expected the full Imagenette 320 file index.")
    lookup = {key: i for i, key in enumerate(keys)}
    items = sorted((r["file"], lookup[r["class_id"]]) for r in records)
    random.Random(SEED).shuffle(items)
    return [names[k] for k in keys], items


def split(items, workers):
    """Round robin. No image is discarded when the size is not divisible by workers."""
    return [items[i::workers] for i in range(workers)]
