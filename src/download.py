"""Download the original dataset, or read a copy saved next to this file."""

import hashlib
import shutil
import tarfile
import tempfile
from pathlib import Path
from urllib.request import urlopen

ARCHIVE = "imagenette2-320.tgz"
URL = "https://s3.amazonaws.com/fast-ai-imageclas/" + ARCHIVE
EXPECTED = "569b4497c98db6dd29f335d1f109cf315fe127053cedf69010d047f0188e158c"
COUNT = 13394


def prepare():
    out = Path("data")
    marker = out / "ready.txt"
    if (
        marker.is_file()
        and marker.read_text() == EXPECTED
        and sum(1 for _ in out.glob("*.jpg")) == COUNT
    ):
        print("Using the prepared Imagenette 320 folder.", flush=True)
        return
    if out.exists() and any(out.iterdir()):
        raise RuntimeError("Move the incomplete data folder aside and run again.")
    archive = Path(ARCHIVE)
    if not archive.exists():
        print(
            "Getting Imagenette 320 (326 MiB). You can also place the original .tgz here.",
            flush=True,
        )
        temp = Path(ARCHIVE + ".part")
        with urlopen(URL, timeout=120) as response, temp.open("wb") as f:
            shutil.copyfileobj(response, f)
        temp.replace(archive)
    checksum = hashlib.sha256()
    with archive.open("rb") as f:
        for block in iter(lambda: f.read(1048576), b""):
            checksum.update(block)
    if checksum.hexdigest() != EXPECTED:
        raise RuntimeError(
            "Archive differs from the tested version. Check the source before proceeding."
        )
    print("Extracting the JPEG files only...", flush=True)
    with tempfile.TemporaryDirectory(dir=".") as tmp:
        folder = Path(tmp) / "photos"
        folder.mkdir()
        with tarfile.open(archive, "r:gz") as tar:
            count = 0
            for item in tar:
                if not item.isfile() or not item.name.lower().endswith((".jpeg", ".jpg")):
                    continue
                if Path(item.name).name.startswith("."):
                    continue
                with (
                    tar.extractfile(item) as stream,
                    (folder / f"{count:05d}.jpg").open("xb") as target,
                ):
                    shutil.copyfileobj(stream, target)
                count += 1
        if count != COUNT:
            raise RuntimeError(f"Expected {COUNT} images, got {count}")
        (folder / "ready.txt").write_text(EXPECTED)
        if out.exists():
            out.rmdir()
        folder.rename(out)
    print(f"Ready. Found {count:,} images.", flush=True)


if __name__ == "__main__":
    prepare()
