import logging
import os
import sys
import wave
from pathlib import Path

import yaml


ROOT = Path(__file__).resolve().parent
ENGINE = ROOT / "engine"


def load_references(assets):
    reference_language = os.environ.get("VOICE_REFERENCE_LANGUAGE", "ja")
    if reference_language not in {"ja", "zh-TW"}:
        raise ValueError("VOICE_REFERENCE_LANGUAGE must be ja or zh-TW.")
    directory = assets / "references"
    references = {}
    for emotion in ("sweet", "teasing", "sleepy", "drunk", "serious"):
        audio, transcript = directory / f"{emotion}.wav", directory / f"{emotion}.txt"
        if emotion != "sweet" and not audio.exists() and not transcript.exists():
            continue
        if not audio.is_file() or not transcript.is_file() or transcript.stat().st_size > 8192:
            raise ValueError(f"Invalid reference pair: {emotion}")
        if audio.stat().st_size > 8 * 1024 * 1024:
            raise ValueError(f"Oversized reference WAV: {emotion}")
        with wave.open(str(audio), "rb") as wav:
            rate = wav.getframerate()
            if wav.getsampwidth() != 2 or wav.getnchannels() not in (1, 2) or not 8000 <= rate <= 96000 or not 3 <= wav.getnframes() / rate <= 10:
                raise ValueError(f"Reference must be 3–10 seconds of 16-bit PCM WAV: {emotion}")
        text = transcript.read_text(encoding="utf-8").strip()
        if not text:
            raise ValueError(f"Missing reference transcript: {emotion}")
        references[emotion] = (audio, text, "all_ja" if reference_language == "ja" else "all_zh")
    return references


def load_pipeline(device, assets):
    cache = Path(os.environ.get("VOICE_RUNTIME_DIR", ROOT / "runtime")).resolve()
    cache.mkdir(parents=True, exist_ok=True)
    models = assets / "pretrained"
    os.environ.update({
        "ECHO_PRETRAINED_DIR": str(models),
        "GPT_SOVITS_USE_G2PW": "0",
        "HF_HUB_OFFLINE": "1",
        "TRANSFORMERS_OFFLINE": "1",
        "HF_HUB_DISABLE_TELEMETRY": "1",
        "TQDM_DISABLE": "1",
        "TORCH_FORCE_WEIGHTS_ONLY_LOAD": "1",
        "NUMBA_CACHE_DIR": str(cache / "numba"),
        "ECHO_JA_CACHE": str(cache / "ja"),
    })
    os.environ.setdefault("OMP_NUM_THREADS", "4")
    os.environ.setdefault("MKL_NUM_THREADS", "4")
    os.chdir(ENGINE)
    sys.path[:0] = [str(ENGINE), str(ENGINE / "GPT_SoVITS")]

    import torch
    from GPT_SoVITS.TTS_infer_pack.TTS import TTS, TTS_Config
    from utils import HParams

    torch.set_num_threads(int(os.environ["OMP_NUM_THREADS"]))

    if device != "cpu":
        try:
            if not torch.cuda.is_available():
                raise RuntimeError("CUDA is unavailable")
            torch.empty(1, device="cuda")
        except RuntimeError:
            if device == "cuda":
                raise
            device = "cpu"
        else:
            device = "cuda"

    logging.getLogger("uvicorn.error").info("Voice inference device: %s", device)
    config = cache / "model.yaml"
    config.write_text(yaml.safe_dump({"custom": {
        "version": "v2ProPlus",
        "device": device,
        "is_half": device == "cuda",
        "t2s_weights_path": str(assets / "gpt.ckpt"),
        "vits_weights_path": str(assets / "sovits.pth"),
        "bert_base_path": str(models / "chinese-roberta-wwm-ext-large"),
        "cnhuhbert_base_path": str(models / "chinese-hubert-base"),
    }}), encoding="utf-8")
    with torch.serialization.safe_globals([HParams]):
        return TTS(TTS_Config(str(config)))
