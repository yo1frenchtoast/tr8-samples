"""What each voice really sends to the DSP, before and after the patch: the firmware's wave servers run tick by tick.

Needs TR8_STOCK (Roland's v1.61 file), clang, numpy and unicorn."""
import os
import struct
import sys
import tempfile
import unittest
import wave

import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, 'tests')]
from tr8 import audio, build, chip1, chip2, container, voices   # noqa: E402

try:
    import wave_server as ws
except ImportError:
    ws = None
STOCK = os.environ.get('TR8_STOCK')
QUIET = dict(log=lambda *_: None)
PADS1, PADS2 = (2, 10), (2, 10, 11)             # chip 1, chip 2: tone 2 is replaced, 10 and 11 are new


def make_samples(folder):
    """A different noise clip per voice and pad, longer than any clip limit, so that any mix-up shows."""
    for k, v in enumerate(voices.VOICES):
        if v == 'OH':
            continue
        os.makedirs(os.path.join(folder, v))
        for pad in PADS1 if v in voices.CHIP1 else PADS2:
            x = np.random.default_rng(100 * k + pad).integers(-30000, 30000, 40000).astype('<i2')
            with wave.open(os.path.join(folder, v, '%d_t.wav' % pad), 'wb') as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(44100), w.writeframes(x.tobytes())


def words(path, n):
    return list(struct.unpack('<%dH' % n, audio.clip(path, n, log=lambda *_: None)))


def check_image(test, stock_a, stock_b, app_a, app_b, cfg, at):
    """Every stock sample tone, new tone and replaced tone of both chips, against the stock image and the WAV files."""
    tail = 64                                   # go past the end: the last word must be held
    ref1 = ws.Machine(stock_a, ws.CHIP1)
    m1 = ws.Machine(app_a, ws.CHIP1)
    L = {v['name']: v for v in chip1.layout({n: len(cfg[n].clips) for n in voices.CHIP1}, at)['voices']}

    def select1(pad):
        for n, v in L.items():
            idx = pad - 1 if pad else v['eng']
            test.assertEqual(m1.call(v['sel'], r0=idx), v['eng'], (n, pad))
    for flags in (ws.WAVE_A, ws.WAVE_B):
        select1(None)
        want, got = ref1.play(chip1.NW + tail, flags), m1.play(chip1.NW + tail, flags)
        for n in want:
            test.assertEqual(got[n], want[n], 'chip 1 stock wave of %s, flags %d' % (n, flags))
    for pad in PADS1:
        select1(pad)
        got = m1.play(chip1.NW + tail)
        for n in L:
            size = chip1.HNW if n == 'HC' else chip1.NW
            clip = words(dict(cfg[n].adds + cfg[n].reps)[pad], size)
            test.assertEqual(got[n], clip + [0] * (len(got[n]) - size), 'chip 1 %s tone %d' % (n, pad))

    ref2, m2 = ws.Machine(stock_b, ws.CHIP2), ws.Machine(app_b, ws.CHIP2)
    slot = {i['n']: i['sp'] // 4 for i in chip2.INSTR}

    def load_kit(tones):                        # the kit-load hook, as the firmware calls it
        st = [0] * 11
        for n, idx in tones.items():
            st[slot[n]] = idx
        m2.call(chip2.HOOK, stack=st)
        back = m2.stack(11)
        return {n: back[slot[n]] for n in tones}
    pcm = {i['n']: i['pcm'] for i in chip2.INSTR}
    test.assertEqual(load_kit(pcm), pcm)
    want, got = ref2.play(0x8000 + tail), m2.play(0x8000 + tail)
    for n in want:
        test.assertEqual(got[n], want[n], 'chip 2 stock wave of ' + n)
    for pad in PADS2:
        test.assertEqual(load_kit({n: pad - 1 for n in pcm}), pcm)
        got = m2.play(0x8000 + tail)
        for i in chip2.INSTR:
            n = i['n']
            clip = words(dict(cfg[n].adds + cfg[n].reps)[pad], i['nw'])
            test.assertEqual(got[n], clip + [0] * (len(got[n]) - i['nw']), 'chip 2 %s tone %d' % (n, pad))


@unittest.skipUnless(ws and STOCK and os.path.exists(STOCK), 'needs unicorn and TR8_STOCK')
class WaveServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(STOCK, 'rb') as f:
            cls.stock = container.unpack_apps(f.read())

    def test_every_voice(self):
        with tempfile.TemporaryDirectory() as t:
            make_samples(t)
            cfg = voices.scan(t)
            a, b = build.patch_images(*self.stock, cfg, **QUIET)
            check_image(self, *self.stock, a, b, cfg, chip1.LAYOUT_AT)


if __name__ == '__main__':
    unittest.main()
