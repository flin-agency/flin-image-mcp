"""Validate release versions and detect an existing immutable PyPI version."""
import argparse
import json
import os
from pathlib import Path
import re
import tomllib
from urllib.error import HTTPError
from urllib.request import urlopen


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check-pypi', action='store_true')
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    project = tomllib.loads((root / 'pyproject.toml').read_text())['project']
    version = project['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+', version):
        raise SystemExit('Use a stable X.Y.Z release version.')
    manifest = json.loads((root / 'manifest.json').read_text())
    package = (root / 'src/flin_image_mcp/__init__.py').read_text()
    if manifest['version'] != version or f'__version__ = "{version}"' not in package:
        raise SystemExit('Package, manifest and __version__ must match.')
    published = False
    if args.check_pypi:
        try:
            with urlopen(f'https://pypi.org/pypi/flin-image-mcp/{version}/json', timeout=30) as response:
                published = bool(json.load(response)['urls'])
        except HTTPError as exc:
            if exc.code != 404:
                raise
    values = f'version={version}\npublished={str(published).lower()}\n'
    print(values, end='')
    if os.getenv('GITHUB_OUTPUT'):
        with open(os.environ['GITHUB_OUTPUT'], 'a', encoding='utf-8') as handle:
            handle.write(values)


if __name__ == '__main__':
    main()
