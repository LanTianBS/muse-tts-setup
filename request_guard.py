"""Authenticate and bound request bodies before FastAPI parses JSON."""

import json
import secrets

from anyio import fail_after
from starlette.responses import JSONResponse


MAX_BODY_BYTES = 16_384


class RequestGuard:
    def __init__(self, app, token):
        self.app = app
        self.token = token

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or scope["path"] != "/tts" or scope["method"] != "POST":
            await self.app(scope, receive, send)
            return

        async def reject(status, code, message, headers=None):
            response = JSONResponse({"error": {"code": code, "message": message}}, status, headers=headers)
            await response(scope, receive, send)

        headers = scope["headers"]
        auth = [value for key, value in headers if key == b"authorization"]
        scheme, _, credential = (auth[0] if len(auth) == 1 else b"").partition(b" ")
        if scheme.lower() != b"bearer" or not secrets.compare_digest(credential, self.token):
            await reject(401, "unauthorized", "A valid API token is required.", {"WWW-Authenticate": "Bearer"})
            return

        content_types = [value.split(b";", 1)[0].strip().lower() for key, value in headers if key == b"content-type"]
        if content_types != [b"application/json"] or any(key == b"content-encoding" for key, _ in headers):
            await reject(415, "unsupported_media_type", "Send an uncompressed application/json body.")
            return

        lengths = [value for key, value in headers if key == b"content-length"]
        if lengths and (len(lengths) != 1 or len(lengths[0]) > 20 or not lengths[0].isdigit()):
            await reject(400, "invalid_request", "Invalid Content-Length.")
            return
        if lengths and int(lengths[0]) > MAX_BODY_BYTES:
            await reject(413, "body_too_large", "Request body exceeds 16 KiB.")
            return

        body = bytearray()
        try:
            with fail_after(5):
                while True:
                    message = await receive()
                    if message["type"] == "http.disconnect":
                        return
                    chunk = message.get("body", b"")
                    if len(body) + len(chunk) > MAX_BODY_BYTES:
                        await reject(413, "body_too_large", "Request body exceeds 16 KiB.")
                        return
                    body.extend(chunk)
                    if not message.get("more_body"):
                        break
        except TimeoutError:
            await reject(408, "body_timeout", "Request body was not received in time.")
            return

        try:
            # Enforce the transport encoding and contain malformed or deeply nested JSON.
            json.loads(body.decode("utf-8"))
        except (ValueError, RecursionError):
            await reject(400, "invalid_request", "Send valid UTF-8 JSON.")
            return

        replayed = False

        async def bounded_receive():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, bounded_receive, send)
