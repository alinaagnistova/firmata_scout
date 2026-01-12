from __future__ import annotations

import csv
import os
import time
from dataclasses import dataclass
from typing import Optional, TextIO

from .dtos import Sample

@dataclass
class RecordInfo:
    started_ts: float = 0.0
    rows: int = 0

    @property
    def elapsed_s(self) -> float:
        return (time.time() - self.started_ts) if self.started_ts else 0.0

class CsvSink:
    """Запись измерений в CSV."""

    def __init__(self) -> None:
        self._f: Optional[TextIO] = None
        self._w: Optional[csv.DictWriter] = None
        self.path: Optional[str] = None
        self.info = RecordInfo()

    @property
    def active(self) -> bool:
        return self._f is not None and self._w is not None

    def start(self, path: str) -> None:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.stop()
        self._f = open(path, "w", newline="", encoding="utf-8")
        self._w = csv.DictWriter(self._f, fieldnames=["timestamp", "value", "index", "channel"])
        self._w.writeheader()
        self.path = path
        self.info = RecordInfo(started_ts=time.time(), rows=0)

    def write(self, s: Sample) -> None:
        if not self.active:
            return
        assert self._w is not None
        self._w.writerow({"timestamp": s.ts, "value": s.value, "index": s.idx, "channel": s.channel})
        self.info.rows += 1

    def stop(self) -> None:
        try:
            if self._f:
                self._f.flush()
                self._f.close()
        finally:
            self._f = None
            self._w = None
