from __future__ import annotations

import queue
import threading
import time
from typing import Optional

from firmata_scout.domain.dtos import Sample
from .firmata import FirmataLink

class AnalogStreamer:
    """Фоновое чтение данных с FirmataLink и отправка в очередь."""

    def __init__(self, link: FirmataLink, out: "queue.Queue[Sample]", hz: float) -> None:
        self._link = link
        self._out = out
        self._hz = max(0.5, float(hz))
        self._stop = threading.Event()
        self._t: Optional[threading.Thread] = None
        self._idx = 0

    @property
    def running(self) -> bool:
        return self._t is not None and self._t.is_alive()

    def reset_index(self) -> None:
        self._idx = 0

    def start(self) -> None:
        if self.running:
            return
        self._stop.clear()
        self._t = threading.Thread(target=self._loop, name="AnalogStreamer", daemon=True)
        self._t.start()

    def stop(self, timeout: float = 1.0) -> None:
        self._stop.set()
        if self._t is not None:
            self._t.join(timeout=timeout)

    def _loop(self) -> None:
        period = 1.0 / self._hz
        next_t = time.perf_counter()

        while not self._stop.is_set():
            if not self._link.connected or self._link.meta is None:
                time.sleep(0.2)
                next_t = time.perf_counter()
                continue

            val = self._link.read_u16()
            if val is not None:
                meta = self._link.meta
                s = Sample(ts=time.time(), value=val, idx=self._idx, channel=meta.analog if meta else "A0")
                self._idx += 1
                try:
                    self._out.put_nowait(s)
                except queue.Full:
                    pass

            next_t += period
            sleep_s = next_t - time.perf_counter()
            if sleep_s > 0:
                time.sleep(sleep_s)
            else:
                next_t = time.perf_counter()
