# flin Image MCP für Claude Desktop

## Installation

1. `flin-image-mcp-v0.2.0.mcpb` herunterladen und mit Claude Desktop öffnen.
2. Auf **Installieren** klicken.
3. Deinen **OpenAI API-Key** und/oder **Google Gemini API-Key** einfügen. Ein Key genügt.
4. Ordner für Referenzbilder und fertige Bilder auswählen, dann speichern und aktivieren.

Claude Desktop richtet die benötigte Python-Umgebung und Abhängigkeiten beim ersten Start automatisch ein. Dafür brauchst du Internetzugang. Es sind keine Terminalbefehle und keine manuelle Konfigurationsdatei nötig.

Falls Doppelklick die Datei nicht öffnet: **Claude Desktop → Einstellungen → Desktop-App → Erweiterungen verwalten → Erweiterte Einstellungen → Erweiterung installieren** und die `.mcpb`-Datei auswählen. In älteren Oberflächen heisst der Bereich direkt **Erweiterungen**. Verwende eine aktuelle Claude-Desktop-Version mit MCPB-0.4-/UV-Unterstützung.

## API-Keys

- OpenAI: https://platform.openai.com/api-keys
- Google: https://aistudio.google.com/apikey

Die Keys nur in die Erweiterungseinstellungen eingeben. Sie werden dort als sensible Felder behandelt und nicht vom Server in eine eigene Schlüsseldatei geschrieben. Du kannst sie später in den Einstellungen der Erweiterung ändern oder entfernen. Beim Entfernen eines Keys wird der betreffende Anbieter deaktiviert.

Die Bild-APIs benötigen eigene Freigaben und Abrechnung. Ein Chat-Abonnement ersetzt diese nicht. Bildaufträge verursachen Kosten beim gewählten Anbieter, Modellvergleiche pro gewähltem Modell.

## Erster Test

Frage Claude: «Zeige mir die Modelle von flin Image MCP.»

Anschliessend zum Beispiel:

«Erstelle mit Google ein quadratisches Bild eines Zürcher Cafés im warmen Morgenlicht.»

Oder:

«Erstelle mit OpenAI ein Produktfoto einer violetten Kaffeetasse.»

Für Bearbeitungen: Lege das Bild in den gewählten Referenzordner und nenne Claude den Dateipfad. Ein Chat-Anhang wird nicht automatisch in diesen Ordner kopiert.

## Prüfstand

Das Paket wird anhand des offiziellen MCPB-Manifests validiert. Serverstart und MCP-Kommunikation werden aus dem entpackten Paket mit einer frisch installierten Python-Umgebung getestet. Ein visueller Installationsdurchlauf auf deinem Mac sowie echte Bildaufträge benötigen Claude Desktop und deine API-Keys und wurden hier nicht ausgeführt.

Das ist eine privat bereitgestellte Erweiterung, kein Eintrag im offiziellen Claude-Verzeichnis. Updates werden als neue `.mcpb`-Datei installiert.
