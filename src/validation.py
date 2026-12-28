"""Independent aggregation and coverage checks outside the measured interval."""

import hashlib

from .records import read_csv, write_csv

FIELDS = ["file", "key", "pixels", "gray_sum", "edge_pixels", "output_sha256"]


def validate(items, records, totals, side):
    """Recompute the grouped sums in plain Python and check the exact input set."""
    if sorted((r[0], r[1]) for r in records) != sorted(items):
        raise ValueError("An image is missing, duplicated, or in the wrong category.")
    expected = [[0, 0, 0, 0] for _ in totals]
    for name, key, pixels, gray_sum, edges, digest in records:
        if (
            pixels != side**2
            or not 0 <= gray_sum <= pixels * 255
            or not 0 <= edges <= pixels
            or len(digest) != 64
        ):
            raise ValueError(f"Invalid statistics for {name}")
        row = expected[key]
        row[0] += 1
        row[1] += pixels
        row[2] += gray_sum
        row[3] += edges
    if expected != totals.tolist():
        raise ValueError("MPI sums disagree with independent per-file aggregation.")


def compare_reference(file, records, first):
    """All ranks and repeats must reproduce every one-rank output exactly."""
    actual = [dict(zip(FIELDS, map(str, row))) for row in sorted(records)]
    if first:
        write_csv(file, actual)
    if actual != read_csv(file):
        raise ValueError("File statistics or edge map fingerprints differ from the baseline.")
    return hashlib.sha256(file.read_bytes()).hexdigest()


def summaries(names, totals):
    """Divide once, after MPI has summed pixel counts, to avoid averaging averages."""
    rows = []
    for name, values in zip(names + ["All images"], [*totals, totals.sum(axis=0)]):
        count, pixels, intensity, edges = map(int, values)
        if pixels:
            rows.append(
                {
                    "category": name,
                    "images": count,
                    "pixels": pixels,
                    "gray_sum": intensity,
                    "edge_pixels": edges,
                    "brightness": intensity / pixels,
                    "edge_percent": 100 * edges / pixels,
                }
            )
    return rows
