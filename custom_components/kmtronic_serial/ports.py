from pathlib import Path

from serial import Serial
from serial.tools.list_ports import comports

from .transport import RelayBoard


def open_port(path):
    return Serial(path, baudrate=9600, bytesize=8, parity="N", stopbits=1,
                  timeout=0.4, write_timeout=1, xonxoff=False, rtscts=False,
                  dsrdtr=False, exclusive=True)


def paths():
    preferred = sorted(str(p) for p in Path("/dev/serial/by-id").glob("*"))
    aliases = {str(Path(p).resolve()) for p in preferred}
    return preferred + sorted(p.device for p in comports() if p.device not in aliases)


def probe(path):
    board = RelayBoard(path, open_port)
    try:
        board.transact()
    finally:
        board.close()
