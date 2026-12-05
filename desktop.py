"""Claude Desktop entry point. Credentials come exclusively from extension settings."""
import os
import sys
from pathlib import Path

os.environ["FLIN_DESKTOP_EXTENSION"] = "1"
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from flin_image_mcp.server import main

if __name__ == "__main__":
    main()
