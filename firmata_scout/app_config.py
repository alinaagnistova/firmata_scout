from dataclasses import dataclass

@dataclass(frozen=True)
class Config:
    baudrate_default: int = 115200
    analog_default: str = "A0"
    sample_hz: float = 80.0          # частота опроса
    series_capacity: int = 20_000    # общий буфер
    window_points: int = 800         # сколько точек показывать на экране
    adc_bits: int = 10               # 10бит: 0..1023
    ui_tick_ms: int = 30             # частота обновления UI
