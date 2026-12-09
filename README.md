# flin Image MCP · 0.4.0

Installierbare Erweiterung für Claude Desktop: Bilder mit OpenAI und Google erzeugen, bearbeiten und Modelle vergleichen.

## Download

[Aktuellen Claude-Desktop-Installer herunterladen](https://github.com/flin-agency/flin-image-mcp/releases/latest) · [PyPI](https://pypi.org/project/flin-image-mcp/)

## Installation in Claude Desktop

1. Die Datei `flin-image-mcp-v0.4.0.mcpb` mit Claude Desktop öffnen und installieren.
2. OpenAI- und/oder Google-API-Key in den Erweiterungseinstellungen einfügen.
3. Standardordner auswählen. Unter **Weitere Referenzordner** und **Weitere Ausgabeordner** bei Bedarf mehrere Ordner hinzufügen, speichern und die Erweiterung aktivieren.

Claude richtet Python und Abhängigkeiten automatisch ein. Ein Anbieter genügt. Kein Terminal und keine manuelle JSON-Konfiguration nötig. Internetzugang bei jedem Serverstart für die Update-Prüfung erforderlich. Benötigt eine aktuelle Claude-Desktop-Version mit MCPB-0.4-/UV-Unterstützung.

Detaillierte Anleitung und alternativer Weg über die Einstellungen: [INSTALLATION.md](INSTALLATION.md).

In der Desktop-Erweiterung verwaltet Claude die als sensibel markierten API-Keys. Der Server liest keine alte `keys.env` und schreibt selbst keine Schlüsseldatei. Leere Key-Felder deaktivieren den jeweiligen Anbieter. Die bestehende CLI-Einrichtung bleibt optional für Entwickler:innen verfügbar.

## Automatische Updates

Ab Installer **0.3.0** startet Claude den Server über `uv tool run flin-image-mcp@latest`. Bei jedem Serverstart prüft uv PyPI auf die neueste stabile Version und verwendet sie. Ein laufender Bildauftrag wird dadurch nicht unterbrochen; ein Neustart der Erweiterung oder von Claude aktiviert eine neue Serverversion. Internetzugang ist erforderlich; ein Start bei PyPI-/Netzwerkausfällen ist nicht garantiert.

**Bestehende Installationen 0.2.x müssen einmal den neuen Installer installieren.** Danach kommen Server- und Modellkatalog-Updates über PyPI. Neue Einstellungsfelder oder Änderungen am Installer selbst benötigen weiterhin eine neue MCPB-Datei. Die in Claude angezeigte Erweiterungsversion kann deshalb von der laufenden Serverversion abweichen; `list_image_models` zeigt `server_version`.

Optional ohne Installer: `uvx flin-image-mcp@latest` startet den aktuellen Server. `pip install --upgrade flin-image-mcp` aktualisiert eine manuelle Python-Installation einmalig.

### Releases für Maintainer:innen

Der bereits konfigurierte PyPI Trusted Publisher verweist auf `flin-agency/flin-image-mcp` und **`release.yml`**, ohne festgelegtes Environment. Der Workflow nutzt OIDC und benötigt kein dauerhaftes PyPI-Token.

1. Versionsnummer in `pyproject.toml`, `src/flin_image_mcp/__init__.py` und `manifest.json` erhöhen, `uv lock` ausführen und Changelog aktualisieren.
2. Änderungen nach `main` übernehmen. GitHub testet Linux, macOS und Windows, baut Wheel, Source-Archiv und Installer und prüft die MCP-Kommunikation des gebauten Wheels.
3. Eine noch nicht publizierte Version wird automatisch auf PyPI veröffentlicht. Anschliessend entsteht ein GitHub-Release mit Versions-Tag und Downloads. Bereits publizierte Versionsnummern werden übersprungen und nicht überschrieben.

Pull Requests führen nur Tests und Builds aus. Ein fehlgeschlagener Lauf lässt sich unter GitHub Actions erneut starten; `workflow_dispatch` steht ebenfalls bereit. Neue Modellversionen müssen weiterhin bewusst integriert und getestet werden; PyPI verteilt die freigegebenen Serverupdates.

## Modelle

Katalog anhand offizieller Dokumentation geprüft am **9. Dezember 2026**. Die API-Freigabe im eigenen Konto ist separat zu prüfen.

| Anbieter | Enthaltene Modell-IDs | Standard |
| --- | --- | --- |
| OpenAI | `gpt-image-2.6-sunburst`, `gpt-image-2.6-flare`, `gpt-image-2.5-sunburst`, `gpt-image-2.5-flare` | `gpt-image-2.6-sunburst` |
| Google | `gemini-nano-banana-3`, `gemini-nano-banana-2.1`, `gemini-3-pro-image`, `gemini-3.1-flash-image`, `gemini-3.1-flash-lite-image` | `gemini-nano-banana-3` |

Weitere Modell-IDs derselben Familien können explizit angegeben werden. Der Server installiert oder recherchiert neue Modelle nicht automatisch; er sendet die gewählte ID an den jeweiligen Anbieter. Neue Modelle müssen denselben API-Vertrag unterstützen. Der Katalog ist keine Live-Abfrage der Kontoberechtigungen.

## Werkzeuge

| Tool | Funktion |
| --- | --- |
| `list_image_models` | Modellkatalog, konfigurierte Anbieter, Optionen und Bildordner anzeigen; keine API-Kosten |
| `generate_image` | Ein Bildgenerierungsauftrag; mit Referenzbildern wird die Bearbeitungs-API verwendet |
| `edit_image` | Ein oder mehrere Referenzbilder bearbeiten oder kombinieren |
| `compare_images` | Gemeinsamen Prompt mit 2–4 ausdrücklich gewählten Modellen ausführen; ein kostenpflichtiger Auftrag pro Auswahl |
| `list_image_folders` | Freigegebene Ordner mit Namen, Pfaden und lokaler Verfügbarkeit anzeigen |
| `list_reference_images` | Bilder und Unterordner durchsuchen; seitenweise, ohne Upload oder Anbieteraufruf |
| `read_image` | Vorschau einer lokalen Bilddatei aus einem freigegebenen Ordner anzeigen |

Beispiele im Chat:

- «Erstelle mit Google Nano Banana 3 ein warmes Editorial-Bild eines Zürcher Cafés im Format 16:9 mit 2K.»
- «Erstelle mit OpenAI Sunburst ein quadratisches Produktbild mit transparentem Hintergrund.»
- «Vergleiche OpenAI Flare und Google Nano Banana 3 mit demselben Prompt: Schweizer Bergbahn im Abendlicht.»
- «Bearbeite dieses Bild mit Google: [absoluter Bildpfad]. Verändere nur den Hintergrund.»

Exakte Tool-Aufrufe stehen in `examples/requests.json`. `generate_image` und `edit_image` nehmen ein Objekt namens `request` entgegen. Bei `compare_images` überschreibt `prompt` die Prompts in `selections`.

## Mehrere Bildordner verwenden

Ab Installer **0.4.0** kannst du zusätzlich zum bisherigen Standardordner mehrere Referenz- und Ausgabeordner über die Ordnerauswahl hinzufügen. Bestehende Standardordner und API-Key-Felder behalten ihre Einstellungsnamen. Für die neuen Auswahlfelder ist einmal der neue Installer nötig; Serverupdates allein ergänzen die Claude-Oberfläche nicht.

- **Weitere Referenzordner:** zum Beispiel Character Sheets, Produktbilder und Markenmaterial. Alle Unterordner sind eingeschlossen. Ein Projektordner als Freigabe genügt für seine Unterordner.
- **Weitere Ausgabeordner:** zusätzliche Speicherziele. Referenzordner sind dadurch nicht automatisch als Speicherziele freigegeben.
- **Im Chat:** «Zeige meine Bildordner», «Welche Bilder liegen in Character Sheets?» oder «Verwende das Profilbild aus Character Sheets und speichere im Ausgabeordner unter LinkedIn/Dezember.» Claude verwendet dafür `list_image_folders` und `list_reference_images`.
- **Pro Auftrag:** `request.output_directory` wählt einen freigegebenen Ausgabeordner oder einen Unterordner. Relative Pfade beziehen sich auf das Standardziel. Ohne Angabe bleibt das Standardziel erhalten. Jeder Auftrag erhält dort weiterhin einen eigenen Unterordner.

Ordnerpfade werden einzeln übergeben. Leerzeichen, Umlaute, eckige Klammern und plattformspezifische Listentrennzeichen bleiben Teil des Pfads. Bei OneDrive müssen Ordner und Dateien auf dem Computer des MCP-Servers verfügbar sein. Das Auflisten prüft Dateiendungen; das Lesen und Bearbeiten prüft zusätzlich die Bilddaten. Nicht erreichbare Ordner werden als solche angezeigt.

Nach Änderungen an den Freigaben speichern und die Erweiterung neu starten. Der Server kann seine eigenen Ordnerrechte nicht im Chat erweitern. Pfade ausserhalb der freigegebenen Ordner sowie dorthin führende Symlinks werden abgewiesen. Ein unzulässiges oder nicht beschreibbares Ausgabeziel wird vor dem Anbieteraufruf erkannt, auch bei Modellvergleichen.

CLI-Beispiel mit zusätzlichen Ordnern (jede Auswahl ein eigenes Argument):

```bash
flin-image-mcp serve --input-directories '/path/Character Sheets' '/path/Brand Assets' --output-directories '/path/Project Exports'
```

## Referenzbilder und Ausgabe

Standard-Eingabeordner: `~/Pictures/flin-image-mcp/input`.

Standard-Ausgabeordner: `~/Pictures/flin-image-mcp/output`.

Referenzbilder zuerst in den Eingabeordner kopieren. Eigene Ausgabebilder sind ebenfalls als Referenz erlaubt. Ein im Chat hochgeladenes Bild ist nicht automatisch auf dem Computer des MCP-Servers verfügbar.

Unterstützt werden PNG, JPEG und WebP, für Referenzuploads maximal 15 MiB pro Bild, insgesamt 25 MiB und 8 Referenzen pro Auftrag. Ausgabebilder und lokale Vorschauen dürfen bis zu 128 MiB und 70 Megapixel gross sein; API-Antworten sind auf 192 MiB begrenzt. Grössere Ausgaben müssen vor der Wiederverwendung als Referenz verkleinert werden. Der Lite-Adapter beschränkt sich auf eine Referenz und unterstützt hier kein 4K. Der Server prüft Dateiinhalte und aufgelöste Pfade inklusive Symlinks.

Jeder Auftrag erhält einen eindeutigen Unterordner. Er enthält Originalbilder und `metadata.json` mit Prompt, Modell, Einstellungen und gemeldeter API-Nutzung. Die Vorschau ist auf 768 Pixel Kantenlänge begrenzt; das Original bleibt unverändert. API-Nutzungsdaten sind keine berechnete CHF-Kostenangabe. Google kann auf einen Auftrag mehrere Bilder liefern.

## Konfiguration

Bei der optionalen manuellen CLI-Installation werden API-Keys von `configure` unter `~/.config/flin-image-mcp/keys.env` gespeichert, mit eingeschränkten Unix-Dateirechten. Sie werden nicht in die Claude-Konfiguration geschrieben. Auf Windows gelten zusätzlich die Rechte des Benutzerprofils. Die Datei nicht teilen oder committen.

Umgebungsvariablen haben Vorrang. Optionale Variablen können auch in der genannten `keys.env` stehen:

| Variable | Bedeutung |
| --- | --- |
| `OPENAI_API_KEY` | OpenAI-Key |
| `GEMINI_API_KEY` | Google-AI-Studio/Gemini-API-Key |
| `GOOGLE_API_KEY` | Alternative, wenn `GEMINI_API_KEY` leer ist |
| `FLIN_OPENAI_MODEL` | Standardmodell für OpenAI |
| `FLIN_GOOGLE_MODEL` | Standardmodell für Google |
| `FLIN_IMAGE_INPUT_DIRS` | Freigegebene Bildordner, getrennt durch `:` auf macOS/Linux oder `;` auf Windows |
| `FLIN_IMAGE_OUTPUT_DIR` | Ausgabeordner |

`flin-image-mcp status` zeigt nur an, ob Keys konfiguriert sind; es testet sie nicht online. Der Server lädt keine `.env` aus beliebigen Arbeitsordnern.

## API-Verhalten und Grenzen

- OpenAI: Image API, Generations als JSON, Edits als Multipart. Optionen: `size`, `quality`, `background`. Rasterausgabe; SVG/GIF und Masken sind in Version 0.4.0 nicht implementiert.
- Spezielle Nano-Banana-3-Aufgaben wie Layer-Zerlegung, SVG und direktes Upscaling sind noch nicht als eigene Optionen implementiert.
- Google: Gemini Interactions API mit Revision `2026-05-20`, `store=false`. Optionen: `aspect_ratio`, `resolution`; Nano Banana 3 zusätzlich `8K` und `background` (`auto`, `opaque`, `transparent`). Ausgabe ausschliesslich aus finalen `model_output`-Blöcken. Google-Cloud-Vertex-AI-Authentifizierung ist nicht enthalten.
- Anbieterfremde Optionen werden abgewiesen, damit keine gewünschte Einstellung stillschweigend verloren geht.
- Keine automatische Anbieterumschaltung, keine automatischen kostenpflichtigen Wiederholungen. Bei Zeitüberschreitungen kann bereits ein Auftrag beim Anbieter laufen.
- Pro API-Anfrage gilt ein Netzwerkzeitlimit von 360 Sekunden. Falls der Client eine Einstellung dafür bietet, das Tool-Zeitlimit auf mindestens 420 Sekunden setzen; für vier Vergleiche entsprechend länger.
- Vergleiche laufen nacheinander und behalten erfolgreiche Teilresultate. Fehlende Keys und unzulässige Dateien werden vor dem ersten Auftrag geprüft.
- Lokaler stdio-Transport. Kein öffentlich erreichbarer HTTP-Server und keine direkte Remote-MCP-Installation in ChatGPT in dieser Version.
- Prompts und ausgewählte Bilder werden an den ausdrücklich gewählten Anbieter übertragen. Lokale Metadaten enthalten den Prompt. `store=false` deaktiviert Googles Gesprächsspeicherung; es ist keine Zusicherung vollständiger Datenlöschung beim Anbieter.

## Prüfung

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

Prüfsuite unter Python 3.12: 27 automatisierte Tests mit simulierten HTTP-Antworten, einschliesslich echtem MCP-stdio-Handshake, Tool-Schemata, Generierung, Multipart-Bearbeitung, Google-Referenzen, Teilfehlern beim Vergleich, Schlüsselprüfung, Datei-/Symlink-Grenzen, Bildvalidierung und Fehlern ohne automatische Wiederholung.

**Noch nicht live mit den Anbietern getestet:** In der Entwicklungsumgebung waren keine API-Keys vorhanden. Nach der Einrichtung zunächst je einen kleinen Bildauftrag senden und Original sowie Metadaten prüfen. Modellzugriff, aktuelle Anbieterlimits und Bildqualität werden erst dabei bestätigt.

## Offizielle Quellen

- OpenAI Image API: https://developers.openai.com/api/reference/resources/images/methods/generate
- OpenAI Bildbearbeitung: https://developers.openai.com/api/reference/resources/images/methods/edit
- OpenAI Modelle: https://developers.openai.com/api/docs/models/all
- Google Bildgenerierung: https://aistudio.google.com/docs/image-generation
- Google Interactions API: https://aistudio.google.com/docs/interactions-overview
- MCP Python SDK: https://github.com/modelcontextprotocol/python-sdk

Die Quellen dokumentieren APIs und Modelle. Ihre Verfügbarkeit im persönlichen Konto wurde nicht geprüft.

## Projektstruktur

- `src/flin_image_mcp/`: MCP-Server und Anbindungen an die Bild-APIs.
- `tests/`: automatisierte Tests.
- `manifest.json` und `desktop.py`: Claude-Desktop-Erweiterung.
- `pyproject.toml` und `uv.lock`: Python-Paket und feste Abhängigkeiten.
- `examples/`: Beispielaufrufe.
- `.github/workflows/release.yml`: Tests, PyPI-Veröffentlichung und GitHub-Release.
- `scripts/`: Release-Prüfung und Test des entpackten Installers.
- `releases/`: früherer Installer 0.2.0 (ohne automatische Updates).
- `INSTALLATION.md`: Einrichtung für Anwender:innen.

Für Entwickler:innen: `uv sync --frozen`, anschliessend `uv run python -m unittest discover -s tests -v`. Den Installer mit `npx @anthropic-ai/mcpb@2.1.2 pack . bundle/flin-image-mcp-v0.4.0.mcpb` bauen. Neue Installer liegen als GitHub-Release-Assets vor; `releases/` enthält den bisherigen Installer 0.2.0.
