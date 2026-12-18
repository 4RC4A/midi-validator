"""Check note commands in a single-track Standard MIDI File (format 0)."""
import argparse
from collections import defaultdict
from io import BytesIO
from pathlib import Path


def read(stream, count):
    data = stream.read(count)
    if len(data) != count:
        raise ValueError("Truncated file or event")
    return data


def length(stream):
    value = 0
    for _ in range(4):
        byte = read(stream, 1)[0]
        value = (value << 7) | (byte & 127)
        if byte < 128:
            return value
    raise ValueError("Overlong variable-length quantity")


def notes(data):
    """Yield (tick, channel, pitch, pressed) in track order."""
    src = BytesIO(data)
    if read(src, 4) != b'MThd' or read(src, 4) != (6).to_bytes(4, 'big'):
        raise ValueError("Expected a six-byte MIDI header")
    if read(src, 4) != bytes([0, 0, 0, 1]):
        raise ValueError("Only format 0 with one track is supported")
    if not 1 <= int.from_bytes(read(src, 2), 'big') <= 32767:
        raise ValueError("Expected ticks per quarter note")
    if read(src, 4) != b'MTrk':
        raise ValueError("Missing track")
    track = BytesIO(read(src, int.from_bytes(read(src, 4), 'big')))
    if src.read(1):
        raise ValueError("Unexpected extra data after track")
    tick, running = 0, None
    while True:
        tick += length(track)
        status = read(track, 1)[0]
        if status == 255:
            running = None
            meta = read(track, 1)[0]
            payload = read(track, length(track))
            if meta == 47:
                if payload or track.read(1):
                    raise ValueError("Invalid end-of-track")
                return
            continue
        if status in (240, 247):
            running = None
            read(track, length(track))
            continue
        if status < 128:
            if running is None:
                raise ValueError("Missing running status")
            track.seek(-1, 1)
            status = running
        if status >= 240:
            raise ValueError("Unsupported status")
        running = status
        kind = status >> 4
        args = read(track, 1 if kind in (12, 13) else 2)
        if any(byte > 127 for byte in args):
            raise ValueError("Invalid channel data")
        if kind in (8, 9):
            yield tick, (status & 15) + 1, args[0], kind == 9 and args[1] != 0


def check(data, low=21, high=108):
    if not 0 <= low <= high <= 127:
        raise ValueError("Range must satisfy 0 <= low <= high <= 127")
    active = defaultdict(list)
    errors = []
    for tick, channel, pitch, down in notes(data):
        key = channel, pitch
        label = f"tick {tick}, ch {channel}, note {pitch}"
        if down:
            if not low <= pitch <= high:
                errors.append(f"{label}: outside [{low}, {high}]")
            if active[key]:
                errors.append(f"{label}: overlapping press")
            active[key].append(tick)
        elif active[key]:
            active[key].pop()
        else:
            errors.append(f"{label}: release without press")
    for (channel, pitch), starts in active.items():
        for start in starts:
            errors.append(f"tick {start}, ch {channel}, note {pitch}: missing release")
    return errors


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--low", type=int, default=21)
    parser.add_argument("--high", type=int, default=108)
    args = parser.parse_args()
    try:
        findings = check(args.file.read_bytes(), args.low, args.high)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    print("\n".join(findings) if findings else "PASS: note pairing and range checks")
    raise SystemExit(int(bool(findings)))
