from dataclasses import dataclass

@dataclass(frozen=True)
class Sample:
    ts: float        # time.time()
    value: int       # 0..max
    idx: int         # порядковый номер
    channel: str     # 'A0'..'A5'
