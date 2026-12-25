"""Finds the speech model: bundled with the app if present, otherwise downloaded once."""
import hashlib
import shutil
import ssl
import tarfile
import urllib.request
from pathlib import Path

import certifi

NAME = "sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06"
URL = f"https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/{NAME}.tar.bz2"
SHA256 = "c8676e5ff9ac2a85296e53ee0fd4d5fb1db6770e7a7647166eeafe349ade6834"
FILES = ("tokens.txt", "encoder.onnx", "decoder.onnx", "joiner.onnx")

BUNDLED = Path(__file__).resolve().parent.parent / "model" / NAME


def _complete(folder: Path) -> bool:
    return all((folder / f).is_file() for f in FILES)


def _https() -> ssl.SSLContext:
    """System certificates plus certifi's: Python from python.org on a Mac has none of its own."""
    context = ssl.create_default_context()
    context.load_verify_locations(certifi.where())
    return context


def ensure_model(root: Path, progress=lambda percent: None, cancelled=lambda: False) -> Path:
    if _complete(BUNDLED):
        return BUNDLED
    folder = root / NAME
    if _complete(folder):
        return folder
    archive = root / "model.part"
    digest, done = hashlib.sha256(), 0
    try:
        with urllib.request.urlopen(URL, timeout=30, context=_https()) as src, open(archive, "wb") as out:
            size = int(src.headers.get("Content-Length") or 0)
            while block := src.read(1 << 17):
                if cancelled():
                    raise InterruptedError
                out.write(block)
                digest.update(block)
                done += len(block)
                if size:
                    progress(done * 100 // size)
        if digest.hexdigest() != SHA256:
            raise OSError("The speech model download was damaged. Press Start to try again.")
        unpacking = root / "model.unpacking"
        shutil.rmtree(unpacking, ignore_errors=True)
        with tarfile.open(archive) as tar:
            tar.extractall(unpacking, filter="data")
        shutil.rmtree(folder, ignore_errors=True)
        (unpacking / NAME).replace(folder)
        shutil.rmtree(unpacking, ignore_errors=True)
    finally:
        archive.unlink(missing_ok=True)
    return folder
