from __future__ import annotations

from dataclasses import dataclass
from typing import List

import serial.tools.list_ports

@dataclass(frozen=True)
class Port:
    device: str
    description: str

def list_serial_ports() -> List[Port]:
    ports = []
    for p in serial.tools.list_ports.comports():
        ports.append(Port(device=p.device, description=getattr(p, "description", "")))
    return ports
