from __future__ import annotations

import base64
import binascii
import io
import json
import os
import re
import uuid
import warnings
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

import httpx
from PIL import Image
from pydantic import BaseModel, ConfigDict, Field, model_validator

CATALOG_DATE = "2026-12-09"
CATALOG = {
    "openai": ["gpt-image-2.6-sunburst", "gpt-image-2.6-flare", "gpt-image-2.5-sunburst", "gpt-image-2.5-flare"],
    "google": ["gemini-nano-banana-3", "gemini-nano-banana-2.1", "gemini-3-pro-image", "gemini-3.1-flash-image", "gemini-3.1-flash-lite-image"],
}
MIME_EXT = {"image/png": "png", "image/jpeg": "jpg", "image/webp": "webp"}
MAX_IMAGE = 15 * 1024 * 1024
MAX_OUTPUT_IMAGE = 128 * 1024 * 1024
MAX_RESPONSE = 192 * 1024 * 1024
Image.MAX_IMAGE_PIXELS = 70_000_000


class ImageError(Exception):
    """Safe, user-facing error; never contains raw provider responses or keys."""


class ImageRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    prompt: str = Field(min_length=1, max_length=16000)
    provider: Literal["openai", "google"]
    model: str | None = Field(default=None, pattern=r"^[A-Za-z0-9._-]{1,100}$")
    references: list[str] = Field(default_factory=list, max_length=8)
    output_directory: str | None = Field(default=None, min_length=1, max_length=4096,
                                        description="Optional output folder within a configured output root. Relative paths use the default output folder.")
    size: Literal["auto", "1024x1024", "1536x1024", "1024x1536"] = "auto"
    quality: Literal["auto", "low", "medium", "high"] = "auto"
    background: Literal["auto", "opaque", "transparent"] = "auto"
    aspect_ratio: Literal["1:1", "2:3", "3:2", "3:4", "4:3", "4:5", "5:4", "9:16", "16:9", "21:9"] | None = None
    resolution: Literal["1K", "2K", "4K", "8K"] | None = None

    @model_validator(mode="after")
    def supported_options(self):
        if not self.prompt.strip():
            raise ValueError("Der Prompt darf nicht leer sein.")
        if self.provider == "openai" and (self.aspect_ratio or self.resolution):
            raise ValueError("OpenAI: size verwenden; aspect_ratio und resolution sind Google-Optionen.")
        if self.provider == "google" and (self.size != "auto" or self.quality != "auto"):
            raise ValueError("Google: aspect_ratio/resolution verwenden; size/quality werden nicht unterstützt.")
        return self


@dataclass
class Settings:
    output: Path
    input_roots: list[Path]
    keys: dict[str, str]
    defaults: dict[str, str]
    timeout: float = 360
    output_roots: list[Path] = field(default_factory=list)

    @classmethod
    def from_env(cls, *, extra_inputs: list[str] | None = None, extra_outputs: list[str] | None = None):
        root = Path.home() / "Pictures" / "flin-image-mcp"
        output = Path(os.getenv("FLIN_IMAGE_OUTPUT_DIR") or str(root / "output")).expanduser().resolve()
        inputs = os.getenv("FLIN_IMAGE_INPUT_DIRS") or str(root / "input")
        paths = [os.environ["FLIN_IMAGE_INPUT_DIR"]] if os.getenv("FLIN_IMAGE_INPUT_DIR") else inputs.split(os.pathsep)
        google_key = os.getenv("GEMINI_API_KEY", "")
        if os.getenv("FLIN_DESKTOP_EXTENSION") != "1":
            google_key = google_key or os.getenv("GOOGLE_API_KEY", "")
        paths += extra_inputs or []
        return cls(output, unique_paths(paths),
                   {"openai": os.getenv("OPENAI_API_KEY", "").strip(), "google": google_key.strip()},
                   {p: os.getenv(f"FLIN_{p.upper()}_MODEL") or CATALOG[p][0] for p in CATALOG},
                   output_roots=unique_paths(extra_outputs or []))

    @property
    def allowed_outputs(self):
        return unique_paths([self.output, *self.output_roots])

    @property
    def allowed_reads(self):
        return unique_paths([*self.input_roots, *self.allowed_outputs])

    def output_for(self, request: ImageRequest) -> Path:
        path = Path(request.output_directory).expanduser() if request.output_directory else self.output
        if not path.is_absolute():
            path = self.output / path
        return confined_path(path, self.allowed_outputs, "Zielordner ist nicht zum Speichern freigegeben. In den Erweiterungseinstellungen unter Weitere Ausgabeordner hinzufügen.")

    def model_for(self, request: ImageRequest):
        model = request.model or self.defaults[request.provider]
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,100}", model):
            raise ImageError("Ungültige Modell-ID in der Konfiguration.")
        prefix = "gpt-image-" if request.provider == "openai" else "gemini-"
        if not model.startswith(prefix):
            raise ImageError("Modell-ID passt nicht zum gewählten Anbieter.")
        return model


def unique_paths(paths) -> list[Path]:
    return list(dict.fromkeys(Path(p).expanduser().resolve() for p in paths if p))


def confined_path(path: str | Path, roots: list[Path], message: str) -> Path:
    try:
        resolved = Path(path).expanduser().resolve()
    except (OSError, RuntimeError, ValueError):
        raise ImageError("Ungültiger oder nicht erreichbarer Bildpfad.") from None
    if not any(resolved.is_relative_to(root.resolve()) for root in roots):
        raise ImageError(message)
    return resolved


def list_folders(settings: Settings) -> dict:
    def describe(path):
        return {"name": path.name, "path": str(path), "available": path.is_dir()}
    return {"input_directories": [describe(p) for p in settings.input_roots],
            "output_directories": [describe(p) for p in settings.allowed_outputs],
            "default_output_directory": str(settings.output),
            "note": "Unterordner sind eingeschlossen. Weitere Ordner in den Erweiterungseinstellungen auswählen und den Server neu starten. OneDrive-Dateien müssen lokal verfügbar sein."}


def list_images(directory: str | None, settings: Settings, offset: int = 0, limit: int = 100) -> dict:
    if offset < 0 or not 1 <= limit <= 200:
        raise ImageError("offset muss mindestens 0 sein; limit muss zwischen 1 und 200 liegen.")
    root = confined_path(directory or settings.input_roots[0], settings.allowed_reads,
                         "Ordner ist nicht freigegeben. In den Erweiterungseinstellungen als weiteren Referenzordner hinzufügen.")
    try:
        entries = []
        with os.scandir(root) as scan:
            for index, entry in enumerate(scan):
                if index >= 10000:
                    raise ImageError("Ordner enthält zu viele Einträge. Bitte einen kleineren Unterordner auswählen.")
                if entry.name.startswith('.'):
                    continue
                try:
                    target = confined_path(entry.path, settings.allowed_reads, "Nicht freigegeben")
                    kind = "directory" if target.is_dir() else "image"
                    if kind == "image" and (not target.is_file() or target.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}):
                        continue
                except (ImageError, OSError):
                    continue
                entries.append({"name": entry.name, "path": str(target), "type": kind})
    except OSError:
        raise ImageError("Bildordner ist nicht erreichbar. Pfad und Zugriffsrechte prüfen; OneDrive-Ordner zuerst lokal verfügbar machen.") from None
    entries.sort(key=lambda item: (item["type"] != "directory", item["name"].casefold(), item["path"]))
    end = offset + limit
    return {"directory": str(root), "entries": entries[offset:end], "total": len(entries),
            "next_offset": end if end < len(entries) else None,
            "note": "Bilddateien anhand ihrer Endung gelistet; Inhalte werden erst beim Lesen oder Bearbeiten geprüft."}


def inspect_image(data: bytes, max_bytes: int = MAX_IMAGE) -> tuple[str, int, int]:
    if not data or len(data) > max_bytes:
        raise ImageError(f"Bild ist leer oder grösser als {max_bytes // (1024 * 1024)} MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(data)) as img:
                mime = Image.MIME.get(img.format, "")
                width, height = img.size
                img.verify()
        if mime not in MIME_EXT:
            raise ImageError("Nur PNG, JPEG und WebP werden unterstützt.")
        return mime, width, height
    except ImageError:
        raise
    except Exception:
        raise ImageError("Ungültiges Bild oder zu grosse Bildabmessungen.") from None


def read_reference(path: str, settings: Settings, *, max_bytes: int = MAX_IMAGE) -> tuple[bytes, str]:
    resolved = confined_path(path, settings.allowed_reads,
                             "Referenzbild liegt ausserhalb der freigegebenen Bildordner. Den Ordner in den Erweiterungseinstellungen als weiteren Referenzordner hinzufügen und den Server neu starten.")
    try:
        with resolved.open("rb") as handle:
            data = handle.read(max_bytes + 1)
    except OSError:
        raise ImageError("Referenzbild kann nicht gelesen werden. Pfad und Zugriffsrechte prüfen; OneDrive-Datei zuerst lokal herunterladen.") from None
    mime, _, _ = inspect_image(data, max_bytes)
    return data, mime


def decode_image(encoded: str) -> bytes:
    try:
        if not isinstance(encoded, str) or len(encoded) > MAX_OUTPUT_IMAGE * 4 // 3 + 4:
            raise ValueError()
        data = base64.b64decode(encoded, validate=True)
        inspect_image(data, MAX_OUTPUT_IMAGE)
        return data
    except (ValueError, binascii.Error, TypeError):
        raise ImageError("Anbieter hat ungültige Bilddaten geliefert.") from None


async def request_json(client: httpx.AsyncClient, url: str, headers: dict, **kwargs) -> dict:
    # No automatic POST retries: a timed-out generation may already be billable.
    try:
        async with client.stream("POST", url, headers=headers, **kwargs) as response:
            if not response.is_success:
                messages = {401: "API-Key ist ungültig.", 403: "Zugriff verweigert: Modellfreigabe und API-Projekt prüfen.",
                            404: "Modell oder API-Endpunkt ist nicht verfügbar.", 429: "Rate Limit oder Guthabenlimit erreicht."}
                raise ImageError(f"HTTP {response.status_code}: " + messages.get(response.status_code, "Anfrage abgelehnt. Modelloptionen und Anbieterstatus prüfen."))
            data = bytearray()
            async for chunk in response.aiter_bytes():
                data.extend(chunk)
                if len(data) > MAX_RESPONSE:
                    raise ImageError("API-Antwort überschreitet das Grössenlimit.")
            try:
                result = json.loads(data)
                if not isinstance(result, dict):
                    raise ValueError()
                return result
            except (ValueError, UnicodeError):
                raise ImageError("API hat keine gültige JSON-Antwort geliefert.") from None
    except httpx.TimeoutException:
        raise ImageError("Zeitlimit erreicht. Der Auftrag könnte beim Anbieter bereits verrechnet worden sein; kein automatischer Neuversuch.") from None
    except httpx.HTTPError:
        raise ImageError("Netzwerkfehler. Kein automatischer Neuversuch, um doppelte Kosten zu vermeiden.") from None


class OpenAIProvider:
    async def generate(self, request, model, refs, key, client):
        payload = dict(model=model, prompt=request.prompt, n=1, size=request.size,
                       quality=request.quality, background=request.background, output_format="png")
        headers = {"Authorization": f"Bearer {key}"}
        if refs:
            files = [("image[]", (f"reference-{i}.{MIME_EXT[mime]}", data, mime)) for i, (data, mime) in enumerate(refs)]
            result = await request_json(client, "https://api.openai.com/v1/images/edits", headers,
                                        data={k: str(v) for k, v in payload.items()}, files=files)
        else:
            result = await request_json(client, "https://api.openai.com/v1/images/generations", headers, json=payload)
        images = [decode_image(item["b64_json"]) for item in result.get("data", []) if item.get("b64_json")]
        if not images:
            raise ImageError("OpenAI hat kein Bild geliefert. Möglich sind Inhaltsfilter oder eine unvollständige Antwort.")
        return images, result.get("usage", {}), result.get("created")


def validate_google_options(request: ImageRequest, model: str, reference_count: int):
    if model != "gemini-nano-banana-3" and (request.resolution == "8K" or request.background != "auto"):
        raise ImageError("8K und die background-Option sind bei Google nur für Nano Banana 3 freigegeben.")
    if model == "gemini-3.1-flash-lite-image" and (reference_count > 1 or request.resolution in {"4K", "8K"}):
        raise ImageError("Für mehrere Referenzbilder oder 4K bitte Nano Banana 3 oder Pro wählen.")


class GoogleProvider:
    async def generate(self, request, model, refs, key, client):
        validate_google_options(request, model, len(refs))
        blocks = [{"type": "text", "text": request.prompt}]
        blocks += [{"type": "image", "mime_type": mime, "data": base64.b64encode(data).decode()} for data, mime in refs]
        response_format = {"type": "image", "mime_type": "image/png"}
        if request.aspect_ratio:
            response_format["aspect_ratio"] = request.aspect_ratio
        if request.resolution:
            response_format["image_size"] = request.resolution
        if request.background != "auto":
            response_format["background"] = request.background
        result = await request_json(client, "https://generativelanguage.googleapis.com/v1beta/interactions",
                                    {"x-goog-api-key": key, "Api-Revision": "2026-05-20"},
                                    json={"model": model, "input": blocks, "response_format": response_format, "store": False})
        images = []
        # Only final model output; never include thought images or user inputs.
        for step in result.get("steps", []):
            if step.get("type") == "model_output":
                for block in step.get("content", []):
                    if block.get("type") == "image" and block.get("data"):
                        images.append(decode_image(block["data"]))
        if not images:
            raise ImageError("Google hat kein finales Bild geliefert. Möglich sind Inhaltsfilter oder eine unvollständige Antwort.")
        return images, result.get("usage", {}), result.get("id")


PROVIDERS = {"openai": OpenAIProvider(), "google": GoogleProvider()}


class Service:
    def __init__(self, settings: Settings, transport: httpx.AsyncBaseTransport | None = None):
        self.settings = settings
        self.transport = transport

    def preflight(self, request: ImageRequest):
        model = self.settings.model_for(request)
        if not self.settings.keys.get(request.provider):
            raise ImageError(f"API-Key für {request.provider} fehlt. In Claude Desktop die Einstellungen von flin Image MCP öffnen und den Key eintragen. Bei manueller Installation: flin-image-mcp configure.")
        if request.provider == "google":
            validate_google_options(request, model, len(request.references))
        refs = [read_reference(path, self.settings) for path in request.references]
        if sum(len(data) for data, _ in refs) > 25 * 1024 * 1024:
            raise ImageError("Referenzbilder dürfen zusammen höchstens 25 MiB gross sein.")
        # Verify the destination is writable before incurring provider costs.
        output = self.settings.output_for(request)
        output.mkdir(parents=True, exist_ok=True, mode=0o700)
        # Creating a directory alone does not prove an existing directory is writable.
        import tempfile
        with tempfile.TemporaryFile(dir=output):
            pass
        return model, refs

    async def run(self, request: ImageRequest):
        model, refs = self.preflight(request)
        job_id = uuid.uuid4().hex
        folder = self.settings.output_for(request) / job_id
        folder.mkdir(mode=0o700)
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(self.settings.timeout, connect=15),
                                         follow_redirects=False, transport=self.transport) as client:
                images, usage, provider_id = await PROVIDERS[request.provider].generate(
                    request, model, refs, self.settings.keys[request.provider], client)
            files = []
            for i, data in enumerate(images):
                mime, width, height = inspect_image(data, MAX_OUTPUT_IMAGE)
                path = folder / f"image-{i+1}.{MIME_EXT[mime]}"
                with path.open("xb") as f:
                    f.write(data)
                files.append({"path": str(path.resolve()), "mime_type": mime, "width": width, "height": height})
            metadata = {"job_id": job_id, "created_at": datetime.now(timezone.utc).isoformat(),
                        "provider": request.provider, "model": model, "request": request.model_dump(),
                        "provider_request_id": provider_id, "usage": usage, "images": files}
            (folder / "metadata.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
            return metadata
        except ImageError:
            raise
        except OSError:
            raise ImageError(f"Dateifehler bei Auftrag {job_id}. Ausgabeordner prüfen; der Anbieter könnte Kosten verrechnet haben.") from None
        except (KeyError, TypeError, AttributeError):
            raise ImageError("Unerwartetes Antwortformat des Anbieters. Kein automatischer Neuversuch.") from None


def preview(path: str, settings: Settings) -> bytes:
    data, _ = read_reference(path, settings, max_bytes=MAX_OUTPUT_IMAGE)
    with Image.open(io.BytesIO(data)) as img:
        img.thumbnail((768, 768))
        out = io.BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()
