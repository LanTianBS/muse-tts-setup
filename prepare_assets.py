"""Build local inference assets from the official base weights and the user's WAV and transcript."""

import argparse
import json
import shutil
from io import BytesIO
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.request import urlopen

import numpy as np
import soundfile as sf

from voice_assets import MANIFEST, asset_files, digest

ROOT = Path(__file__).resolve().parent
UPSTREAM = "https://huggingface.co/lj1995/GPT-SoVITS/resolve/8f8857563c040d542de108a2c18b0425abd6c9c5/"


def fetch_asset(target, metadata, cache):
    if target.is_symlink() or target.is_junction():
        raise ValueError("Asset links are not allowed.")

    def matches(path):
        return path.is_file() and path.stat().st_size == metadata["size"] and digest(path) == metadata["sha256"]

    if target.exists():
        if not matches(target):
            raise ValueError(f"Existing asset has unexpected contents: {target.name}")
        return

    target.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=target.parent, delete=False) as output:
        partial = Path(output.name)
        try:
            if cache is not None:
                candidate = cache / metadata["local_name"]
                if not matches(candidate):
                    raise ValueError(f"Cache verification failed: {target.name}")
                with candidate.open("rb") as data:
                    shutil.copyfileobj(data, output)
            else:
                with urlopen(UPSTREAM + metadata["path"], timeout=90) as response:
                    remaining = metadata["size"]
                    while remaining:
                        chunk = response.read(min(1024 * 1024, remaining))
                        if not chunk:
                            break
                        output.write(chunk)
                        remaining -= len(chunk)
                    if remaining or response.read(1):
                        raise ValueError(f"Unexpected download length: {target.name}")
            output.close()
            if not matches(partial):
                raise ValueError(f"Download digest failed: {target.name}")
            partial.replace(target)
        finally:
            output.close()
            partial.unlink(missing_ok=True)


def read_reference(directory):
    wav_path, text_path = directory / "reference.wav", directory / "reference.txt"
    for item in (directory, wav_path, text_path):
        if item.is_symlink() or item.is_junction():
            raise ValueError("Reference links are not allowed.")
    if wav_path.stat().st_size > 8 * 1024 * 1024 or text_path.stat().st_size > 8192:
        raise ValueError("Reference files are too large.")
    text = text_path.read_text(encoding="utf-8-sig").strip()
    audio = wav_path.read_bytes()
    with sf.SoundFile(BytesIO(audio)) as source:
        rate = source.samplerate
        if source.format not in {"WAV", "WAVEX"} or source.channels != 1 or not 8000 <= rate <= 96000:
            raise ValueError("Expected a mono WAV reference.")
        if not 3 * rate <= source.frames <= 10 * rate:
            raise ValueError("Reference audio must be 3–10 seconds long.")
        pcm = source.read(frames=source.frames, dtype="float32")
    if not 0 < len(text) <= 500 or not np.isfinite(pcm).all() or not 3 * rate <= pcm.size <= 10 * rate:
        raise ValueError("Invalid reference audio or transcript.")
    wav = BytesIO()
    sf.write(wav, pcm, rate, format="WAV", subtype="PCM_16")
    return wav.getvalue(), (text + "\n").encode("utf-8")


def prepare(reference_dir, root, cache):
    if root.is_symlink() or root.is_junction():
        raise ValueError("Asset links are not allowed.")
    files = json.loads((ROOT / "models" / "upstream.json").read_text(encoding="utf-8"))
    for path in root.rglob("*"):
        if path.is_symlink() or path.is_junction():
            raise ValueError("Asset links are not allowed.")
    refs = dict(zip(("references/sweet.wav", "references/sweet.txt"), read_reference(reference_dir)))
    for name, entry in files.items():
        print(f"Checking {name}", flush=True)
        fetch_asset(root / name, {**entry, "local_name": name}, cache)
    for name, data in refs.items():
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists() or path.read_bytes() != data:
            replace_bytes(path, data)
    paths = asset_files(root)
    if paths.keys() != files.keys() | refs.keys():
        raise ValueError("Unexpected files in the managed asset folder.")
    manifest = root / MANIFEST
    data = (json.dumps({name: digest(paths[name]) for name in sorted(paths)}, indent=2) + "\n").encode("utf-8")
    if not manifest.exists() or manifest.read_bytes() != data:
        replace_bytes(manifest, data)


def replace_bytes(target, data):
    with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
        partial = Path(stream.name)
        try:
            stream.write(data)
            stream.close()
            partial.replace(target)
        finally:
            stream.close()
            partial.unlink(missing_ok=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("reference_dir", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--cache", type=Path, help="Optional local copy of the pinned upstream weights.")
    args = parser.parse_args()
    prepare(args.reference_dir, args.output, args.cache)
