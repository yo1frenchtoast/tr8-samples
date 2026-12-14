"""The files in data/ and SAMPLES_SYNTH/ agree with the code that makes them."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'tools')]
import make_reference   # noqa: E402
import make_synth_samples   # noqa: E402
from tr8 import voices   # noqa: E402

STOCK = os.environ.get('TR8_STOCK')


def load(name):
    with open(os.path.join(HERE, 'data', name)) as f:
        return json.load(f)


class Data(unittest.TestCase):
    def test_addresses_match_the_code(self):
        self.assertEqual(load('addresses_v161.json'), make_reference.addresses())

    def test_synth_samples_come_from_the_script(self):
        with tempfile.TemporaryDirectory() as t:
            make_synth_samples.main(t)
            cfg = voices.scan(t)
            self.assertEqual(set(cfg), set(voices.VOICES))
            for v in cfg.values():
                self.assertEqual([pad for pad, _ in v.adds], [10, 11])
                for _, path in v.adds:
                    with open(path, 'rb') as a, open(os.path.join(make_reference.SYNTH, os.path.relpath(path, t)), 'rb') as b:
                        self.assertEqual(a.read(), b.read(), path)

    @unittest.skipUnless(STOCK and os.path.exists(STOCK), 'set TR8_STOCK to the official v1.61 TR8_UPD.BIN')
    def test_builds_are_the_reference_ones(self):
        with open(STOCK, 'rb') as f:
            new = make_reference.references(f.read())['builds']
        ref = load('reference_builds.json')['builds']
        for name, values in new.items():
            self.assertEqual(values, ref[name], name + ': run tools/make_reference.py if this change is wanted')


if __name__ == '__main__':
    unittest.main()
