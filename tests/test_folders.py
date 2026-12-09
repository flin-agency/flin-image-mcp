import base64
import contextlib
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import httpx
from PIL import Image

from flin_image_mcp import server
from flin_image_mcp.core import ImageError, ImageRequest, Service, Settings, list_images, preview


class FolderTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve()
        self.reference = self.root / 'OneDrive-Persönlich(2)' / '02 Projects' / '[C] Character Sheets'
        self.reference.mkdir(parents=True)
        self.destination = self.root / 'Client Exports'
        self.destination.mkdir()
        self.settings = Settings(self.root / 'output', [self.reference], {'google': 'fake-key'},
                                 {'google': 'gemini-nano-banana-3'}, output_roots=[self.destination])
        image = io.BytesIO()
        Image.new('RGB', (16, 16), 'purple').save(image, 'PNG')
        self.png = image.getvalue()
        self.calls = []

    def service(self):
        def response(request):
            self.calls.append(request)
            return httpx.Response(200, json={'steps': [{'type': 'model_output', 'content': [
                {'type': 'image', 'data': base64.b64encode(self.png).decode()}]}]})
        return Service(self.settings, httpx.MockTransport(response))

    async def test_multiple_picker_paths_reach_cli_without_splitting(self):
        additional = self.root / f'Brand{os.pathsep} Assets'
        args = ['flin-image-mcp', 'status', '--input-directories', str(self.reference), str(additional),
                '--output-directories', str(self.destination)]
        output = io.StringIO()
        with patch.dict(os.environ, {'FLIN_DESKTOP_EXTENSION': '1', 'FLIN_IMAGE_INPUT_DIR': str(self.root / 'input'),
                                     'FLIN_IMAGE_OUTPUT_DIR': str(self.root / 'output')}), patch('sys.argv', args), contextlib.redirect_stdout(output):
            server.main()
        status = json.loads(output.getvalue())
        self.assertEqual(status['input_directories'], [str(self.root / 'input'), str(self.reference), str(additional)])
        self.assertEqual(status['output_directories'], [str(self.root / 'output'), str(self.destination)])

    async def test_empty_extra_lists_preserve_existing_configuration(self):
        with patch.dict(os.environ, {'FLIN_IMAGE_INPUT_DIR': str(self.reference), 'FLIN_IMAGE_OUTPUT_DIR': str(self.destination)}):
            settings = Settings.from_env(extra_inputs=[], extra_outputs=[])
        self.assertEqual(settings.input_roots, [self.reference])
        self.assertEqual(settings.allowed_outputs, [self.destination])
        self.assertEqual(Settings.from_env(extra_inputs=[str(self.reference), str(self.reference)]).input_roots.count(self.reference), 1)

    async def test_browse_paginates_literal_paths_and_skips_external_links(self):
        (self.reference / '[A] Profile.PNG').write_bytes(self.png)
        (self.reference / 'Side view.webp').write_bytes(self.png)
        (self.reference / 'notes.txt').write_text('not an image')
        (self.reference / 'Variants').mkdir()
        (self.reference / 'outside').symlink_to(self.destination.parent, target_is_directory=True)
        result = list_images(str(self.reference), self.settings, limit=2)
        self.assertEqual(result['total'], 3)
        self.assertEqual(result['entries'][0]['type'], 'directory')
        self.assertEqual(result['next_offset'], 2)
        second = list_images(str(self.reference), self.settings, offset=2, limit=2)
        self.assertEqual(len(second['entries']), 1)
        self.assertIsNone(second['next_offset'])
        with self.assertRaises(ImageError):
            list_images(str(self.root), self.settings)

    async def test_named_destination_and_subfolder_save_and_remain_readable(self):
        for destination in [str(self.destination / '[C] Results'), 'LinkedIn/December']:
            result = await self.service().run(ImageRequest(provider='google', prompt='Test', output_directory=destination))
            path = Path(result['images'][0]['path'])
            expected = Path(destination) if Path(destination).is_absolute() else self.settings.output / destination
            self.assertEqual(path.parent.parent, expected)
            self.assertEqual(path.read_bytes(), self.png)
            self.assertTrue(preview(str(path), self.settings))
            self.assertNotIn('fake-key', (path.parent / 'metadata.json').read_text(encoding='utf-8'))

    async def test_invalid_destination_stops_entire_comparison_before_api_calls(self):
        (self.destination / 'escape').symlink_to(self.reference, target_is_directory=True)
        mcp = server.create_server(self.settings, self.service())
        for target in [str(self.reference), '../outside', str(self.destination / 'escape' / 'child')]:
            result = await mcp.call_tool('compare_images', {'prompt': 'Test', 'selections': [
                {'provider': 'google', 'prompt': 'x'},
                {'provider': 'google', 'prompt': 'x', 'output_directory': target}]})
            self.assertTrue(result.isError)
        self.assertFalse(self.calls)
        self.assertFalse((self.reference / 'child').exists())

    async def test_unwritable_destination_detected_before_api_calls(self):
        with patch('tempfile.TemporaryFile', side_effect=PermissionError('read-only')):
            result = await server.create_server(self.settings, self.service()).call_tool('generate_image', {
                'request': {'provider': 'google', 'prompt': 'Test', 'output_directory': str(self.destination)}})
        self.assertTrue(result.isError)
        self.assertFalse(self.calls)

    async def test_folder_tools_report_unavailable_cloud_folder_without_request(self):
        missing = self.reference / 'Not downloaded'
        self.settings.input_roots.append(missing)
        mcp = server.create_server(self.settings, self.service())
        result = await mcp.call_tool('list_reference_images', {'directory': str(missing)})
        self.assertTrue(result.isError)
        self.assertIn('OneDrive', result.content[0].text)
        result = await mcp.call_tool('list_reference_images', {'directory': str(self.reference), 'limit': 0})
        self.assertTrue(result.isError)
        self.assertFalse(self.calls)


if __name__ == '__main__':
    unittest.main()
