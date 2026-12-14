# Test data

Addresses, sizes, sums and test results only: no firmware code or data.

| File | What | Made by |
|---|---|---|
| `addresses_v161.json` | Where the sample tones, tone checks and wave servers are in v1.61, per voice | `tools/make_reference.py` |
| `reference_builds.json` | SHA-256 and memory use of each build: stock, samples, rescue, and tr8-re mods with and without samples | `tools/make_reference.py` |
| `../SAMPLES_SYNTH/` | Two free test sounds per instrument, made from formulas (MIT license, as the code). Use them with `-s SAMPLES_SYNTH` | `tools/make_synth_samples.py` |

To make them again (tr8-re must be a clean checkout):

```sh
python3 tools/make_synth_samples.py
python3 tools/make_reference.py TR8_UPD.BIN --tr8-re ../tr8-re
```

`tests/test_data.py` checks that these files still agree with the code. The sums of the tr8-re builds are for the tr8-re commit
named in the file.

## Results on tr8-re

`tests/test_tr8re.py` on 2026-12-14, with tr8-re commit `952e4d6`, which has the code of v1.6 and later fixes. **Emulation only,
nothing here ran on a TR-8.** The numbers are the checks of tr8-re's own tests that pass, before and after the samples are added.

| tr8-re build | tr8-re test | Mods only | With samples |
|---|---|---|---|
| `motion` | `emu_motion` | 39 | 39 |
| `poly` | `emu_poly` | 60 | 60 |
| `motion-poly` | `emu_combo` | 6 | 5 * |
| `motion-poly` | `emu_motion` | 39 | 39 |
| `motion-poly` | `emu_poly` | 60 | 60 |
| `chain` | `emu_chain` | 336 | 335 * |
| `cond` | `emu_cond` | 100 | 99 * |
| `kitlink` | `emu_kitlink` | 1002 | 1001 * |
| `kitlock` | `emu_kitlock` | 283 | 283 |
| `efx-fxcc` | `emu_fxcc` | 15 | 15 |
| `efx-fxcc` | `emu_efx_pads` | 12 | 12 |
| `motion-midimon` | `emu_midimon` | 111 | 110 * |
| `motion-midimon` | `emu_motion` | 39 | 39 |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_kitlock` | 296 | 296 |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_kitlink` | 1002 | 1001 * |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_cond` | 107 | 106 * |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_chain` | 353 | 352 * |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_motion` | 39 | 39 |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_poly` | 60 | 60 |
| `motion-poly-chain-cond-kitlink-kitlock` | `emu_combo` | 6 | 5 * |
| `motion-poly-chain-cond-kitlink-kitlock-midimon` | `emu_midimon` | 111 | 110 * |
| `motion-poly-chain-cond-kitlink-kitlock-midimon` | `emu_kitlock` | 296 | 296 |

\* One check less: tr8-re expects an exact start address of the RTOS memory pool, and the samples move it further up.

Not run, because this tr8-re does not offer them:

* `motion-poly-chain-cond-kitlink-kitlock + efx-fxcc`: this tr8-re does not combine these patches
* `poly-chain-cond-kitlink-kitlock + efx-fxcc + motion2`: this tr8-re does not have it
