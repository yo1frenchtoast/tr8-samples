#!/usr/bin/env python3
"""Write data/addresses_v161.json and data/reference_builds.json.

    python3 tools/make_reference.py TR8_UPD.BIN [--tr8-re /path/to/tr8-re]

The files hold addresses, sizes and SHA-256 sums only: no firmware code or data.  A changed sum means that the built
firmware changed: run this again and commit the result if the change is wanted."""
import argparse
import hashlib
import json
import os
import struct
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from tr8 import build, chip1, chip2, container, voices   # noqa: E402

SYNTH = os.path.join(HERE, 'SAMPLES_SYNTH')
ALL = 'motion-poly-chain-cond-kitlink-kitlock'
TR8_RE_BUILDS = ['motion', 'poly', 'motion-poly', 'chain', 'cond', 'kitlink', 'kitlock', 'efx', 'fxcc', 'efx-fxcc', ALL,
                 'midimon', ALL + '-midimon']
QUIET = dict(log=lambda *_: None)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def addresses():
    """Where things are in v1.61, from the constants of the code."""
    h = lambda x: '0x%08X' % x
    v1 = {v['name']: dict(chip=1, sample_tone=v['eng'] + 1, stock_tones=chip1.TOP[v['name']], kit_parameter=h(v['pid']),
                          last_tone_word=h(v['count']), tone_callback_entry=h(v['cb_entry']), wave_pointer_cell=h(v['ptr']),
                          clip_words=v['slot'] // 2) for v in (chip1.BD, chip1.SD, chip1.HC)}
    v2 = {i['n']: dict(chip=2, sample_tone=i['pcm'] + 1, stock_tones=i['stockn'], last_tone_word=h(i['cnt']),
                       stock_wave=h(i['stock']), live_tone_check=h(i['clamp']), wave_pointer_cell=h(chip2.STRUCT + i['off']),
                       clip_words=i['nw']) for i in chip2.INSTR}
    return {
        'firmware': 'Roland TR-8 system program v1.61', 'load_address': h(chip1.B),
        'note': 'Addresses in the decompressed images. last_tone_word is in the chip 1 image for every voice.',
        'stock_image_bytes': {'chip1': chip1.STOCK_SIZE, 'chip2': chip2.STOCK_SIZE},
        'wave_server': {'chip1': '0x6012F774', 'chip2': '0x601058D2'},
        'wave_server_state': {'chip1': h(chip1.HC_STRUCT), 'chip2': h(chip2.STRUCT)},
        'kit_load_tone_reads': {'chip1': [h(s) for s in chip1.SITES[:3]], 'chip2_hook': h(chip2.SITE)},
        'memory_pool_start': {'chip1': {'word': h(chip1.POOL_WORD), 'stock': h(chip1.POOL_OLD)},
                              'chip2': {'words': [h(w) for w in chip2.POOL_WORDS], 'stock': h(chip2.POOL_OLD)}},
        'our_block': {'chip1_on_stock': h(chip1.LAYOUT_AT), 'chip1_limit': h(chip1.IMAGE_LIMIT), 'chip2': h(chip2.HOOK)},
        'voices': {v: {**v1, **v2}[v] for v in voices.VOICES},
    }


def measure(upd):
    a, b = container.unpack_apps(upd)
    return {'file_sha256': sha(upd), 'chip1_sha256': sha(a), 'chip2_sha256': sha(b), 'chip1_image_end': '0x%08X' % (chip1.B + len(a)),
            'chip2_image_end': '0x%08X' % (chip2.B + len(b)),
            'chip1_pool_start': '0x%08X' % struct.unpack_from('<I', a, chip1.POOL_WORD - chip1.B),
            'last_flash_block': '0x%03X' % container.trailer(upd)[1]}


def references(stock, tr8_re=None):
    out = {'samples': 'SAMPLES_SYNTH', 'builds': {'stock': measure(stock),
                                                  'samples': measure(build.build_firmware(stock, SYNTH, **QUIET)),
                                                  'rescue': measure(build.build_rescue(stock, **QUIET))}}
    if tr8_re:
        run = lambda *a: subprocess.run(a, cwd=tr8_re, capture_output=True, text=True, check=True).stdout.strip()
        if run('git', 'status', '--porcelain', '--untracked-files=no'):
            raise SystemExit('tr8-re has uncommitted changes: use a clean checkout, so that others get the same files')
        out['tr8_re_commit'] = run('git', 'rev-parse', 'HEAD')
        with tempfile.TemporaryDirectory() as t:
            src, upd = os.path.join(t, 'in.BIN'), os.path.join(t, 'out.BIN')
            with open(src, 'wb') as f:
                f.write(stock)
            for name in TR8_RE_BUILDS:
                run(sys.executable, '-I', 'tools/tr8patch.py', src, upd, '--patch', name)
                with open(upd, 'rb') as f:
                    mod = f.read()
                out['builds']['tr8-re ' + name] = measure(mod)
                out['builds']['tr8-re ' + name + ' + samples'] = measure(build.build_firmware(mod, SYNTH, on_top=True, **QUIET))
    return out


def write(name, data):
    os.makedirs(os.path.join(HERE, 'data'), exist_ok=True)
    with open(os.path.join(HERE, 'data', name), 'w') as f:
        json.dump(data, f, indent=1)
        f.write('\n')


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('stock')
    ap.add_argument('--tr8-re')
    a = ap.parse_args()
    with open(a.stock, 'rb') as f:
        stock = f.read()
    container.check_stock(stock)
    write('addresses_v161.json', addresses())
    write('reference_builds.json', references(stock, a.tr8_re))
