"""Samples on top of the tr8-re mods (https://github.com/yo1frenchtoast/tr8-re).

    TR8_STOCK=/path/to/TR8_UPD.BIN TR8_RE=/path/to/tr8-re python3 -m unittest tests.test_tr8re -v

For each tr8-re build below: patch Roland's file with tr8-re, add samples with `on_top`, then check that
  * no byte of a mod changes, and the samples change the same firmware bytes as on the stock file;
  * our block is above the mods' code, their RAM and their pool start, and below ours;
  * chip 2 is the same as without the mods, the update range is kept, and nothing is written above it (the mods' logs);
  * the wave servers play the right words for every voice (builds marked `play`);
  * tr8-re's own emulation tests still pass on the combined image.
Builds that this version of tr8-re does not have, or does not combine, are skipped."""
import os
import re
import struct
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'tests')]
from tr8 import build, chip1, container, voices   # noqa: E402
import test_wave_server as tw   # noqa: E402

STOCK, TR8_RE = os.environ.get('TR8_STOCK'), os.environ.get('TR8_RE')
B = chip1.B
ALL = 'motion-poly-chain-cond-kitlink-kitlock'
P_ALL = 'patches/kitlink/payload_both_motion_poly_chain_cond.json'
P_V2 = 'patches/kitlink/payload_both_poly_chain_cond.json'
EFX = ('emu_efx_pads.py', '--payload', 'patches/fxcc/payload_efx_fxcc.json')
# (tr8-re patches, play the samples too, tr8-re tests to run: script and arguments)
BUILDS = [
    (('motion',), False, [('emu_motion.py',)]),
    (('poly',), False, [('emu_poly.py',)]),
    (('motion-poly',), False, [('emu_combo.py',), ('emu_motion.py', '--payload', 'patches/combo/payload.json'),
                               ('emu_poly.py', '--payload', 'patches/combo/payload.json')]),
    (('chain',), False, [('emu_chain.py',)]),
    (('cond',), False, [('emu_cond.py', '--payload', 'patches/cond/payload.json')]),
    (('kitlink',), False, [('emu_kitlink.py', '--payload', 'patches/kitlink/payload.json')]),
    (('kitlock',), False, [('emu_kitlock.py', '--payload', 'patches/kitlink/payload_lock.json')]),
    (('efx-fxcc',), False, [('emu_fxcc.py', '--efx'), EFX]),
    (('motion-midimon',), False, [('emu_midimon.py',), ('emu_motion.py',)]),
    ((ALL,), False, [(t, '--payload', P_ALL) for t in ('emu_kitlock.py', 'emu_kitlink.py', 'emu_cond.py', 'emu_chain.py',
                                                       'emu_motion.py', 'emu_poly.py', 'emu_combo.py')]),
    ((ALL + '-midimon',), True, [('emu_midimon.py',), ('emu_kitlock.py', '--payload', P_ALL)]),
    ((ALL, 'efx-fxcc'), True, [('emu_fxcc.py', '--efx'), EFX] +
     [(t, '--payload', P_ALL) for t in ('emu_kitlock.py', 'emu_kitlink.py', 'emu_cond.py')]),
    (('poly-chain-cond-kitlink-kitlock', 'efx-fxcc', 'motion2'), True, [('emu_motion2.py',), ('emu_fxcc.py', '--efx')] +
     [(t, '--payload', P_V2) for t in ('emu_kitlock.py', 'emu_kitlink.py', 'emu_cond.py')]),
]
# The samples move the memory pool start to IMAGE_LIMIT, so tr8-re's checks of its exact value cannot hold.  Only a
# failed check of the pool that found exactly this value is accepted.
POOL_CHECK = re.compile(r"RTOS pool (start|now) .*: .*(\b%d\b|0x%x\b).*\(want " % (chip1.IMAGE_LIMIT, chip1.IMAGE_LIMIT))


def changed(a, b):
    return {i for i in range(min(len(a), len(b))) if a[i] != b[i]}


@unittest.skipUnless(tw.ws and STOCK and TR8_RE, 'needs unicorn, TR8_STOCK and TR8_RE')
class OnTopOfTr8re(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(STOCK, 'rb') as f:
            cls.stock = container.unpack_apps(f.read())
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.tmp, cls.wavs = tmp.name, os.path.join(tmp.name, 'SAMPLES')
        tw.make_samples(cls.wavs)
        cls.cfg = voices.scan(cls.wavs)
        cls.alone = build.patch_images(*cls.stock, cls.cfg, **tw.QUIET)
        cls.known = set(cls.tr8re('tools/tr8patch.py', '--list').stdout.split())

    @staticmethod
    def tr8re(*args):
        env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
        return subprocess.run([sys.executable, *args], cwd=TR8_RE, env=env, capture_output=True, text=True)

    def test_builds(self):
        only = os.environ.get('TR8_RE_ONLY')    # for example "chain", to run one build
        for patches, play, tests in BUILDS:
            if only and only != ' + '.join(patches):
                continue
            with self.subTest(' + '.join(patches)):
                if not set(patches) <= self.known:
                    self.skipTest('this tr8-re does not have it')
                self.check(patches, play, tests)

    def check(self, patches, play, tests):
        base = os.path.join(self.tmp, 'base.BIN')
        r = self.tr8re('tools/tr8patch.py', STOCK, base, *[x for p in patches for x in ('--patch', p)])
        if r.returncode and len(patches) > 1 and 'unexpected bytes' in r.stderr:
            self.skipTest('this tr8-re does not combine these patches')
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        with open(base, 'rb') as f:
            mod = f.read()
        out = build.build_firmware(mod, self.wavs, on_top=True, **tw.QUIET)
        (ma, mb), (a, b) = container.unpack_apps(mod), container.unpack_apps(out)

        pool = chip1.POOL_WORD - B
        pool_bytes = set(range(pool, pool + 4))
        ours = changed(self.stock[0], self.alone[0]) - pool_bytes
        # the cells point at our block, which moved: compare the places, aligned to words
        place = lambda s: {i & ~3 for i in s}
        self.assertEqual(place(changed(ma, a) - pool_bytes), place(ours), 'other firmware bytes than on the stock file')
        self.assertFalse(changed(self.stock[0], ma) & ours, 'a mod changes the same byte')
        self.assertEqual(mb, self.stock[1])
        self.assertEqual(b, self.alone[1])

        at = chip1.base_start(ma)
        self.assertGreaterEqual(at, B + len(ma) if len(ma) > chip1.STOCK_SIZE else chip1.LAYOUT_AT)
        self.assertGreaterEqual(at, struct.unpack_from('<I', ma, pool)[0])
        self.assertFalse(any(a[len(ma):at - B]), 'the space between the mods and our block is not empty')
        self.assertLessEqual(B + len(a), struct.unpack_from('<I', a, pool)[0])

        first, last, bsz, _ = container.trailer(mod)
        self.assertEqual(container.trailer(out), container.trailer(mod))
        self.assertEqual(out[:first * bsz], mod[:first * bsz])
        self.assertEqual(out[(last + 1) * bsz:], mod[(last + 1) * bsz:])
        self.assertTrue(all(x == 0xFF for x in out[(last + 1) * bsz:container.UA]))

        if play:
            tw.check_image(self, *self.stock, a, b, self.cfg, at)
        image = os.path.join(self.tmp, 'appA.bin')
        for data in (ma, a):                    # first without the samples, to see that the test itself passes
            with open(image, 'wb') as f:
                f.write(data)
            for script, *args in tests:
                r = self.tr8re('tests/' + script, image, *args)
                passed = re.findall(r'^PASS ', r.stdout, re.M)
                failed = re.findall(r'^FAIL .*', r.stdout, re.M)
                moved = [x for x in failed if data is a and POOL_CHECK.search(x)]
                info = (script, [x for x in failed if x not in moved][:5], r.stderr[-600:])
                self.assertGreater(len(passed), 3, info)
                self.assertEqual(failed, moved, info)
                self.assertTrue(r.returncode == 0 or moved, info)
                print('  %s, %s: %d checks pass%s' % (' + '.join(patches), script, len(passed),
                                                     ' with samples' if data is a else ''), flush=True)
                for x in moved:
                    print('    expected difference: ' + x[:150], flush=True)


if __name__ == '__main__':
    unittest.main()
