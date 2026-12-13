"""Start the localhost API, then prove readiness by synthesizing one WAV."""

import argparse
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
import wave

ROOT = Path(__file__).resolve().parent
LOCAL = ROOT / ".local"
ASSETS = LOCAL / "voice-assets"


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


CLIENT = build_opener(ProxyHandler({}), NoRedirect())


def check(base, token, process, stop, voice_id, language):
    deadline = time.monotonic() + 300
    while time.monotonic() < deadline:
        if stop.exists():
            return
        if process.poll() is not None:
            raise RuntimeError(f"Server exited with code {process.returncode}.")
        try:
            with CLIENT.open(base + "/health", timeout=3) as response:
                status = json.load(response)
        except (URLError, TimeoutError, ConnectionError):
            time.sleep(1)
            continue
        if status["status"] == "error":
            raise RuntimeError("Model initialization failed.")
        if status["model_loaded"] and status["voice"] == voice_id:
            break
        time.sleep(1)
    else:
        raise TimeoutError("Model did not become ready within five minutes.")

    text = "こんばんは。今日もおつかれさまでした。" if language == "ja" else "你好，今天也辛苦了。"
    custom_text = os.environ.pop("MUSE_TTS_TEST_TEXT", "").strip()
    payload = json.dumps({"text": custom_text or text, "language": language})
    request = Request(base + "/tts", data=payload.encode(), headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {token}",
    })
    with CLIENT.open(request, timeout=180) as response:
        audio = response.read(2 * 1024 * 1024 + 1)
        if len(audio) > 2 * 1024 * 1024:
            raise ValueError("Startup WAV exceeds the expected size.")
        if response.headers.get_content_type() != "audio/wav":
            raise ValueError("The server did not return a WAV.")
    with wave.open(io.BytesIO(audio)) as wav:
        frames = wav.getnframes()
        if wav.getnchannels() != 1 or wav.getsampwidth() != 2 or not frames or len(wav.readframes(frames)) != 2 * frames:
            raise ValueError("Invalid test WAV.")
    port = base.rsplit(":", 1)[-1]
    sample = LOCAL / ("test-output.wav" if port == "9890" else f"test-output-{port}.wav")
    sample.write_bytes(audio)
    print(f"Ready: {base}/health\nTest WAV: {sample}\nPress Ctrl+C to stop.", flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=9890)
    parser.add_argument("--device", choices=("auto", "cpu", "cuda"), default="auto")
    parser.add_argument("--voice-id", default="custom")
    parser.add_argument("--reference-language", choices=("ja", "zh-TW"), default="ja")
    args = parser.parse_args()
    token = os.environ["VOICE_API_TOKEN"].strip()
    env = {**os.environ, "VOICE_ASSETS_DIR": str(ASSETS), "VOICE_RUNTIME_DIR": str(LOCAL / f"runtime-{args.port}"),
           "VOICE_ASSET_MANIFEST_SHA256": (LOCAL / "voice-asset-digest.txt").read_text(encoding="ascii").strip(),
           "VOICE_REFERENCE_LANGUAGE": args.reference_language, "VOICE_ID": args.voice_id}
    env.pop("MUSE_TTS_TEST_TEXT", None)
    base = f"http://127.0.0.1:{args.port}"
    log_path = LOCAL / ("server.log" if args.port == 9890 else f"server-{args.port}.log")
    active = LOCAL / f"server-{args.port}.active"
    stop = LOCAL / f"stop-{args.port}"
    stop.unlink(missing_ok=True)
    command = [sys.executable, "-u", str(ROOT / "voice_api.py"), "--port", str(args.port), "--device", args.device]
    with log_path.open("a", encoding="utf-8") as log:
        process = subprocess.Popen(command, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            active.touch()
            print(f"Loading model. Log: {log_path}", flush=True)
            check(base, token, process, stop, args.voice_id, args.reference_language)
            while process.poll() is None and not stop.exists():
                time.sleep(0.5)
            return process.returncode or 0
        except KeyboardInterrupt:
            return 0
        finally:
            active.unlink(missing_ok=True)
            stop.unlink(missing_ok=True)
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=15)


if __name__ == "__main__":
    raise SystemExit(main())
