import asyncio
import base64
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest

import httpx
from PIL import Image
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from pydantic import ValidationError

from flin_image_mcp.core import ImageError, ImageRequest, Service, Settings, read_reference
from flin_image_mcp.server import create_server


def png():
    out = io.BytesIO()
    Image.new("RGB", (32, 24), "purple").save(out, "PNG")
    return out.getvalue()


class ServiceTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.input = self.root / "input"
        self.input.mkdir()
        self.image = self.input / "reference.png"
        self.image.write_bytes(png())
        self.settings = Settings(self.root / "output", [self.input],
                                 {"openai": "fake-secret-openai", "google": "fake-secret-google"},
                                 {"openai": "gpt-image-2.6-sunburst", "google": "gemini-nano-banana-2.1"})
        self.calls = []

    def tearDown(self):
        self.temp.cleanup()

    def service(self, handler):
        def wrapped(request):
            self.calls.append(request)
            return handler(request)
        return Service(self.settings, httpx.MockTransport(wrapped))

    def success(self, request):
        encoded = base64.b64encode(png()).decode()
        if request.url.host == "api.openai.com":
            return httpx.Response(200, json={"data": [{"b64_json": encoded}], "usage": {"total_tokens": 42}})
        return httpx.Response(200, json={"id": "interaction-test", "steps": [
            {"type": "thought", "content": [{"type": "image", "data": "invalid-thought-data"}]},
            {"type": "model_output", "content": [{"type": "image", "mime_type": "image/png", "data": encoded}]}]})

    async def test_openai_generation_saved_with_usage(self):
        result = await self.service(self.success).run(ImageRequest(provider="openai", prompt="Alps", background="transparent"))
        payload = json.loads(self.calls[0].content)
        self.assertEqual(payload["background"], "transparent")
        self.assertEqual(payload["model"], "gpt-image-2.6-sunburst")
        self.assertEqual(result["usage"]["total_tokens"], 42)
        path = Path(result["images"][0]["path"])
        self.assertEqual(path.read_bytes(), png())
        self.assertNotIn("fake-secret", (path.parent / "metadata.json").read_text())

    async def test_openai_edit_multipart(self):
        await self.service(self.success).run(ImageRequest(provider="openai", prompt="Edit", references=[str(self.image)]))
        request = self.calls[0]
        self.assertEqual(request.url.path, "/v1/images/edits")
        self.assertIn('name="image[]"', request.content.decode("latin1"))
        self.assertIn(png(), request.content)

    async def test_google_reference_and_options_and_thought_filter(self):
        result = await self.service(self.success).run(ImageRequest(provider="google", prompt="Edit", references=[str(self.image)], aspect_ratio="16:9", resolution="2K"))
        request = self.calls[0]
        payload = json.loads(request.content)
        self.assertEqual(request.url.path, "/v1beta/interactions")
        self.assertNotIn("key", str(request.url))
        self.assertEqual(request.headers["Api-Revision"], "2026-05-20")
        self.assertFalse(payload["store"])
        self.assertEqual(payload["response_format"]["image_size"], "2K")
        self.assertEqual(payload["input"][1]["mime_type"], "image/png")
        self.assertEqual(len(result["images"]), 1)

    async def test_missing_key_prevents_request(self):
        self.settings.keys["google"] = ""
        with self.assertRaisesRegex(ImageError, "API-Key"):
            await self.service(self.success).run(ImageRequest(provider="google", prompt="Alps"))
        self.assertFalse(self.calls)

    async def test_http_failure_redacted_no_retry(self):
        for code in [401, 403, 404, 429, 500, 302]:
            self.calls.clear()
            service = self.service(lambda r: httpx.Response(code, text="fake-secret-openai confidential prompt", headers={"Location": "https://elsewhere.invalid/"}))
            with self.assertRaises(ImageError) as caught:
                await service.run(ImageRequest(provider="openai", prompt="Alps"))
            self.assertNotIn("fake-secret", str(caught.exception))
            self.assertEqual(len(self.calls), 1)

    async def test_timeout_no_retry(self):
        def timeout(request):
            raise httpx.ReadTimeout("fake-secret", request=request)
        with self.assertRaisesRegex(ImageError, "kein automatischer Neuversuch"):
            await self.service(timeout).run(ImageRequest(provider="openai", prompt="Alps"))
        self.assertEqual(len(self.calls), 1)

    async def test_no_image_and_invalid_base64(self):
        for response in [{"data": []}, {"data": [{"b64_json": "not-valid"}]}, {"data": [{"b64_json": base64.b64encode(b"not an image").decode()}]}]:
            with self.assertRaises(ImageError):
                await self.service(lambda r: httpx.Response(200, json=response)).run(ImageRequest(provider="openai", prompt="Alps"))

    async def test_paths_traversal_symlink_and_disguised_file(self):
        outside = self.root / "secret.png"
        outside.write_bytes(png())
        link = self.input / "link.png"
        link.symlink_to(outside)
        for path in [str(outside), str(self.input / ".." / "secret.png"), str(link)]:
            with self.assertRaises(ImageError):
                read_reference(path, self.settings)
        self.image.write_text("not an image")
        with self.assertRaises(ImageError):
            read_reference(str(self.image), self.settings)

    async def test_invalid_options_and_models(self):
        for fields in [{"provider": "google", "quality": "high"}, {"provider": "openai", "aspect_ratio": "16:9"},
                       {"provider": "google", "model": "../models"}, {"provider": "openai", "unknown": 1}]:
            with self.assertRaises(ValidationError):
                ImageRequest(prompt="Alps", **fields)
        with self.assertRaises(ImageError):
            await self.service(self.success).run(ImageRequest(provider="google", model="gpt-image-2.6-flare", prompt="Alps"))
        self.assertFalse(self.calls)

    async def test_compare_partial_success(self):
        def response(request):
            return self.success(request) if request.url.host == "api.openai.com" else httpx.Response(429)
        server = create_server(self.settings, self.service(response))
        result = await server.call_tool("compare_images", {"prompt": "Shared Alps", "selections": [
            {"provider": "openai", "prompt": "ignored"}, {"provider": "google", "prompt": "ignored"}]})
        # FastMCP.call_tool returns the raw CallToolResult for tools that declare it.
        self.assertFalse(result.isError)
        self.assertTrue(result.structuredContent["results"][0]["success"])
        self.assertFalse(result.structuredContent["results"][1]["success"])
        self.assertEqual(json.loads(self.calls[0].content)["prompt"], "Shared Alps")

    async def test_compare_preflight_no_partial_spending(self):
        self.settings.keys["google"] = ""
        server = create_server(self.settings, self.service(self.success))
        result = await server.call_tool("compare_images", {"prompt": "Alps", "selections": [
            {"provider": "openai", "prompt": "x"}, {"provider": "google", "prompt": "x"}]})
        self.assertTrue(result.isError)
        self.assertFalse(self.calls)

    async def test_edit_requires_references_and_read_is_confined(self):
        server = create_server(self.settings, self.service(self.success))
        result = await server.call_tool("edit_image", {"request": {"provider": "openai", "prompt": "Alps"}})
        self.assertTrue(result.isError)
        result = await server.call_tool("read_image", {"path": str(self.root / "secret.png")})
        self.assertTrue(result.isError)
        self.assertFalse(self.calls)

    async def test_real_stdio_handshake_and_tool_validation(self):
        env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1] / "src"), OPENAI_API_KEY="", GEMINI_API_KEY="", GOOGLE_API_KEY="")
        params = StdioServerParameters(command=sys.executable, args=["-m", "flin_image_mcp"], env=env)
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as client:
                initialized = await client.initialize()
                self.assertEqual(initialized.serverInfo.name, "flin-image-mcp")
                listed = await client.list_tools()
                self.assertEqual(len(listed.tools), 5)
                result = await client.call_tool("list_image_models", {})
                self.assertFalse(result.isError)
                self.assertNotIn("fake-secret", result.model_dump_json())
                invalid = await client.call_tool("generate_image", {"request": {"provider": "unknown", "prompt": "Alps"}})
                self.assertTrue(invalid.isError)


if __name__ == "__main__":
    unittest.main()
