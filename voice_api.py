import argparse
import logging
import os
import re
import secrets
import sys
import unicodedata
from contextlib import asynccontextmanager, redirect_stdout
from io import BytesIO
from threading import Lock, Thread
from time import perf_counter
from pathlib import Path
from typing import Annotated, Literal
from uuid import uuid4

import soundfile as sf
import uvicorn
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from request_guard import RequestGuard
from voice_assets import verify_assets
from voice_runtime import ROOT, load_pipeline, load_references


logger = logging.getLogger("uvicorn.error")


class SynthesisRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    text: Annotated[str, StringConstraints(strict=True, strip_whitespace=True, min_length=1, max_length=500)]
    language: Literal["auto", "zh-TW", "ja"] = "auto"
    voice: Annotated[str, StringConstraints(strict=True, max_length=40)] | None = None
    emotion: Literal["sweet", "teasing", "sleepy", "drunk", "serious"] = "sweet"
    speed: Annotated[float, Field(strict=True, allow_inf_nan=False)] = 1.0
    format: Literal["wav"] = "wav"


def load_token() -> bytes:
    token = os.environ.get("VOICE_API_TOKEN", "").strip().encode("utf-8")
    if not re.fullmatch(rb"[!-~]{32,256}", token):
        raise ValueError("Set VOICE_API_TOKEN to a valid API token before starting the service.")
    return token


def resolve_language(payload):
    if payload.language != "auto":
        return payload.language
    if re.search(r"[\u3040-\u30ff\u31f0-\u31ff\uff66-\uff9d]", payload.text):
        return "ja"
    return "zh-TW" if re.search(r"[\u3400-\u9fff\uf900-\ufaff]", payload.text) else "ja"


def api_error(status_code, code, message, headers=None):
    return HTTPException(status_code, detail={"code": code, "message": message}, headers=headers)


def create_app(pipeline_loader, token, references, voice_id="custom"):
    inference_lock = Lock()
    pipeline = None
    load_failed = False

    def initialize_model():
        nonlocal pipeline, load_failed
        try:
            with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink):
                pipeline = pipeline_loader()
        except (Exception, SystemExit) as error:
            load_failed = True
            logger.error("Voice model startup failed (%s)", type(error).__name__)

    @asynccontextmanager
    async def lifespan(app):
        Thread(target=initialize_model, name="voice-model-loader", daemon=True).start()
        yield

    app = FastAPI(title="Muse TTS Setup API", redirect_slashes=False, docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)

    app.add_middleware(RequestGuard, token=token)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _error: RequestValidationError):
        return JSONResponse(status_code=400, content={"error": {
            "code": "invalid_request", "message": "Supply 1–500 characters in text and valid optional fields."
        }})

    @app.exception_handler(HTTPException)
    async def handle_api_error(_request: Request, error: HTTPException):
        return JSONResponse(status_code=error.status_code, content={"error": error.detail}, headers=error.headers)

    @app.get("/terms")
    def terms():
        if voice_id != "tsukuyomi":
            return {"voice": voice_id, "source": "operator-provided reference"}
        return {
            "voice": "Tsukuyomi-chan (CV: Rei Yumesaki)",
            "credit": "Tsukuyomi-chan Corpus © Rei Yumesaki",
            "corpus_terms": "https://tyc.rei-yumesaki.net/material/corpus/",
        }

    @app.get("/health")
    def health():
        status = "ok" if pipeline is not None else ("error" if load_failed else "loading")
        return {"status": status, "model_loaded": pipeline is not None, "voice": voice_id}

    @app.post("/tts", response_class=Response)
    def synthesize(payload: SynthesisRequest):
        if payload.voice is not None and payload.voice != voice_id:
            raise api_error(400, "invalid_voice", "Unknown voice ID.")
        if any(unicodedata.category(char) in {"Cc", "Cs"} and char not in "\t\r\n" for char in payload.text):
            raise api_error(400, "unsupported_text", "Remove control characters or invalid Unicode.")
        if re.search(r"[A-Za-z]", unicodedata.normalize("NFKC", payload.text)):
            raise api_error(400, "unsupported_text", "Write Latin words or abbreviations in Japanese or Chinese pronunciation.")
        if pipeline is None:
            if load_failed:
                raise api_error(503, "model_unavailable", "Model initialization failed.")
            raise api_error(503, "model_loading", "The model is still loading.", {"Retry-After": "2"})
        if not inference_lock.acquire(blocking=False):
            raise api_error(429, "model_busy", "The voice model is busy.", {"Retry-After": "2"})

        request_id = str(uuid4())
        started = perf_counter()
        try:
            language = resolve_language(payload)
            reference_audio, prompt_text, prompt_language = references.get(payload.emotion, references["sweet"])
            with open(os.devnull, "w", encoding="utf-8") as sink, redirect_stdout(sink):
                audio_parts = pipeline.run({
                    "text": payload.text,
                    "text_lang": "all_ja" if language == "ja" else "all_zh",
                    "ref_audio_path": str(reference_audio),
                    "prompt_text": prompt_text,
                    "prompt_lang": prompt_language,
                    "text_split_method": "cut5",
                    "parallel_infer": True,
                    "speed_factor": min(max(payload.speed, 0.8), 1.2),
                })
                try:
                    sample_rate, pcm = next(audio_parts)
                finally:
                    audio_parts.close()
            if pcm.ndim != 1 or not pcm.size or not pcm.any():
                raise ValueError("The model did not return audible mono audio.")
            wav = BytesIO()
            sf.write(wav, pcm, sample_rate, format="WAV", subtype="PCM_16")
            duration = round(pcm.size * 1000 / sample_rate)
        except Exception:
            raise api_error(500, "synthesis_failed", "Voice synthesis failed.", {"X-Request-Id": request_id}) from None
        finally:
            inference_lock.release()
            logger.info("request_id=%s chars=%s language=%s elapsed_ms=%s", request_id, len(payload.text), language, round((perf_counter() - started) * 1000))
        return Response(wav.getvalue(), media_type="audio/wav", headers={
            "Cache-Control": "no-store",
            "Content-Disposition": 'attachment; filename="voice.wav"',
            "X-Request-Id": request_id,
            "X-Audio-Duration-Ms": str(duration),
        })

    return app


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    sys.stderr.reconfigure(encoding="utf-8", errors="backslashreplace")
    parser = argparse.ArgumentParser(description="Serve Muse TTS Setup over HTTP.")
    parser.add_argument("--port", type=int, default=9890, choices=range(1, 65536), metavar="PORT")
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--host", choices=("127.0.0.1", "::1"), default="127.0.0.1")
    args = parser.parse_args()
    token = load_token()
    asset_dir = Path(os.environ.get("VOICE_ASSETS_DIR", ROOT / "assets")).absolute()
    verify_assets(asset_dir, os.environ.get("VOICE_ASSET_MANIFEST_SHA256", ""))
    voice_id = os.environ.get("VOICE_ID", "custom")
    if not re.fullmatch(r"[a-zA-Z0-9_-]{1,40}", voice_id):
        parser.error("VOICE_ID must use 1–40 ASCII letters, digits, underscores or hyphens.")
    app = create_app(lambda: load_pipeline(args.device, asset_dir), token, load_references(asset_dir), voice_id)
    uvicorn.run(
        app, host=args.host, port=args.port, proxy_headers=False, access_log=False,
        server_header=False, http="h11", h11_max_incomplete_event_size=16384,
        timeout_keep_alive=5, limit_concurrency=24,
    )


if __name__ == "__main__":
    main()
