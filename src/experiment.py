"""One invocation of this module runs a single worker count under mpirun."""

import argparse
import socket
import sys
import traceback
from pathlib import Path

import mpi4py
import numpy as np
from mpi4py import MPI

from .imaging import combine_local, cv
from .records import catalogue, save_json, split, write_csv
from .validation import compare_reference, summaries, validate


def one_trial(comm, items, categories, side, threshold):
    """The timer includes the distribution, image work and grouped reduction."""
    rank, workers = comm.rank, comm.size
    aggregate = np.empty((categories, 4), dtype=np.int64) if rank == 0 else None
    comm.Barrier()
    begin = MPI.Wtime()
    groups = split(items, workers) if rank == 0 else None
    mine = comm.scatter(groups, root=0)
    received = MPI.Wtime()

    # MAP and local combination use one fixed buffer row for each category.
    totals, audit = combine_local(mine, categories, side, threshold)
    processed = MPI.Wtime()

    # REDUCE adds the same keys together across all workers.
    comm.Reduce(totals, aggregate, op=MPI.SUM, root=0)
    comm.Barrier()
    end = MPI.Wtime()

    # Collecting the diagnostic evidence happens after the measured interval.
    durations = (received - begin, processed - received, end - processed, end - begin)
    worker = (rank, len(mine), durations, totals.tolist(), audit)
    return aggregate, comm.gather(worker, root=0)


def run(args):
    comm = MPI.COMM_WORLD
    p = comm.size
    hosts = comm.allgather(socket.gethostname())
    if p != args.workers:
        raise ValueError(f"Expected {args.workers} ranks, received {p}")
    if args.containers and set(hosts) != {f"node{i + 1}" for i in range(p)}:
        raise ValueError(f"Expected one rank per container. Got {hosts}")

    names, dataset = catalogue() if comm.rank == 0 else (None, None)
    categories = comm.bcast(len(names) if comm.rank == 0 else None, root=0)
    out = args.out
    if comm.rank == 0:
        out.mkdir(parents=True, exist_ok=True)
        print(f"Ranks {p} | placement {hosts}", flush=True)
        trials, timings, distribution = [], [], []
        save_json(
            out / f"placement_{p}.json",
            {
                "hosts_in_rank_order": hosts,
                "workers": p,
                "containers": args.containers,
                "python": sys.version.split()[0],
                "opencv": cv.__version__,
                "opencv_threads": cv.getNumThreads(),
                "mpi4py": mpi4py.__version__,
                "mpi": MPI.Get_library_version().rstrip("\0\n"),
                "numpy": np.__version__,
                "side": args.side,
                "threshold": args.threshold,
            },
        )

    for n in args.sizes:
        items = dataset[:n] if comm.rank == 0 else None
        for trial in range(args.repeats + 1):
            totals, workers = one_trial(comm, items, categories, args.side, args.threshold)
            if comm.rank != 0:
                continue
            audit = [row for *_, block in workers for row in block]
            validate(items, audit, totals, args.side)
            first = p == 1 and trial == 0
            reference = out / f"reference_{n}.csv"
            signature = compare_reference(reference, audit, first)
            if first:
                write_csv(out / f"categories_{n}.csv", summaries(names, totals))
            if trial == 0:
                continue  # Validate the warmup but leave it out of the statistics.

            slowest = max(workers, key=lambda w: w[2][3])
            for rank, assigned, times, partials, _ in workers:
                scatter, mapping, reduce_wait, elapsed = times
                timings.append(
                    {
                        "images": n,
                        "workers": p,
                        "trial": trial,
                        "rank": rank,
                        "host": hosts[rank],
                        "assigned": assigned,
                        "scatter_s": scatter,
                        "map_s": mapping,
                        "reduce_wait_s": reduce_wait,
                        "elapsed_s": elapsed,
                    }
                )
                if trial == 1:
                    for key, (count, pixels, intensity, edges) in enumerate(partials):
                        distribution.append(
                            {
                                "images": n,
                                "workers": p,
                                "rank": rank,
                                "category": names[key],
                                "assigned": count,
                                "pixels": pixels,
                                "gray_sum": intensity,
                                "edge_pixels": edges,
                            }
                        )
            seconds = slowest[2][3]
            trials.append(
                {
                    "images": n,
                    "workers": p,
                    "trial": trial,
                    "seconds": seconds,
                    "slowest_rank": slowest[0],
                    "verified_files": len(audit),
                    "output_sha256": signature,
                    "status": "PASS",
                }
            )
            print(
                f"{n:>5} images | {p} ranks | trial {trial} | {seconds:.4f} s | PASS", flush=True
            )

    if comm.rank == 0:
        write_csv(out / f"trials_{p}.csv", trials)
        write_csv(out / f"workers_{p}.csv", timings)
        write_csv(out / f"contributions_{p}.csv", distribution)


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--workers", required=True, type=int)
    parser.add_argument("--sizes", required=True, nargs="+", type=int)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--side", type=int, default=256)
    parser.add_argument("--threshold", type=int, default=50)
    parser.add_argument("--containers", action="store_true")
    args = parser.parse_args()
    if min(args.sizes) < args.workers or max(args.sizes) > 13394 or args.repeats < 1:
        parser.error("Check batch sizes and repeats.")
    return args


if __name__ == "__main__":
    try:
        run(parse_args())
    except Exception:
        traceback.print_exc()
        MPI.COMM_WORLD.Abort(1)
