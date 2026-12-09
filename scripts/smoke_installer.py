"""Exercise the unpacked installer's command through a real MCP session.

Before publication, --wheel substitutes only the PyPI package source. Without
that flag this exercises the actual automatic-update path against PyPI.
"""
import argparse
import asyncio
import json
import os
from pathlib import Path
import tempfile
import zipfile

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def check(bundle: Path, wheel: Path | None):
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        with zipfile.ZipFile(bundle) as archive:
            archive.extractall(root)
        manifest = json.loads((root / 'manifest.json').read_text())
        config = manifest['server']['mcp_config']
        args = list(config['args'])
        if wheel:
            index = args.index('flin-image-mcp@latest')
            args[index:index + 1] = ['--from', str(wheel.resolve()), 'flin-image-mcp']
        selected = {'openai_api_key': '', 'google_api_key': '',
                    'input_directory': str(root / 'input'), 'output_directory': str(root / 'output')}
        env = {k: v for k, v in os.environ.items() if not k.startswith(('UV_', 'PYTHON'))}
        for key, value in config['env'].items():
            for name, replacement in selected.items():
                value = value.replace('${user_config.' + name + '}', replacement)
            env[key] = value
        env['GOOGLE_API_KEY'] = 'must-not-be-used'
        params = StdioServerParameters(command=config['command'], args=args, env=env, cwd=str(root))
        async with stdio_client(params) as (read, write):
            async with ClientSession(read, write) as client:
                await client.initialize()
                tools = await client.list_tools()
                assert {tool.name for tool in tools.tools} == {tool['name'] for tool in manifest['tools']}
                result = await client.call_tool('list_image_models', {})
                data = result.structuredContent or json.loads(result.content[0].text)
                assert data['server_version'] == manifest['version'], data['server_version']
                assert data['providers']['google']['default'] == 'gemini-nano-banana-3'
                assert all(not provider['key_configured'] for provider in data['providers'].values())
                result = await client.call_tool('generate_image', {'request': {'provider': 'google', 'prompt': 'test'}})
                assert result.isError and 'API-Key' in result.content[0].text
                print(f"Installer MCP handshake, five tools, version {data['server_version']}, model and credential isolation: OK")


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('bundle', type=Path)
    parser.add_argument('--wheel', type=Path)
    args = parser.parse_args()
    asyncio.run(check(args.bundle, args.wheel))
