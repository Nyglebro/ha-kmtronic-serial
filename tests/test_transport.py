import sys
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "custom_components/kmtronic_serial"))
from transport import RelayBoard, RelayError

STATUS = bytes((255, 9, 0))


class Port:
    def __init__(self):
        self.states = bytearray(8)
        self.frames = []
        self.override = None
        self.closed = False
        self.ignore_write = False

    def close(self):
        self.closed = True

    def reset_input_buffer(self):
        pass

    def write(self, frame):
        self.frames.append(frame)
        if frame != STATUS and not self.ignore_write:
            self.states[frame[1] - 1] = frame[2]
        time.sleep(0.001)
        return len(frame)

    def read(self, count):
        if isinstance(self.override, Exception):
            raise self.override
        return self.states if self.override is None else self.override


class Transactions(unittest.TestCase):
    def setUp(self):
        self.port = Port()
        self.board = RelayBoard("/dev/test", lambda _: self.port)

    def test_probe_and_switch(self):
        self.assertEqual(self.board.transact(), (False,) * 8)
        for channel in range(1, 9):
            for state in (True, False):
                snapshot = self.board.transact(channel, state)
                self.assertEqual(snapshot[channel - 1], state)
                self.assertEqual(self.port.frames[-2:], [bytes((255, channel, state)), STATUS])

    def test_bad_frames_block_first_write(self):
        for response in (b"", bytes(4), bytes(9), bytes([2]) * 8):
            self.port.override = response
            with self.assertRaises(RelayError):
                self.board.transact(1, True)
        self.assertEqual(self.port.frames, [STATUS] * 4)

    def test_refused_command(self):
        self.port.ignore_write = True
        with self.assertRaises(RelayError):
            self.board.transact(2, True)
        self.assertTrue(self.port.closed)

    def test_disconnect_and_recovery(self):
        self.board.transact()
        self.port.override = OSError("unplugged")
        with self.assertRaises(RelayError):
            self.board.transact(1, True)
        self.assertTrue(self.port.closed)
        self.port = Port()
        self.assertEqual(self.board.transact(), (False,) * 8)
        self.assertEqual(self.port.frames, [STATUS])

    def test_overlapping_writes_keep_readbacks_together(self):
        self.board.transact()
        with ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda channel: self.board.transact(channel, True), range(1, 9)))
        self.assertEqual(self.port.frames[2::2], [STATUS] * 8)
        self.assertEqual(self.board.transact(), (True,) * 8)
