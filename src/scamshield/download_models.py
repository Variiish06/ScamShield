"""Download the trained models from the GitHub release and unpack them into ./models.

Run: python -m scamshield.download_models   (or: .\\run.ps1 models / ./run.sh models)
The models (~850 MB) are too large for the git repository, so they are attached to a GitHub release instead.
"""
from __future__ import annotations

import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from .data.schema import ROOT

URL = "https://github.com/Variiish06/ScamShield/releases/download/models-v1/ScamShield-models.zip"


def _progress(blocks: int, block_size: int, total: int) -> None:
    if total > 0:
        done = min(blocks * block_size, total)
        sys.stdout.write(f"\r  {done / 1e6:6.0f} / {total / 1e6:.0f} MB")
        sys.stdout.flush()


def main() -> None:
    target = ROOT / "models"
    if (target / "transformer" / "meta.json").exists() and (target / "baseline.joblib").exists():
        print(f"Models already present in {target}. Delete that folder to download again.")
        return
    print(f"Downloading trained models from\n  {URL}")
    with tempfile.TemporaryDirectory() as tmp:
        zpath = Path(tmp) / "models.zip"
        urllib.request.urlretrieve(URL, zpath, _progress)
        print("\nUnpacking...")
        with zipfile.ZipFile(zpath) as z:
            for info in z.infolist():
                # The zip was made on Windows: normalise backslashes so it unpacks the same everywhere
                parts = [p for p in info.filename.replace("\\", "/").split("/") if p and p != ".."]
                if not parts or info.is_dir():
                    continue
                dest = ROOT.joinpath(*parts)
                if not dest.resolve().is_relative_to(ROOT.resolve()):
                    continue
                dest.parent.mkdir(parents=True, exist_ok=True)
                with z.open(info) as src, open(dest, "wb") as out:
                    while chunk := src.read(1 << 20):
                        out.write(chunk)
    ok = (target / "transformer" / "meta.json").exists() and (target / "baseline.joblib").exists()
    print(f"Models ready in {target}" if ok else "Download finished but the model files are missing; please report this.")


if __name__ == "__main__":
    main()
