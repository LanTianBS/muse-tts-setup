import tempfile
import unittest
from pathlib import Path
from threading import Event

import numpy as np
from fastapi.testclient import TestClient

from voice_api import create_app, load_token
from unittest.mock import patch
from voice_assets import REQUIRED, digest, verify_assets
from request_guard import MAX_BODY_BYTES


class SecurityTests(unittest.TestCase):
    def test_api_boundary(self):
        ready = Event()

        class Pipeline:
            def run(self, settings):
                self.asserted = settings
                yield 32000, np.ones(3200, dtype=np.int16)

        pipeline = Pipeline()

        def load():
            ready.set()
            return pipeline

        token = b"t" * 43
        app = create_app(load, token, {"sweet": (Path("trusted.wav"), "reference", "all_ja")})
        headers = {"Authorization": "Bearer " + token.decode(), "Content-Type": "application/json"}
        with TestClient(app) as client:
            self.assertTrue(ready.wait(3))
            self.assertEqual(client.post("/tts", content=b"not JSON").status_code, 401)
            self.assertEqual(client.post("/tts", headers=headers, content=b" " * (MAX_BODY_BYTES + 1)).status_code, 413)
            self.assertEqual(client.post("/tts", headers=headers, content=iter([b" " * 10000, b" " * 10000])).status_code, 413)
            compressed = {**headers, "Content-Encoding": "gzip"}
            self.assertEqual(client.post("/tts", headers=compressed, content=b"{}" ).status_code, 415)
            self.assertEqual(client.post("/tts", headers=headers, json={"text":" "}).status_code, 400)
            duplicated = [*headers.items(), ("Authorization", headers["Authorization"])]
            self.assertEqual(client.post("/tts", headers=duplicated, json={"text": "こんにちは"}).status_code, 401)
            self.assertEqual(client.post("/tts", headers=headers, content=b'{"text":"\xff"}').status_code, 400)
            self.assertEqual(client.post("/tts", headers=headers, content=b"[" * 2000 + b"]" * 2000).status_code, 400)
            self.assertEqual(client.post("/tts", headers=headers, content=b'{"text":"\\ud800"}').status_code, 400)
            self.assertEqual(client.get("/docs").status_code, 404)
            self.assertEqual(client.get("/health").json()["voice"], "custom")
            response = client.post("/tts", headers=headers, json={"text":"こんにちは", "emotion":"drunk", "ref_audio_path":"ignored"})
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.headers["content-type"], "audio/wav")
            self.assertEqual(response.headers["x-audio-duration-ms"], "100")
            self.assertEqual(pipeline.asserted["ref_audio_path"], "trusted.wav")

    def test_token_must_be_printable_ascii(self):
        for token in ("a" * 31, "a" * 32 + "\x01", "a" * 257):
            with self.subTest(length=len(token)), patch.dict("os.environ", {"VOICE_API_TOKEN": token}):
                with self.assertRaises(ValueError):
                    load_token()

    def test_manifest_rejects_changed_weights(self):
        import json

        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            for name in REQUIRED:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b"fixture")
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({name: digest(root / name) for name in REQUIRED}), encoding="utf-8")
            fingerprint = digest(manifest)
            verify_assets(root, fingerprint)
            with self.assertRaisesRegex(ValueError, "manifest digest"):
                verify_assets(root, "0" * 64)
            (root / "gpt.ckpt").write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                verify_assets(root, fingerprint)
