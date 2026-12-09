# flin Image MCP für Claude Desktop

## Installation

1. [Aktuellen Installer](https://github.com/flin-agency/flin-image-mcp/releases/latest) herunterladen und mit Claude Desktop öffnen.
2. Auf **Installieren** klicken.
3. Deinen **OpenAI API-Key** und/oder **Google Gemini API-Key** einfügen. Ein Key genügt.
4. Standardordner für Referenzbilder und fertige Bilder auswählen. Bei Bedarf unter **Weitere Referenzordner** und **Weitere Ausgabeordner** mehrere Ordner hinzufügen. Speichern und aktivieren.

Claude Desktop richtet die benötigte Python-Umgebung und Abhängigkeiten beim ersten Start automatisch ein. Bei jedem Serverstart prüft uv PyPI auf die neueste stabile Serverversion. Dafür brauchst du Internetzugang. Es sind keine Terminalbefehle und keine manuelle Konfigurationsdatei nötig.

Falls Doppelklick die Datei nicht öffnet: **Claude Desktop → Einstellungen → Desktop-App → Erweiterungen verwalten → Erweiterte Einstellungen → Erweiterung installieren** und die `.mcpb`-Datei auswählen. In älteren Oberflächen heisst der Bereich direkt **Erweiterungen**. Verwende eine aktuelle Claude-Desktop-Version mit MCPB-0.4-/UV-Unterstützung.

## Zwischen Ordnern wechseln

Für die neuen Ordnerfelder einmal den Installer **0.4.0** installieren. Deine bisherigen Standardordner- und API-Key-Felder bleiben bestehen.

In **Weitere Referenzordner** kannst du zum Beispiel deinen OneDrive-Ordner «Character Sheets» und weitere Bildordner auswählen. Wählst du einen gemeinsamen Projektordner, sind seine Unterordner ebenfalls freigegeben. Um einen Pfad in der macOS-Ordnerauswahl direkt einzufügen, drücke `⌘⇧G` und füge den vollständigen Ordnerpfad ein.

Nach dem Speichern die Erweiterung neu starten. Frage Claude: «Zeige meine Bildordner» und dann «Zeige die Bilder im Ordner Character Sheets». Claude kann die angezeigten Bilder direkt als Referenz verwenden. Ordnernamen mit Leerzeichen, Klammern oder Umlauten sind erlaubt.

Für wechselnde Speicherziele Ordner unter **Weitere Ausgabeordner** auswählen. Danach kannst du im Bildauftrag den gewünschten Ausgabeordner nennen. Unterordner wie «LinkedIn/Dezember» im Standardziel sind ebenfalls möglich. Referenz- und Ausgabeordner werden getrennt freigegeben.

Bei OneDrive zuerst sicherstellen, dass die gewünschten Bilder lokal heruntergeladen sind. Die Erweiterung zeigt nicht erreichbare Ordner an; sie meldet dich nicht bei OneDrive an.

## API-Keys

- OpenAI: https://platform.openai.com/api-keys
- Google: https://aistudio.google.com/apikey

Die Keys nur in die Erweiterungseinstellungen eingeben. Sie werden dort als sensible Felder behandelt und nicht vom Server in eine eigene Schlüsseldatei geschrieben. Du kannst sie später in den Einstellungen der Erweiterung ändern oder entfernen. Beim Entfernen eines Keys wird der betreffende Anbieter deaktiviert.

Die Bild-APIs benötigen eigene Freigaben und Abrechnung. Ein Chat-Abonnement ersetzt diese nicht. Bildaufträge verursachen Kosten beim gewählten Anbieter, Modellvergleiche pro gewähltem Modell.

## Erster Test

Frage Claude: «Zeige mir die Modelle von flin Image MCP.»

Anschliessend zum Beispiel:

«Erstelle mit Google Nano Banana 3 ein quadratisches Bild eines Zürcher Cafés im warmen Morgenlicht.»

Oder:

«Erstelle mit OpenAI ein Produktfoto einer violetten Kaffeetasse.»

Für Bearbeitungen: Lege das Bild in den gewählten Referenzordner und nenne Claude den Dateipfad. Ein Chat-Anhang wird nicht automatisch in diesen Ordner kopiert.

## Prüfstand

Das Paket wird anhand des offiziellen MCPB-Manifests validiert. Serverstart und MCP-Kommunikation werden aus dem entpackten Paket mit einer frisch installierten Python-Umgebung getestet. Ein visueller Installationsdurchlauf auf deinem Mac sowie echte Bildaufträge benötigen Claude Desktop und deine API-Keys und wurden hier nicht ausgeführt.

Das ist eine privat bereitgestellte Erweiterung, kein Eintrag im offiziellen Claude-Verzeichnis. Serverupdates werden ab Version 0.3.0 automatisch beim nächsten Start der Erweiterung von PyPI geladen. Bestehende Installationen 0.2.x benötigen einmal den neuen Installer. Updates an den Einstellungsfeldern oder am Installer selbst benötigen weiterhin eine neue `.mcpb`-Datei. Ein laufender Auftrag wird nicht unterbrochen. Bei fehlendem Internetzugang kann der Start scheitern.

Die tatsächlich laufende Version steht in `server_version`, wenn du Claude nach den verfügbaren Modellen fragst. Die in Claude angezeigte Installer-Version bleibt davon unabhängig.
