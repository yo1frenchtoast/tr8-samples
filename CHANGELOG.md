# Changelog

## Unreleased

* Every build checks the saved tone numbers at kit load, also for voices without samples. The stock firmware does not.
* HC: a kit that uses a new or replaced HC tone now goes through the HC selector at kit load, as BD and SD did.
* Chip 1 memory is used without holes: the fixed limits of 3 BD, 2 SD and 4 HC samples are gone.
* New option `--on-top` (experimental): add samples to a v1.61 file that another tool has patched, for example tr8-re.
* New tests: the firmware's wave servers in emulation, and all voices on top of the tr8-re mods.
* New free test set `SAMPLES_SYNTH/`, and reference data in `data/`.
* New command `rescue`: the stock firmware with only these checks.

## 0.1.0

* First release: new and replacing tones for BD, SD, LT, MT, HT, RS, CH/OH, CC, RC and HC from `SAMPLES/<VOICE>/<pad>_<name>.wav`.
* One command line (`build`, `list`, `userarea`), emulator self-tests of the generated code, unit tests.
