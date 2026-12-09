"""Blocking, bounded transactions. Calls run on Home Assistant's executor."""
from threading import Lock


class RelayError(Exception):
    """A command or its readback could not be confirmed."""


class RelayBoard:
    def __init__(self, path, opener):
        self.path = path
        self._open = opener
        self._port = None
        self._lock = Lock()

    def _disconnect(self):
        port, self._port = self._port, None
        if port is not None:
            port.close()

    def close(self):
        with self._lock:
            self._disconnect()

    def _write(self, frame):
        if self._port.write(frame) != len(frame):
            raise RelayError("Incomplete serial write")

    def _status(self):
        self._port.reset_input_buffer()
        self._write(b"\xff\x09\x00")
        reply = self._port.read(9)  # Wait through the frame timeout to detect extra bytes.
        if len(reply) != 8 or any(value > 1 for value in reply):
            raise RelayError("Expected eight binary relay states")
        return tuple(bool(value) for value in reply)

    def transact(self, channel=None, enabled=None):
        if channel is not None and (channel not in range(1, 9) or type(enabled) is not bool):
            raise ValueError("Expected channel 1–8 and a boolean state")
        with self._lock:
            try:
                if self._port is None:
                    self._port = self._open(self.path)
                    states = self._status()  # Validate before any write on a new connection.
                    if channel is None:
                        return states
                if channel is not None:
                    self._write(bytes((255, channel, int(enabled))))
                states = self._status()
                if channel is not None and states[channel - 1] != enabled:
                    raise RelayError(f"Relay {channel} did not confirm the requested state")
                return states
            except (OSError, RelayError) as err:
                self._disconnect()
                if isinstance(err, RelayError):
                    raise
                raise RelayError(str(err)) from err
