# SPDX-License-Identifier: Apache-2.0
"""Source/contrast guards; not a browser or whole-page accessibility audit."""
import json
from pathlib import Path
import re
import unittest
import xml.etree.ElementTree as ET

ROOT = Path('design')


def luminance(hex_color):
    rgb = [int(hex_color[index:index+2], 16) / 255 for index in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055)**2.4 for value in rgb]
    return sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722)))


class DesignAssetsTests(unittest.TestCase):
    def test_vectors_are_self_contained_and_labeled(self):
        assets = list((ROOT / 'brand').glob('*.svg'))
        self.assertEqual(len(assets), 5)
        ns = {'s': 'http://www.w3.org/2000/svg'}
        for path in assets:
            with self.subTest(asset=path.name):
                root = ET.parse(path).getroot()
                self.assertIn('viewBox', root.attrib)
                self.assertIsNotNone(root.find('s:title', ns))
                self.assertIsNotNone(root.find('s:desc', ns))
                for node in root.iter():
                    self.assertNotEqual(node.tag.split('}')[-1], 'script')
                    for key, value in node.attrib.items():
                        if key.split('}')[-1] == 'href':
                            self.assertTrue(value.startswith('#'), 'external asset reference')

    def test_recorded_contrast_matches_tokens(self):
        colors = json.loads((ROOT / 'brand/tokens.json').read_text())['colors']
        pairs = json.loads((ROOT / 'brand/validation.json').read_text())['pairs']
        self.assertEqual(len(pairs), 11)
        for pair in pairs:
            with self.subTest(pair=pair):
                values = sorted((luminance(colors[pair['foreground']]), luminance(colors[pair['background']])))
                ratio = (values[1] + 0.05) / (values[0] + 0.05)
                self.assertGreaterEqual(ratio, 4.5)
                self.assertAlmostEqual(ratio, pair['ratio'], delta=0.01)

    def test_local_preview_has_no_network_or_persistence_api(self):
        html = (ROOT / 'prototype/index.html').read_text()
        script = (ROOT / 'prototype/app.js').read_text()
        self.assertIn("connect-src 'none'", html)
        self.assertIsNone(re.search(r'\b(?:fetch|XMLHttpRequest|WebSocket|localStorage|sessionStorage)\s*[.(]', script))
        self.assertNotIn('console.log(', script)
