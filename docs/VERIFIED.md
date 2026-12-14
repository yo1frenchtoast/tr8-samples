# What was tested

Hardware: one TR-8 with system program v1.61 and the 7X7 expansion installed. Tags: **[unit]** heard/seen on the
TR-8, **[emu]** the generated code ran correctly on an emulated CPU against a model of what it must do (every build runs
this check), **[open]** built but not reported back from the unit yet.

| Feature | State |
|---|---|
| New tones directly above the stock count on BD (9 to 11), SD (9, 10), LT, MT, HT (10 to 12), RS (6, 7), CC (7, 8), RC (9), HC (8, 9), CH/OH (6, 7); stock tones unchanged | [unit] (earlier builds of the same code; the tool reproduces the HC/CC/RC/CH/OH test firmware byte for byte) |
| Replacing a stock tone: BD tone 2 | [unit] |
| Gap tones (between the stock count and the first new tone) play stock tone 1; the set in `SAMPLES/` (tones 10 and 11 on every voice) | [open] |
| Replacing a stock tone on SD, LT, MT, HT, RS, CH/OH, CC, RC, HC | [emu] |
| CH and OH sharing one list (pad N plays the same sample on both) | [unit] |
| Saved tone numbers above the stock count are replaced by tone 1 at kit load, on voices without samples; the `rescue` build | [emu] for chip 2, [open] for chip 1 (HC) and on the unit |
| HC: the selector also runs at kit load | [emu] for the wrapper, [open] on the unit |
| The wave servers send the right words for every voice: stock waves as before, new and replaced tones as in the WAV files | [emu] (`tests/test_wave_server.py` runs the firmware's own code) |
| The compact chip 1 layout (other addresses than 0.1.0) | [emu], [open] on the unit |
| `--on-top` of the tr8-re mods | [emu] (`tests/test_tr8re.py`: up to 13 builds, and tr8-re's own tests on each; some builds need a tr8-re newer than v1.6), [open] on the unit |
| Tone numbers above 12 | not allowed (not tried) |

Not tried: other firmware versions, a TR-8 without the 7X7.

Known hazards seen on the test unit: see "Safety" in the main README (saved settings that contain tone numbers the stock
firmware cannot start with).

## To check on a unit

Everything marked [open] above. Make a USB backup first, and keep Roland's file ready. From the lowest risk to the highest:

| # | Build | Do | Expect |
|---|---|---|---|
| 1 | `build TR8_UPD.BIN -s SAMPLES_SYNTH` | Flash, power off and on | The unit starts as usual |
| 2 | same | Play every stock tone of every instrument | The stock sounds, unchanged |
| 3 | same | Play tones 10 and 11 of every instrument | The sound of that number; CH and OH play the same list |
| 4 | same | Play a gap tone, for example RS 6 | Stock tone 1 |
| 5 | same | Save a kit with HC on tone 10, load another kit, then load it again | HC plays the sample of tone 10 again |
| 6 | same | Put stock tones back in that kit and save it; power off and on | The unit starts as usual |
| 7 | `--on-top` of a tr8-re build | Repeat 1 to 6, then use each mod | Samples and mods both work |
| 8 | Roland's file, then `rescue` | Only if you accept the risk: the test in "Saved tone numbers" of [HOW_IT_WORKS.md](HOW_IT_WORKS.md) | The stock file fails and `rescue` starts, if the explanation is right |
