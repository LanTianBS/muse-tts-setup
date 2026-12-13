"""Validate local inference assets before any checkpoint loader runs."""

import argparse
import hashlib
import json
import re
from pathlib import Path


MANIFEST = "manifest.json"
REQUIRED = {
    "gpt.ckpt", "sovits.pth", "references/sweet.wav", "references/sweet.txt",
    "pretrained/chinese-roberta-wwm-ext-large/config.json",
    "pretrained/chinese-roberta-wwm-ext-large/tokenizer.json",
    "pretrained/chinese-roberta-wwm-ext-large/pytorch_model.bin",
    "pretrained/chinese-hubert-base/config.json",
    "pretrained/chinese-hubert-base/preprocessor_config.json",
    "pretrained/chinese-hubert-base/pytorch_model.bin",
    "pretrained/sv/pretrained_eres2netv2w24s4ep4.ckpt",
}


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def asset_files(root):
    if not root.is_dir() or root.is_symlink() or root.is_junction():
        raise ValueError("Asset root must be a regular directory.")
    files = {}
    for path in root.rglob("*"):
        if path.is_symlink() or path.is_junction():
            raise ValueError("Asset links are not supported.")
        if path.is_file() and path != root / MANIFEST:
            files[path.relative_to(root).as_posix()] = path
        elif not path.is_dir() and not path.is_file():
            raise ValueError("Asset directory contains a special file.")
    if not REQUIRED <= files.keys():
        missing = ", ".join(sorted(REQUIRED - files.keys()))
        raise ValueError(f"Missing required model files: {missing}")
    return files


def verify_assets(root, expected):
    if not re.fullmatch(r"[0-9a-fA-F]{64}", expected):
        raise ValueError("Set VOICE_ASSET_MANIFEST_SHA256 to the trusted manifest digest.")
    files = asset_files(root)
    manifest = root / MANIFEST
    if not manifest.is_file() or manifest.stat().st_size > 65536:
        raise ValueError("Missing or oversized asset manifest.")
    raw = manifest.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected.lower():
        raise ValueError("Asset manifest digest does not match.")
    hashes = json.loads(raw)
    if not isinstance(hashes, dict) or hashes.keys() != files.keys():
        raise ValueError("Asset manifest does not match the files present.")
    for name, path in files.items():
        if digest(path) != hashes[name]:
            raise ValueError(f"Asset digest mismatch: {name}")


def main():
    parser = argparse.ArgumentParser(description="Record digests for locally reviewed and trusted assets.")
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    files = asset_files(args.directory)
    hashes = {name: digest(files[name]) for name in sorted(files)}
    manifest = args.directory / MANIFEST
    with manifest.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(hashes, stream, indent=2)
        stream.write("\n")
    print(digest(manifest))


if __name__ == "__main__":
    main()
