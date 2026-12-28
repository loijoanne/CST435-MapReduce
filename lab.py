"""CST435 experiment launcher. The Docker path needs only Python on the host."""

import argparse
import os
import platform
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from src import cluster
from src.download import prepare
from src.records import BENCHMARK, COUNTS, DEMO, SEED, save_json
from verify_data import verify


def parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=["verify", "download", "demo", "benchmark"])
    parser.add_argument(
        "--local",
        action="store_true",
        help="Linux Open MPI development only. Default uses Docker Compose.",
    )
    parser.add_argument(
        "--side",
        type=int,
        default=256,
        choices=[128, 256, 512],
        help="Square image side in pixels",
    )
    parser.add_argument("--threshold", type=int, default=50, choices=range(256), metavar="0..255")
    parser.add_argument("--label", default="", help="Short, non-sensitive run description")
    parser.add_argument("--repeats", type=int, help="Measured trials per size and worker count")
    parser.add_argument("--sizes", nargs="+", type=int, help="Image counts, each from 4 to 13394")
    args = parser.parse_args()
    if args.repeats is not None and args.repeats < 1:
        parser.error("Specify a positive repeat count.")
    if args.sizes and (
        min(args.sizes) < 4 or max(args.sizes) > 13394 or len(set(args.sizes)) != len(args.sizes)
    ):
        parser.error("Use distinct sizes from 4 to 13394.")
    return args


def main():
    os.chdir(Path(__file__).resolve().parent)
    args = parse_args()
    if args.mode == "verify":
        verify()
        return
    prepare()
    verify()
    if args.mode == "download":
        return

    now = datetime.now(timezone.utc)
    env = "local" if args.local else "docker"
    out = Path("runs") / f"{env}_{args.mode}_{now.strftime('%Y%m%d_%H%M%S_%f')}"
    out.mkdir(parents=True)
    demo = args.mode == "demo"
    cfg = {
        "mode": args.mode,
        "environment": env,
        "label": args.label.strip()[:75],
        "sizes": sorted(args.sizes or (DEMO if demo else BENCHMARK)),
        "workers": list(COUNTS),
        "repeats": args.repeats or (1 if demo else 3),
        "side": args.side,
        "threshold": args.threshold,
        "seed": SEED,
        "started_utc": now.isoformat(),
        "platform": platform.system(),
        "machine": platform.machine(),
    }
    save_json(out / "run.json", cfg)
    if args.local:
        cluster.local(out, cfg)
        print("Local MPI validation only. This run did not use multiple containers.")
    else:
        cluster.containers(out, cfg)
    print("All output checks passed. Open", (out / "dashboard.html").resolve())
    if demo:
        print("Use benchmark mode for the full comparison.")


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OSError, subprocess.CalledProcessError) as error:
        sys.exit(f"Stopped: {error}")
