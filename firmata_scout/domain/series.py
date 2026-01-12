from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, List, Tuple

@dataclass
class Series:
    """Хранит историю (x=индекс, y=значение) в кольцевых очередях."""
    capacity: int

    def __post_init__(self) -> None:
        self._x: Deque[int] = deque(maxlen=self.capacity)
        self._y: Deque[int] = deque(maxlen=self.capacity)

    def clear(self) -> None:
        self._x.clear()
        self._y.clear()

    def push(self, x: int, y: int) -> None:
        self._x.append(x)
        self._y.append(y)

    def __len__(self) -> int:
        return len(self._x)

    def slice(self, start: int, count: int) -> Tuple[List[int], List[int]]:
        if len(self._x) == 0:
            return [], []
        start = max(0, min(start, len(self._x)))
        end = max(0, min(start + count, len(self._x)))
        xs = list(self._x)[start:end]
        ys = list(self._y)[start:end]
        return xs, ys
