"""Build a portable dashboard, five figures and a sample of filter outputs."""

import hashlib
import json
import sys
from base64 import b64encode
from pathlib import Path

from .analysis import analyse
from .charts import charts
from .imaging import cv, stages
from .records import catalogue, read_csv, write_csv

ASSETS = Path(__file__).resolve().parents[1] / "assets"
STAGES = ["resized", "gray", "blur", "sobel", "mask"]


def examples(out, cfg):
    """Pick one measured file per available category and match it to the baseline."""
    size = max(cfg["sizes"])
    names, files = catalogue()
    reference = {r["file"]: r for r in read_csv(out / "raw" / f"reference_{size}.csv")}
    samples = {}
    for file, key in files[:size]:
        samples.setdefault(names[key], file)
    folder = out / "examples"
    folder.mkdir(exist_ok=True)
    results = []
    for name, filename in sorted(samples.items()):
        row = reference[filename]
        layers = stages(Path("data") / filename, cfg["side"], cfg["threshold"])
        digest = hashlib.sha256(layers[-2].tobytes() + layers[-1].tobytes()).hexdigest()
        if digest != row["output_sha256"]:
            raise ValueError(f"The example image {filename} differs from the original run.")
        preview = []
        for label, img in zip(STAGES, layers):
            path = folder / f"{Path(filename).stem}_{label}.png"
            if not cv.imwrite(str(path), img):
                raise OSError(f"Cannot write {path}")
            preview.append("data:image/png;base64," + b64encode(path.read_bytes()).decode("ascii"))
        results.append(
            {
                "file": filename,
                "category": name,
                "stages": preview,
                "pixels": int(row["pixels"]),
                "edge": int(row["edge_pixels"]),
                "gray": int(row["gray_sum"]),
            }
        )
    write_csv(
        folder / "samples.csv", [{k: v for k, v in r.items() if k != "stages"} for r in results]
    )
    return results


def render(out):
    cfg = json.loads((out / "run.json").read_text(encoding="utf-8"))
    summary, groups, workers = analyse(out, cfg)
    charts(out, cfg, summary, groups)
    data = {
        "config": cfg,
        "summary": summary,
        "groups": groups,
        "times": workers,
        "contributions": [
            r for p in cfg["workers"] for r in read_csv(out / "raw" / f"contributions_{p}.csv")
        ],
        "samples": examples(out, cfg),
    }
    # The report opens on file:// without a web server, external scripts or CSV fetches.
    html = (ASSETS / "dashboard.html").read_text(encoding="utf-8")
    for mark, name in [("{{STYLE}}", "style.css"), ("{{SCRIPT}}", "dashboard.js")]:
        html = html.replace(mark, (ASSETS / name).read_text(encoding="utf-8"))
    payload = json.dumps(data, separators=(",", ":")).replace("<", r"\u003c")
    (out / "dashboard.html").write_text(html.replace("{{DATA}}", payload), encoding="utf-8")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
