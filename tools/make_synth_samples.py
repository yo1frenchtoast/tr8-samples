#!/usr/bin/env python3
"""Make the free test sounds of SAMPLES_SYNTH/: two per instrument, on tones 10 and 11, from formulas only.

    python3 tools/make_synth_samples.py [FOLDER]

No recording and no sound of any instrument maker is used.  44.1 kHz, 16-bit, mono, no longer than the clip limits."""
import os
import sys
import wave

import numpy as np

RATE = 44100


def t(sec):
    return np.arange(int(sec * RATE)) / RATE


def sweep(x, f0, f1, tau):
    """Sine that falls from f0 to f1 (Hz) with time constant tau."""
    return np.sin(2 * np.pi * (f1 * x + (f0 - f1) * tau * (1 - np.exp(-x / tau))))


def noise(x, seed, smooth=0):
    """White noise; `smooth` > 0 keeps the treble (the noise minus its moving average)."""
    n = np.random.RandomState(seed).uniform(-1, 1, len(x))
    return n - np.convolve(n, np.ones(smooth) / smooth, 'same') if smooth else n


def metal(x, base):
    """Six square waves at inharmonic ratios, without their slow part."""
    s = sum(np.sign(np.sin(2 * np.pi * base * r * x)) for r in (1, 1.342, 1.2312, 1.6532, 1.9523, 2.1523)) / 6
    return s - np.convolve(s, np.ones(9) / 9, 'same')


def decay(x, tau):
    return np.exp(-x / tau)


def clap(x, seed, gap):
    env = sum(np.where(x >= k * gap, np.exp(-(x - k * gap) / 0.006), 0) for k in range(3))
    return np.convolve(noise(x, seed), np.ones(10) / 10, 'same') * (env + np.where(x >= 3 * gap, np.exp(-(x - 3 * gap) / 0.07), 0))


def tom(f):
    x = t(0.36)
    return sweep(x, f * 1.6, f, 0.04) * decay(x, 0.12)


def sounds():
    x7, x3, x09 = t(0.72), t(0.36), t(0.088)
    return {
        'BD': {'10_synth_deep': sweep(x7, 160, 48, 0.04) * decay(x7, 0.2),
               '11_synth_click': sweep(x3, 900, 60, 0.012) * decay(x3, 0.08)},
        'SD': {'10_synth_snare': 0.5 * sweep(x3, 330, 185, 0.02) * decay(x3, 0.07) + 0.6 * noise(x3, 1, 12) * decay(x3, 0.09),
               '11_synth_tight': 0.6 * sweep(x3, 400, 240, 0.01) * decay(x3, 0.04) + 0.4 * noise(x3, 2) * decay(x3, 0.04)},
        'LT': {'10_synth_low': tom(80), '11_synth_low2': tom(95)},
        'MT': {'10_synth_mid': tom(125), '11_synth_mid2': tom(145)},
        'HT': {'10_synth_high': tom(190), '11_synth_high2': tom(220)},
        'RS': {'10_synth_rim': (np.sin(2 * np.pi * 1700 * x09) + np.sin(2 * np.pi * 480 * x09)) * decay(x09, 0.008),
               '11_synth_clave': np.sin(2 * np.pi * 2500 * x09) * decay(x09, 0.02)},
        'CH': {'10_synth_closed': (metal(x3, 540) + 0.4 * noise(x3, 3, 6)) * decay(x3, 0.03),
               '11_synth_open': (metal(x7, 540) + 0.4 * noise(x7, 4, 6)) * decay(x7, 0.22)},
        'CC': {'10_synth_crash': (0.5 * metal(x7, 410) + noise(x7, 5, 8)) * decay(x7, 0.3),
               '11_synth_splash': (0.5 * metal(x7, 620) + noise(x7, 6, 5)) * decay(x7, 0.15)},
        'RC': {'10_synth_ride': (metal(x7, 480) + 0.5 * np.sin(2 * np.pi * 3200 * x7)) * decay(x7, 0.3),
               '11_synth_bell': (np.sin(2 * np.pi * 845 * x7) + np.sin(2 * np.pi * 1270 * x7)) * decay(x7, 0.25)},
        'HC': {'10_synth_clap': clap(x3, 7, 0.011), '11_synth_clap2': clap(x3, 8, 0.016)},
    }


def main(folder):
    for voice, files in sounds().items():
        os.makedirs(os.path.join(folder, voice), exist_ok=True)
        for name, x in files.items():
            x = x * np.minimum(1, (len(x) - np.arange(len(x))) / 200)          # end at zero
            x = np.round(x / np.abs(x).max() * 0.9 * 32767).astype('<i2')
            with wave.open(os.path.join(folder, voice, name + '.wav'), 'wb') as w:
                w.setnchannels(1)
                w.setsampwidth(2)
                w.setframerate(RATE)
                w.writeframes(x.tobytes())


if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'SAMPLES_SYNTH'))
