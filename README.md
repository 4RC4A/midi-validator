# MIDI note validator

A score can request a note without ever releasing it. This Python utility scans a single-track MIDI file for command sequences that deserve review before playback. The two included files are synthetic two-note fixtures.

## Quick check

From this folder, run the following commands in PowerShell with Python 3.10 or newer. On Linux or macOS use `python3` in place of `py`. No additional packages are required.

```powershell
py validate.py paired.mid
py validate.py unpaired.mid
py validate.py paired.mid --low 60 --high 63
py -m unittest -v
```

| Input | Expected result |
| --- | --- |
| paired.mid | Both presses have releases. Exit 0. |
| unpaired.mid | Tick 0, channel 1, note 64 has no release. Exit 1. |
| paired.mid with range 60–63 | Note 64 falls outside the selected range. Exit 1. |

The reported tick for a missing release is the original press time. Malformed or unsupported input returns exit 2.

## Design and limits

The reader handles format 0 files with ticks per quarter note. It accumulates delta times, supports running status and treats a zero-velocity note-on as a release. The validator keeps a stack of press times for each channel and pitch. It flags repeated presses before release, unmatched releases, missing releases and out-of-range pitches. For overlapping presses, a release closes the most recent press.

The default range is MIDI 21–108. This is a note-event check, not a guarantee of mechanical feasibility. It ignores pedal effects, channel-mode messages, cross-channel conflicts, travel distance and timing in seconds. It reads the whole file into memory and is intended for small, trusted test files. It does not play music or control hardware.
