"""Reject inconsistent runs before computing performance metrics."""

import json
from collections import defaultdict
from hashlib import sha256
from math import isclose, isfinite
from statistics import median

from .records import COUNTS, read_csv, write_csv


def require(ok, detail):
    if not ok:
        raise ValueError(f"Invalid evidence: {detail}")


def metric_row(n, p, times, baseline):
    """Strong scaling for one fixed input batch, always relative to one worker."""
    require(all(isfinite(t) and t > 0 for t in times), "invalid time")
    seconds = median(times)
    speedup = baseline / seconds
    return {
        "images": n,
        "workers": p,
        "trials": len(times),
        "median_s": seconds,
        "min_s": min(times),
        "max_s": max(times),
        "speedup": speedup,
        "efficiency_pct": 100 * speedup / p,
        "images_per_s": n / seconds,
    }


def validate_parts(rows, groups, n, p):
    """Sum the trial-one rank contributions separately, by category."""
    columns = ("assigned", "pixels", "gray_sum", "edge_pixels")
    grouped = defaultdict(lambda: [0] * 4)
    seen = set()
    for row in rows:
        if int(row["images"]) != n:
            continue
        key = (int(row["rank"]), row["category"])
        require(key not in seen and 0 <= key[0] < p, "duplicate or invalid contribution")
        seen.add(key)
        for j, field in enumerate(columns):
            grouped[row["category"]][j] += int(row[field])
    require(len(seen) == 10 * p, "missing category contribution")
    expected = {
        row["category"]: [int(row[c]) for c in ("images", *columns[1:])]
        for row in groups
        if row["category"] != "All images"
    }
    require({k: v for k, v in grouped.items() if v[0]} == expected, "category mismatch")
    total = [sum(column) for column in zip(*expected.values())]
    require(
        total[0] == n and total == [int(groups[-1][c]) for c in ("images", *columns[1:])],
        "incorrect global totals",
    )


def analyse(out, cfg):
    raw = out / "raw"
    sizes, repeats = cfg["sizes"], cfg["repeats"]
    container_mode = cfg["environment"] == "docker"
    groups = {n: read_csv(raw / f"categories_{n}.csv") for n in sizes}
    refs = {n: sha256((raw / f"reference_{n}.csv").read_bytes()).hexdigest() for n in sizes}
    per_trial, workers, checks = [], [], []
    durations = defaultdict(list)
    for p in COUNTS:
        placement = json.loads((raw / f"placement_{p}.json").read_text())
        hosts = placement["hosts_in_rank_order"]
        require(placement["containers"] == container_mode and len(hosts) == p, "wrong deployment")
        require(
            placement["workers"] == p and placement["opencv_threads"] == 1, "wrong worker count"
        )
        require(
            all(placement[k] == cfg[k] for k in ("threshold", "side")), "inconsistent settings"
        )
        if container_mode:
            require(
                set(hosts) == {f"node{i + 1}" for i in range(p)}, "expected distinct containers"
            )
        contributions = read_csv(raw / f"contributions_{p}.csv")
        for n in sizes:
            validate_parts(contributions, groups[n], n, p)

        timing = defaultdict(list)
        for row in read_csv(raw / f"workers_{p}.csv"):
            rank = int(row["rank"])
            require(
                0 <= rank < p and row["host"] == hosts[rank] and int(row["workers"]) == p,
                "host or rank mismatch",
            )
            phase_sum = sum(float(row[f]) for f in ("scatter_s", "map_s", "reduce_wait_s"))
            require(isclose(phase_sum, float(row["elapsed_s"])), "phase times disagree")
            timing[int(row["images"]), int(row["trial"])].append(row)
            workers.append(row)

        pending = {(n, trial) for n in sizes for trial in range(1, repeats + 1)}
        for row in read_csv(raw / f"trials_{p}.csv"):
            n, trial = int(row["images"]), int(row["trial"])
            require((n, trial) in pending, "unplanned or repeated trial")
            pending.remove((n, trial))
            records = timing.pop((n, trial), [])
            require(sorted(int(r["rank"]) for r in records) == list(range(p)), "missing rank")
            require(
                all(int(r["assigned"]) == len(range(int(r["rank"]), n, p)) for r in records),
                "incorrect work allocation",
            )
            seconds = float(row["seconds"])
            require(max(float(r["elapsed_s"]) for r in records) == seconds, "wrong maximum time")
            require(
                row["status"] == "PASS"
                and int(row["verified_files"]) == n
                and int(row["workers"]) == p
                and row["output_sha256"] == refs[n],
                "failed result verification",
            )
            durations[n, p].append(seconds)
            per_trial.append(row)
        require(not pending and not timing, "incomplete or unexpected trials")
        for n in sizes:
            checks.append(
                {
                    "images": n,
                    "workers": p,
                    "measured_trials": repeats,
                    "files_per_trial": n,
                    "output_match": "PASS",
                    "category_sums": "PASS",
                    "hosts": "|".join(hosts),
                }
            )

    summary = []
    for n in sizes:
        baseline = median(durations[n, 1])
        for p in COUNTS:
            summary.append(metric_row(n, p, durations[n, p], baseline))
    write_csv(out / "summary.csv", summary)
    write_csv(out / "trials.csv", per_trial)
    write_csv(out / "worker_times.csv", workers)
    write_csv(out / "checks.csv", checks)
    write_csv(out / "category_stats.csv", [dict(batch=n, **g) for n in sizes for g in groups[n]])
    return summary, groups, workers
