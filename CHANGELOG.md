# Version 0.4.0

- Mehrfachauswahl für zusätzliche Referenz- und Ausgabeordner in Claude Desktop.
- Neue Werkzeuge `list_image_folders` und `list_reference_images`: Ordner und Bilder direkt im Chat finden, ohne API-Kosten.
- Speicherziel pro Bildauftrag über `output_directory`, inklusive Unterordnern und Modellvergleichen.
- Robuste Pfadübergabe für OneDrive, Leerzeichen, Umlaute und Klammern; bessere Hinweise für nicht lokal verfügbare Dateien.
- Freigabegrenzen und Symlinks werden geprüft; Schreibprüfung vor kostenpflichtigen Anbieteraufrufen.
- 27 automatisierte Tests. Für die neuen Einstellungsfelder einmal den Installer 0.4.0 installieren; danach weiterhin automatische Serverupdates über PyPI.

# Version 0.3.0

- Nano Banana 3 (`gemini-nano-banana-3`) als Google-Standardmodell für Generierung und Bearbeitung.
- 8K und transparente PNG-Ausgabe mit Nano Banana 3; bisherige Modelle bleiben auswählbar.
- Grössere Ausgabe- und Vorschaulimits für 8K, längeres API-Zeitlimit.
- Automatische Veröffentlichung neuer Versionsnummern von `main` auf PyPI über GitHub Trusted Publishing (`release.yml`). Tests auf Linux, macOS und Windows gehen voraus.
- Der Claude-Desktop-Installer lädt bei jedem Serverstart die neueste stabile Version von PyPI. Bestehende Installationen 0.2.x müssen einmal den neuen Installer installieren.
- API-Keys und Bildordner bleiben in den Erweiterungseinstellungen; keine Schlüssel für PyPI nötig.

Die Anbindung wird mit simulierten API-Antworten geprüft. Echte Bildaufträge und die Bildqualität benötigen API-Keys und wurden nicht live geprüft.
