import runpy
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PIL import Image


class TestTransparency(unittest.TestCase):
    def compress(self, source):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / 'converted'
            source.save(root / 'sample.png')

            def convert(command):
                if ' -f ' in command:
                    # Simulate ImCvt writing an indexed PNG, with no changes to RGB.
                    with Image.open(output / 'sample.ppm') as ppm:
                        ppm.quantize().save(output / 'sample.png')
                return 0

            argv = ['tinypng.py', str(root), str(output)]
            with patch.object(sys, 'argv', argv), patch('os.system', side_effect=convert):
                runpy.run_module('tinypng', run_name='__main__')
            with Image.open(output / 'sample.png') as result:
                return result.copy()

    def test_rgba(self):
        source = Image.new('RGBA', (3, 1))
        source.putdata([(5, 90, 80, alpha) for alpha in (0, 128, 255)])
        result = self.compress(source)
        self.assertEqual(result.convert('RGBA').tobytes(), source.tobytes())

    def test_grayscale_alpha(self):
        source = Image.new('LA', (1, 1), (80, 67))
        self.assertEqual(self.compress(source).convert('RGBA').getpixel((0, 0)), (80, 80, 80, 67))

    def test_palette_transparency(self):
        source = Image.new('P', (2, 1))
        source.putpalette([10, 0, 0, 20, 0, 0])
        source.putdata([0, 1])
        source.info['transparency'] = bytes([0, 127])
        result = self.compress(source).convert('RGBA')
        self.assertEqual(result.getchannel('A').tobytes(), bytes([0, 127]))

    def test_opaque_stays_indexed(self):
        self.assertEqual(self.compress(Image.new('RGB', (1, 1))).mode, 'P')
        self.assertEqual(self.compress(Image.new('RGBA', (1, 1), 'red')).mode, 'P')
