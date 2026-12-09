from __future__ import annotations

import argparse
import asyncio
import getpass
import json
import logging
import os
import sys
from pathlib import Path

from dotenv import load_dotenv, set_key
from mcp.server.fastmcp import FastMCP
from mcp.types import CallToolResult, ImageContent, TextContent, ToolAnnotations

from . import __version__
from .core import CATALOG, CATALOG_DATE, ImageError, ImageRequest, Service, Settings, preview

CONFIG_FILE = Path.home() / ".config" / "flin-image-mcp" / "keys.env"


def result_content(result: dict, settings: Settings) -> CallToolResult:
    import base64
    content = [TextContent(type="text", text=json.dumps(result, ensure_ascii=False))]
    for item in result.get("images", [])[:4]:
        try:
            content.append(ImageContent(type="image", data=base64.b64encode(preview(item["path"], settings)).decode(), mimeType="image/png"))
        except ImageError:
            content.append(TextContent(type="text", text="Vorschau nicht verfügbar; Originalpfad steht im Ergebnis."))
    return CallToolResult(content=content, structuredContent=result)


def error_result(error: Exception) -> CallToolResult:
    return CallToolResult(isError=True, content=[TextContent(type="text", text=str(error))])


def create_server(settings: Settings | None = None, service: Service | None = None) -> FastMCP:
    settings = settings or Settings.from_env()
    service = service or Service(settings)
    server = FastMCP("flin-image-mcp", log_level="WARNING", instructions=(
        "Generate and edit images with OpenAI or Google. Call list_image_models first. "
        "Provider requests incur costs. compare_images sends one request per selection. "
        "Choose a provider explicitly; never silently switch providers after failure. "
        "Images and prompts are sent to the selected provider. Reference files must be in the configured input folders. "
        "Use read_image to review outputs. Original files are local to the MCP server machine. "
        "After timeout, do not retry automatically. Set client tool timeout to at least 420 seconds."))
    local_read = ToolAnnotations(readOnlyHint=True, openWorldHint=False)
    generation = ToolAnnotations(readOnlyHint=False, destructiveHint=False, idempotentHint=False, openWorldHint=True)
    # Serialize provider work to keep accidental concurrent client requests bounded.
    semaphore = asyncio.Semaphore(2)

    @server.tool(annotations=local_read)
    def list_image_models() -> dict:
        """List bundled model IDs, provider configuration and supported options. Does not check account access online."""
        return {"server_version": __version__, "catalog_checked": CATALOG_DATE, "live_access_checked": False,
                "providers": {p: {"key_configured": bool(settings.keys.get(p)), "default": settings.defaults[p], "models": ids}
                              for p, ids in CATALOG.items()},
                "options": {"openai": {"size": ["auto", "1024x1024", "1536x1024", "1024x1536"],
                                        "quality": ["auto", "low", "medium", "high"], "background": ["auto", "opaque", "transparent"]},
                            "google": {"aspect_ratio": ["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"],
                                       "resolution": ["1K", "2K", "4K", "8K"],
                                       "nano_banana_3_only": {"resolution": ["8K"], "background": ["auto", "opaque", "transparent"]}, "lite_limit": "one reference; no 4K in this adapter"}},
                "input_directories": [str(p) for p in settings.input_roots], "output_directory": str(settings.output),
                "note": "Explicit new model IDs are accepted, but API compatibility and account access are not guaranteed. One provider request per generation."}

    @server.tool(annotations=generation)
    async def generate_image(request: ImageRequest) -> CallToolResult:
        """Generate one image request. With references, uses image editing. OpenAI: size/quality/background. Google: aspect_ratio/resolution; Nano Banana 3 also supports 8K and background."""
        try:
            async with semaphore:
                return result_content(await service.run(request), settings)
        except (ImageError, OSError) as exc:
            return error_result(exc if isinstance(exc, ImageError) else ImageError("Bildordner kann nicht angelegt oder beschrieben werden."))

    @server.tool(annotations=generation)
    async def edit_image(request: ImageRequest) -> CallToolResult:
        """Edit an image or combine references. Supply at least one local image path in request.references."""
        if not request.references:
            return error_result(ImageError("edit_image benötigt mindestens ein Referenzbild."))
        return await generate_image(request)

    @server.tool(annotations=generation)
    async def compare_images(prompt: str, selections: list[ImageRequest]) -> CallToolResult:
        """Compare 2–4 explicit model selections. Each selection is an ImageRequest; its prompt is replaced by the shared prompt. Each incurs provider costs. Keeps partial successes."""
        if not 2 <= len(selections) <= 4:
            return error_result(ImageError("Für den Vergleich 2 bis 4 Modelle wählen."))
        try:
            requests = [ImageRequest.model_validate({**selection.model_dump(), "prompt": prompt}) for selection in selections]
            # Validate ALL keys and files before the first billable request.
            for req in requests:
                service.preflight(req)
        except (ImageError, ValueError, OSError) as exc:
            return error_result(exc if isinstance(exc, ImageError) else ImageError("Ungültige Vergleichsanfrage oder nicht verfügbarer Bildordner."))
        results = []
        content = []
        for req in requests:
            result = await generate_image(req)
            content.extend(result.content)
            results.append({"provider": req.provider, "model": settings.model_for(req), "success": not result.isError,
                            "result": result.structuredContent if not result.isError else result.content[0].text})
        return CallToolResult(content=content, structuredContent={"results": results}, isError=all(not r["success"] for r in results))

    @server.tool(annotations=local_read)
    def read_image(path: str) -> CallToolResult:
        """Show a bounded preview of a local image in the permitted input/output folders. Original stays unchanged."""
        try:
            import base64
            return CallToolResult(content=[ImageContent(type="image", mimeType="image/png",
                                                        data=base64.b64encode(preview(path, settings)).decode())])
        except (ImageError, OSError) as exc:
            return error_result(exc if isinstance(exc, ImageError) else ImageError("Bild kann nicht gelesen werden."))

    return server


def configure():
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if not CONFIG_FILE.exists():
        CONFIG_FILE.touch(mode=0o600)
    CONFIG_FILE.chmod(0o600)
    print("API-Keys werden lokal gespeichert. Leere Eingabe behält bestehende Werte bei.")
    for name in ("OPENAI_API_KEY", "GEMINI_API_KEY"):
        value = getpass.getpass(f"{name} (optional): ").strip()
        if value:
            set_key(str(CONFIG_FILE), name, value)
    settings = Settings.from_env()
    for path in [*settings.input_roots, settings.output]:
        path.mkdir(parents=True, exist_ok=True, mode=0o700)
    print("Einrichtung gespeichert. Claude-Konfiguration anzeigen: flin-image-mcp desktop-config")


def main():
    parser = argparse.ArgumentParser(description="flin image MCP – OpenAI und Google")
    parser.add_argument("command", nargs="?", choices=["serve", "configure", "desktop-config", "status"], default="serve")
    args = parser.parse_args()
    if os.getenv("FLIN_DESKTOP_EXTENSION") != "1":
        load_dotenv(CONFIG_FILE, override=False)
    if args.command == "configure":
        configure()
    elif args.command == "desktop-config":
        print(json.dumps({"mcpServers": {"flin-image": {"command": sys.executable, "args": ["-m", "flin_image_mcp"]}}}, indent=2))
    elif args.command == "status":
        settings = Settings.from_env()
        print(json.dumps({"server_version": __version__, "keys_configured": {p: bool(k) for p, k in settings.keys.items()},
                          "models": settings.defaults, "input_directories": [str(p) for p in settings.input_roots],
                          "output_directory": str(settings.output), "live_api_test": False}, indent=2))
    else:
        # SDK and HTTP messages never belong on stdout: it carries MCP JSON-RPC.
        logging.basicConfig(level=logging.WARNING, stream=sys.stderr)
        logging.getLogger("httpx").setLevel(logging.WARNING)
        create_server().run(transport="stdio")


if __name__ == "__main__":
    main()
