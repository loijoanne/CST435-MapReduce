"""Package the reproducible source separately from the photos and run history."""

from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parent
FILES = (
    "lab.py",
    "export_source.py",
    "verify_data.py",
    "requirements.txt",
    "pyproject.toml",
    "image_index.csv",
    "compose.yaml",
    ".dockerignore",
    ".gitignore",
    ".gitattributes",
    "README.md",
    "SOURCE.txt",
)
PATTERNS = (
    "src/*.py",
    "tests/*.py",
    "assets/*.html",
    "assets/*.css",
    "assets/*.js",
    "infra/Dockerfile",
    "infra/*.sh",
    "docs/*.md",
)


def export():
    entries = [ROOT / name for name in FILES]
    for pattern in PATTERNS:
        entries.extend(sorted(ROOT.glob(pattern)))
    output = ROOT / f"CST435_Source_{datetime.now():%Y%m%d_%H%M%S}.zip"
    with ZipFile(output, "x", ZIP_DEFLATED, compresslevel=6) as archive:
        for file in entries:
            if file.is_symlink() or not file.resolve().is_relative_to(ROOT):
                raise ValueError(f"Check this path before sharing: {file}")
            archive.write(file, "CST435_MPI_MapReduce/" + file.relative_to(ROOT).as_posix())
    print(f"Created {output} with {len(entries)} source and documentation files.")
    print("Photos and measurements are excluded. Review the contents before submission.")


if __name__ == "__main__":
    export()
