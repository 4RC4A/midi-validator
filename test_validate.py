import unittest
from pathlib import Path
from validate import check, notes


def midi(hex_events):
    payload = bytes.fromhex(hex_events + ' 00 ff 2f 00')
    header = bytes.fromhex('4d546864 00000006 0000 0001 01e0')
    return header + b'MTrk' + len(payload).to_bytes(4, 'big') + payload


class TestNotes(unittest.TestCase):
    def test_chord_and_running_status(self):
        data = midi('00 90 3c 50 00 40 50 83 60 3c 00 00 40 00')
        self.assertEqual(check(data), [])
        self.assertEqual(list(notes(data))[-1], (480, 1, 64, False))

    def test_independent_channels(self):
        self.assertEqual(check(midi('00 90 3c 50 00 91 3c 40 20 80 3c 30 00 81 3c 00')), [])

    def test_overlap(self):
        self.assertIn('overlapping', check(midi('00 90 3c 50 10 3c 40 20 3c 00 00 3c 00'))[0])

    def test_missing(self):
        self.assertIn('missing release', check(midi('00 90 3c 40'))[0])

    def test_unpaired(self):
        self.assertIn('without press', check(midi('00 80 3c 00'))[0])

    def test_range(self):
        sample = midi('00 90 14 40 60 14 00')
        self.assertIn('outside', check(sample)[0])
        self.assertEqual(check(sample, 20, 20), [])

    def test_skip_non_notes(self):
        self.assertEqual(check(midi('00 ff 51 03 07 a1 20 00 c0 03 00 b0 07 64 00 f0 01 f7')), [])

    def test_bad_input(self):
        for data in [b'', midi('00 90 3c 40')[:-1], midi('00 3c 40'),
                     midi('80 80 80 80 00'), midi('00 90 ff 40'), midi('') + b'x']:
            with self.assertRaises(ValueError):
                check(data)


if __name__ == '__main__':
    unittest.main()
