"""Launch genuine MPI jobs on local Linux or one rank per Compose service."""

import os
import shutil
import subprocess
import sys

from .records import COUNTS


def run(*args, capture=False):
    command = [str(arg) for arg in args]
    print(">", " ".join(command), flush=True)
    result = subprocess.run(
        command, check=True, text=True, stdout=subprocess.PIPE if capture else None
    )
    return result.stdout.strip() if capture else None


def compose(*args, capture=False):
    return run("docker", "compose", "-f", "compose.yaml", *args, capture=capture)


def docker_check():
    if not shutil.which("docker"):
        raise RuntimeError("Docker is missing. Start Docker Desktop with Linux containers.")
    compose("version")
    kind = run("docker", "info", "--format", "{{.OSType}}", capture=True)
    if kind != "linux":
        raise RuntimeError("Select Linux containers in Docker Desktop.")
    if compose("ps", "--all", "--quiet", capture=True):
        raise RuntimeError("A previous lab exists. See the recovery instructions in README.md.")


def inside(node, *args):
    compose("exec", "-T", "-u", "student", "-e", "HOME=/home/student", node, *args)


def job_flags(folder, count, cfg):
    return [
        "-m",
        "src.experiment",
        "--out",
        f"{folder}/raw",
        "--workers",
        count,
        "--sizes",
        *cfg["sizes"],
        "--repeats",
        cfg["repeats"],
        "--side",
        cfg["side"],
        "--threshold",
        cfg["threshold"],
    ]


def local(out, cfg):
    """Development check. All ranks run on this computer."""
    os.environ.update(OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1")
    for count in COUNTS:
        run(
            "mpirun",
            "--oversubscribe",
            "--bind-to",
            "none",
            "-np",
            count,
            sys.executable,
            *job_flags(out, count, cfg),
        )
    run(sys.executable, "-m", "src.report", out)


def containers(out, cfg):
    """Add workers progressively. Only one service is running for the baseline."""
    docker_check()
    compose("build", "node1")
    target = "/tmp/" + out.name
    try:
        for count in COUNTS:
            peers = [f"node{i + 1}" for i in range(count)]
            compose("up", "-d", "--wait", "--no-build", "--no-recreate", *peers)
            status = compose("ps", capture=True)
            print(status, flush=True)
            (out / f"docker_ps_{count}.txt").write_text(status + "\n", encoding="utf-8")
            for peer in peers:
                inside(peer, "sh", "/work/infra/trust.sh", *peers)
            for peer in peers[1:]:
                inside("node1", "ssh", peer, "hostname")
            hosts = ",".join(f"{peer}:1" for peer in peers)
            inside(
                "node1",
                "mpirun",
                "--host",
                hosts,
                "--map-by",
                "ppr:1:node",
                "--bind-to",
                "none",
                "--wdir",
                "/work",
                "-np",
                count,
                "/usr/local/bin/python",
                *job_flags(target, count, cfg),
                "--containers",
            )
        compose("cp", str(out / "run.json"), f"node1:{target}/run.json")
        inside("node1", "python", "-m", "src.report", target)
        compose("cp", f"node1:{target}/.", str(out))
        expected = ("summary.csv", "dashboard.html", "checks.csv", "raw/trials_4.csv")
        if not all((out / path).is_file() for path in expected):
            raise RuntimeError(
                f"Check the copied results. Original files remain on node1 in {target}."
            )
    except BaseException:
        print("Lab retained for diagnosis. Check docker compose ps -a and docker compose logs.")
        print(
            f"Keep any files needed from node1:{target} before following README.md recovery steps."
        )
        raise
    # This project creates only a temporary public key volume. Data stays on the host.
    compose("down", "--volumes")
