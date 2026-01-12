from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional

import inspect
from collections import namedtuple

if not hasattr(inspect, "getargspec"):
    ArgSpec = namedtuple("ArgSpec", ["args", "varargs", "keywords", "defaults"])

    def getargspec(func):
        fs = inspect.getfullargspec(func)
        return ArgSpec(fs.args, fs.varargs, fs.varkw, fs.defaults)

    inspect.getargspec = getargspec  # type: ignore[attr-defined]

from pyfirmata import Arduino, util


@dataclass(frozen=True)
class Link:
    port: str
    baudrate: int
    analog: str

class FirmataLink:
    """Работа с платой через pyFirmata: подключение, выбор A-пина, чтение."""

    def __init__(self, adc_bits: int = 10) -> None:
        self._adc_bits = int(adc_bits)
        self._board = None
        self._it = None
        self._pin = None
        self._link: Optional[Link] = None

    @property
    def connected(self) -> bool:
        return self._board is not None and self._pin is not None

    @property
    def meta(self) -> Optional[Link]:
        return self._link

    def open(self, port: str, baudrate: int, analog: str) -> None:
        self.close()

        try:
            self._board = Arduino(port, baudrate=baudrate)
        except TypeError:
            self._board = Arduino(port)

        self._it = util.Iterator(self._board)
        self._it.start()

        self.set_analog(analog)
        time.sleep(0.15)

        self._link = Link(port=port, baudrate=int(baudrate), analog=analog)

    def set_analog(self, analog: str) -> None:
        if self._board is None:
            raise RuntimeError("Not connected")

        a = analog.upper().strip()
        if len(a) != 2 or a[0] != "A" or not a[1].isdigit():
            raise ValueError(f"Analog must be like A0..A5, got: {analog}")

        idx = int(a[1])

        if self._pin is not None:
            try:
                self._pin.disable_reporting()
            except Exception:
                pass

        pin = self._board.get_pin(f"a:{idx}:i")

        try:
            pin.enable_reporting()
        except Exception:
            pin = self._board.analog[idx]
            pin.enable_reporting()

        self._pin = pin

        if self._link is not None:
            self._link = Link(port=self._link.port, baudrate=self._link.baudrate, analog=a)

    def read_u16(self) -> Optional[int]:
        """Возвращает 0..(2^bits-1) либо None, если данных пока нет."""
        if not self.connected or self._pin is None:
            return None
        v = self._pin.read()  # float 0..1 или None
        if v is None:
            return None
        maxv = (1 << self._adc_bits) - 1
        return max(0, min(maxv, int(v * maxv)))

    def close(self) -> None:
        if self._pin is not None:
            try:
                self._pin.disable_reporting()
            except Exception:
                pass

        if self._board is not None:
            try:
                self._board.exit()
            except Exception:
                pass
        self._board = None
        self._it = None
        self._pin = None
        self._link = None

