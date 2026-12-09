import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from flin_image_mcp import server
from flin_image_mcp.core import Settings


class DesktopConfigurationTests(unittest.TestCase):
    def setUp(self):
        # Credential tests clear the environment. Windows resolves the home
        # directory through USERPROFILE, so preserve its already resolved value.
        home = patch.object(Path, "home", return_value=Path.home())
        home.start()
        self.addCleanup(home.stop)

    def test_cleared_keys_do_not_load_legacy_credentials(self):
        with tempfile.TemporaryDirectory() as folder:
            legacy = Path(folder) / "keys.env"
            legacy.write_text("OPENAI_API_KEY=legacy-openai\nGEMINI_API_KEY=legacy-google\n")
            output = io.StringIO()
            env = {"FLIN_DESKTOP_EXTENSION": "1", "OPENAI_API_KEY": "", "GEMINI_API_KEY": "", "GOOGLE_API_KEY": "unrelated-google"}
            with patch.dict(os.environ, env, clear=True), patch.object(server, "CONFIG_FILE", legacy), patch("sys.argv", ["desktop.py", "status"]), contextlib.redirect_stdout(output):
                server.main()
            status = json.loads(output.getvalue())
            self.assertEqual(status["keys_configured"], {"openai": False, "google": False})
            self.assertNotIn("legacy-", output.getvalue())

    def test_single_folder_picker_preserves_path_separator(self):
        with tempfile.TemporaryDirectory() as folder:
            # A directory chooser produces one path, even with a path-list separator.
            selected = str(Path(folder) / f"Bilder{os.pathsep} Kunden")
            with patch.dict(os.environ, {"FLIN_IMAGE_INPUT_DIR": selected}, clear=True):
                settings = Settings.from_env()
            self.assertEqual(settings.input_roots, [Path(selected).resolve()])

    def test_key_whitespace_and_empty_optional_defaults(self):
        with patch.dict(os.environ, {"FLIN_DESKTOP_EXTENSION": "1", "OPENAI_API_KEY": "  test-key  ",
                                     "GEMINI_API_KEY": " ", "FLIN_IMAGE_OUTPUT_DIR": "", "FLIN_OPENAI_MODEL": ""}, clear=True):
            settings = Settings.from_env()
        self.assertEqual(settings.keys, {"openai": "test-key", "google": ""})
        self.assertEqual(settings.output, (Path.home() / "Pictures/flin-image-mcp/output").resolve())
        self.assertTrue(settings.defaults["openai"].startswith("gpt-image-"))
        self.assertEqual(settings.defaults["google"], "gemini-nano-banana-3")


if __name__ == "__main__":
    unittest.main()
