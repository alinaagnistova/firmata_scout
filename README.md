# Firmata Scout (Python)

Самостоятельная реализация софта для чтения аналоговых данных с Arduino по **Firmata**
(через `pyfirmata`) с отображением в реальном времени и записью в CSV.

## Что умеет
- Сканирование последовательных портов (COM/tty)
- Подключение к Arduino со *StandardFirmata*
- Чтение выбранного аналогового пина `A0..A5`
- Онлайн-график (Tkinter + Matplotlib)
- Перемотка истории слайдером + режим Live
- Запись в CSV (timestamp,value,index,channel)

## Установка
```bash
pip install -r requirements.txt
```

## Запуск
```bash
python -m firmata_scout
```

## Требование к Arduino
Залей прошивку **StandardFirmata**:
Arduino IDE → File → Examples → Firmata → StandardFirmata.
