"""Install a pinned CPU or GPU build and practice model in the project's private cache."""
import hashlib
import platform
import shutil
import subprocess
import tempfile
import zipfile
from http.client import HTTPException
from pathlib import Path
from urllib.request import urlopen

RELEASES = "https://github.com/lightvector/KataGo/releases/download/"
BUILD = "v1.16.5/katago-v1.16.5-eigen-linux-x64.zip"
BUILD_SHA = "61401d4ddabb4255f67b63e405a9f730426d5b38b5b72a519a9a02c2139ea05b"
MODEL = "v1.3/g170e-b10c128-s1141046784-d204142634.txt.gz"
MODEL_SHA = "3d8a24697ba25fe4da39af4c2b6bd405907b0ad8295322f5a550fa2d8fe4a2f4"
SETUP_ERRORS = (OSError, ValueError, subprocess.SubprocessError, HTTPException, zipfile.BadZipFile)
CACHE_KEY = "1.16.5-eigen-x64-g170e-b10-v1"
BUILDS = {
    "cpu": (BUILD, BUILD_SHA, CACHE_KEY),
    "opencl": ("v1.16.5/katago-v1.16.5-opencl-linux-x64.zip",
               "4b08bac52b901495e2782e70a1e23907c5ea993344cfb9b552fa8b41d1dfd02e",
               "1.16.5-opencl-x64-g170e-b10-v1"),
    "cuda": ("v1.16.5/katago-v1.16.5-cuda12.8-cudnn9.8.0-linux-x64.zip",
             "a9269f5fe4203eab4e70db3a00b180c29696ddde37f5deec94b952f9e9acdd47",
             "1.16.5-cuda12.8-x64-g170e-b10-v1"),
}
CONFIG = """reportAnalysisWinratesAs = BLACK
numAnalysisThreads = 1
numSearchThreadsPerAnalysisThread = 2
numNNServerThreadsPerModel = 2
nnMaxBatchSize = 8
nnCacheSizePowerOfTwo = 18
nnMutexPoolSizePowerOfTwo = 14
nnRandomize = false
maxVisits = 64
"""


GPU_CONFIG = CONFIG.replace("numSearchThreadsPerAnalysisThread = 2", "numSearchThreadsPerAnalysisThread = 8").replace(
    "numNNServerThreadsPerModel = 2", "numNNServerThreadsPerModel = 1"
)


def download(asset, expected, target):
    print(f"Downloading {asset.split('/')[-1]}…", flush=True)
    digest = hashlib.sha256()
    with urlopen(RELEASES + asset, timeout=60) as response, target.open("wb") as out:
        while chunk := response.read(1024 * 1024):
            digest.update(chunk)
            out.write(chunk)
    if digest.hexdigest() != expected:
        raise ValueError(f"SHA-256 mismatch for {asset}. Download discarded.")


def paths(folder):
    return [folder / "squashfs-root/AppRun", folder / "model.txt.gz", folder / "analysis.cfg"]


def ensure_engine(cache, backend="cpu"):
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("Automatic KataGo setup requires x86-64 Linux.")
    build, checksum, key = BUILDS[backend]
    installed = cache / key
    if all(p.is_file() for p in paths(installed)):
        return list(map(str, paths(installed)))
    if installed.exists():
        raise ValueError(f"Incomplete cache. Move {installed} aside and restart.")
    cache.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=cache) as tmp:
        stage = Path(tmp).resolve()
        app = stage / "app"
        app.mkdir()
        executable, model, config = paths(app)
        archive = stage / "katago.zip"
        download(build, checksum, archive)
        download(MODEL, MODEL_SHA, model)
        config.write_text(CONFIG if backend == "cpu" else GPU_CONFIG, encoding="utf-8")
        # Extract the verified AppImage once so containers do not require FUSE.
        image = stage / "katago"
        with zipfile.ZipFile(archive) as bundle, bundle.open("katago") as src, image.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        image.chmod(0o700)
        subprocess.run([image, "--appimage-extract"], cwd=app, check=True,
                       stdout=subprocess.DEVNULL, timeout=60)
        subprocess.run([executable, "version"], check=True, stdout=subprocess.DEVNULL, timeout=15)
        app.rename(installed)
    return list(map(str, paths(installed)))
