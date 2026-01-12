from __future__ import annotations

import os
import queue
import tkinter as tk
from dataclasses import dataclass
from datetime import datetime
from tkinter import filedialog, messagebox, ttk
from typing import Optional

from firmata_scout.app_config import Config
from firmata_scout.domain.recorder import CsvSink
from firmata_scout.domain.series import Series
from firmata_scout.domain.dtos import Sample
from firmata_scout.infra.firmata import FirmataLink
from firmata_scout.infra.ports import list_serial_ports
from firmata_scout.infra.streamer import AnalogStreamer
from firmata_scout.ui.mpl_view import MplPlot
from firmata_scout.ui.theme import apply as apply_theme

@dataclass
class UiState:
    live: bool = True
    cursor_start: int = 0  # старт окна в буфере

class App:
    def __init__(self, root: tk.Tk, cfg: Optional[Config] = None) -> None:
        self.root = root
        self.cfg = cfg or Config()

        self.root.title("Firmata Scout")
        self.root.geometry("1300x800")

        self.state = UiState()

        self.samples_q: "queue.Queue[Sample]" = queue.Queue(maxsize=50_000)
        self.link = FirmataLink(adc_bits=self.cfg.adc_bits)
        self.stream = AnalogStreamer(self.link, self.samples_q, hz=self.cfg.sample_hz)
        self.series = Series(capacity=self.cfg.series_capacity)
        self.rec = CsvSink()

        # vars
        self.v_port = tk.StringVar()
        self.v_baud = tk.StringVar(value=str(self.cfg.baudrate_default))
        self.v_analog = tk.StringVar(value=self.cfg.analog_default)
        self.v_connected = tk.StringVar(value="disconnected")
        self.v_points = tk.StringVar(value="points: 0")
        self.v_value = tk.StringVar(value="value: -")
        self.v_record = tk.StringVar(value="recording: off")
        self.v_path = tk.StringVar(value=os.path.join(os.path.expanduser("~"), "firmata_samples.csv"))
        self.v_live = tk.BooleanVar(value=True)
        self.v_slider = tk.DoubleVar(value=100.0)  # 0..100
        self.v_scan_info = tk.StringVar(value="")  # текст под кнопкой Scan
        self._build()
        self._refresh_ports()

        self.stream.start()
        self._tick()

    def _build(self) -> None:
        root = ttk.Frame(self.root, padding=10)
        root.pack(fill=tk.BOTH, expand=True)

        paned = ttk.Panedwindow(root, orient=tk.HORIZONTAL)
        paned.pack(fill=tk.BOTH, expand=True)

        left = ttk.Frame(paned, padding=10)
        right = ttk.Frame(paned, padding=10)
        paned.add(left, weight=1)
        paned.add(right, weight=3)

        self._build_conn(left)
        self._build_record(left)
        self._build_tools(left)

        self._build_status(right)
        self._build_plot(right)
        self._build_nav(right)

    def _build_conn(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Connection", padding=10)
        box.pack(fill=tk.X, pady=(0, 10))

        row1 = ttk.Frame(box); row1.pack(fill=tk.X, pady=4)
        info = ttk.Label(box, textvariable=self.v_scan_info, foreground="gray")
        info.pack(anchor="w", pady=(2, 0))
        ttk.Label(row1, text="Port").pack(side=tk.LEFT)
        self.cb_port = ttk.Combobox(row1, textvariable=self.v_port, state="readonly", width=18)
        self.cb_port.pack(side=tk.LEFT, padx=6)
        ttk.Button(row1, text="Scan", command=self._refresh_ports).pack(side=tk.LEFT)

        row2 = ttk.Frame(box); row2.pack(fill=tk.X, pady=4)
        ttk.Label(row2, text="Baud").pack(side=tk.LEFT)
        ttk.Combobox(row2, textvariable=self.v_baud, values=["57600", "115200"], state="readonly", width=10)            .pack(side=tk.LEFT, padx=6)

        ttk.Label(row2, text="Analog").pack(side=tk.LEFT, padx=(10, 0))
        cb_a = ttk.Combobox(row2, textvariable=self.v_analog, values=["A0","A1","A2","A3","A4","A5"], state="readonly", width=6)
        cb_a.pack(side=tk.LEFT, padx=6)
        cb_a.bind("<<ComboboxSelected>>", lambda _e: self._on_analog_changed())

        self.btn_connect = ttk.Button(row2, text="Connect", command=self._toggle_connect)
        self.btn_connect.pack(side=tk.RIGHT)

    def _build_record(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Recording", padding=10)
        box.pack(fill=tk.X, pady=(0, 10))

        row = ttk.Frame(box); row.pack(fill=tk.X, pady=4)
        ttk.Label(row, text="CSV path").pack(side=tk.LEFT)
        ttk.Entry(row, textvariable=self.v_path, width=28).pack(side=tk.LEFT, padx=6, fill=tk.X, expand=True)
        ttk.Button(row, text="Browse", command=self._browse).pack(side=tk.RIGHT)

        row2 = ttk.Frame(box); row2.pack(fill=tk.X, pady=6)
        self.btn_rec_on = ttk.Button(row2, text="Start", command=self._rec_start, state="disabled")
        self.btn_rec_off = ttk.Button(row2, text="Stop", command=self._rec_stop, state="disabled")
        self.btn_rec_on.pack(side=tk.LEFT)
        self.btn_rec_off.pack(side=tk.LEFT, padx=6)

    def _build_tools(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Tools", padding=10)
        box.pack(fill=tk.X, pady=(0, 10))

        ttk.Button(box, text="Clear series", command=self._clear).pack(fill=tk.X, pady=2)
        ttk.Button(box, text="Exit", command=self.close).pack(fill=tk.X, pady=2)

    def _build_status(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Status", padding=10)
        box.pack(fill=tk.X, pady=(0, 10))

        ttk.Label(box, textvariable=self.v_connected).grid(row=0, column=0, sticky="w", padx=5)
        ttk.Label(box, textvariable=self.v_points).grid(row=0, column=1, sticky="w", padx=15)
        ttk.Label(box, textvariable=self.v_value).grid(row=0, column=2, sticky="w", padx=15)
        ttk.Label(box, textvariable=self.v_record).grid(row=0, column=3, sticky="e", padx=5)

        for i in range(4):
            box.columnconfigure(i, weight=1)

    def _build_plot(self, parent: ttk.Frame) -> None:
        box = ttk.LabelFrame(parent, text="Live plot", padding=10)
        box.pack(fill=tk.BOTH, expand=True)

        maxv = (1 << self.cfg.adc_bits) - 1
        self.plot = MplPlot(box, y_min=0, y_max=maxv)
        self.plot.pack(fill=tk.BOTH, expand=True)
        self.plot.set_title(f"Analog {self.v_analog.get()}")

    def _build_nav(self, parent: ttk.Frame) -> None:
        box = ttk.Frame(parent)
        box.pack(fill=tk.X, pady=(10, 0))

        ttk.Checkbutton(box, text="Live", variable=self.v_live, command=self._on_live_toggle).pack(side=tk.LEFT)

        ttk.Label(box, text="History").pack(side=tk.LEFT, padx=(10, 4))
        self.slider = ttk.Scale(box, from_=0, to=100, orient=tk.HORIZONTAL, variable=self.v_slider, command=self._on_slider)
        self.slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=6)

        ttk.Button(box, text="Latest", command=self._go_latest).pack(side=tk.RIGHT)

    # -------- actions --------

    def _refresh_ports(self) -> None:
        ports = list_serial_ports()
        vals = [p.device for p in ports]

        current = self.v_port.get().strip()
        self.cb_port["values"] = vals

        if not vals:
            self.v_port.set("")
            self.v_scan_info.set("Ports not found. Connect Arduino / check drivers.")
            return

        if (not current) or (current not in vals):
            self.v_port.set(vals[0])

        shown = ", ".join(vals[:5])
        if len(vals) > 5:
            shown += f" ... (+{len(vals) - 5})"
        self.v_scan_info.set(f"Found {len(vals)} port(s): {shown}")

    def _toggle_connect(self) -> None:
        if self.link.connected:
            self._disconnect()
        else:
            self._connect()

    def _connect(self) -> None:
        port = self.v_port.get().strip()
        if not port:
            messagebox.showerror("Connection", "Select a serial port")
            return

        try:
            baud = int(self.v_baud.get())
        except ValueError:
            messagebox.showerror("Connection", "Invalid baudrate")
            return

        analog = self.v_analog.get().strip()
        try:
            self.link.open(port=port, baudrate=baud, analog=analog)
        except Exception as e:
            messagebox.showerror("Connection", f"Failed to connect: {e}")
            return

        self.v_connected.set(f"connected: {port} ({analog})")
        self.btn_connect.config(text="Disconnect")
        self.btn_rec_on.config(state="normal")
        self.plot.set_title(f"Analog {analog}")

    def _disconnect(self) -> None:
        if self.rec.active:
            self._rec_stop()
        self.link.close()
        self.v_connected.set("disconnected")
        self.btn_connect.config(text="Connect")
        self.btn_rec_on.config(state="disabled")
        self.btn_rec_off.config(state="disabled")

    def _on_analog_changed(self) -> None:
        if not self.link.connected:
            self.plot.set_title(f"Analog {self.v_analog.get()}")
            return
        try:
            self.link.set_analog(self.v_analog.get())
            self.plot.set_title(f"Analog {self.v_analog.get()}")
        except Exception as e:
            messagebox.showerror("Analog", f"Cannot switch analog: {e}")

    def _browse(self) -> None:
        fn = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV", "*.csv"), ("All files", "*.*")],
            initialfile=f"firmata_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            title="Save CSV as...",
        )
        if fn:
            self.v_path.set(fn)

    def _rec_start(self) -> None:
        if not self.link.connected:
            messagebox.showerror("Recording", "Connect first")
            return
        path = self.v_path.get().strip()
        if not path:
            messagebox.showerror("Recording", "Pick a CSV path")
            return
        try:
            self.rec.start(path)
        except Exception as e:
            messagebox.showerror("Recording", f"Cannot start: {e}")
            return
        self.v_record.set("recording: on")
        self.btn_rec_on.config(state="disabled")
        self.btn_rec_off.config(state="normal")

    def _rec_stop(self) -> None:
        if not self.rec.active:
            return
        rows = self.rec.info.rows
        elapsed = self.rec.info.elapsed_s
        path = self.rec.path or self.v_path.get()
        self.rec.stop()
        self.v_record.set("recording: off")
        self.btn_rec_on.config(state="normal")
        self.btn_rec_off.config(state="disabled")
        rate = rows / elapsed if elapsed > 0 else 0.0
        messagebox.showinfo("Recording", f"Saved\nrows: {rows}\nseconds: {elapsed:.1f}\nrate: {rate:.1f} Hz\nfile: {path}")

    def _clear(self) -> None:
        self.series.clear()
        self.stream.reset_index()
        self.state.cursor_start = 0
        self.v_slider.set(100.0)
        self.v_points.set("points: 0")
        self.v_value.set("value: -")
        self.plot.render([], [])

    def _on_live_toggle(self) -> None:
        self.state.live = bool(self.v_live.get())
        if self.state.live:
            self._go_latest()

    def _on_slider(self, _value: str) -> None:
        # если руками двигают — выключаем live
        self.state.live = False
        self.v_live.set(False)
        self._recompute_cursor_from_slider()

    def _go_latest(self) -> None:
        self.state.live = True
        self.v_live.set(True)
        self.v_slider.set(100.0)
        self.state.cursor_start = max(0, len(self.series) - self.cfg.window_points)

    def _recompute_cursor_from_slider(self) -> None:
        n = len(self.series)
        if n <= self.cfg.window_points:
            self.state.cursor_start = 0
            return
        max_start = n - self.cfg.window_points
        p = max(0.0, min(100.0, float(self.v_slider.get())))
        self.state.cursor_start = int((p / 100.0) * max_start)

    # -------- loop --------

    def _tick(self) -> None:
        last_val: Optional[int] = None
        got = 0
        try:
            while True:
                s = self.samples_q.get_nowait()
                got += 1
                self.series.push(s.idx, s.value)
                last_val = s.value
                if self.rec.active:
                    self.rec.write(s)
        except queue.Empty:
            pass

        if got:
            self.v_points.set(f"points: {len(self.series)}")
            if last_val is not None:
                self.v_value.set(f"value: {last_val}")

            if self.state.live:
                self.state.cursor_start = max(0, len(self.series) - self.cfg.window_points)
                self.v_slider.set(100.0)

        xs, ys = self.series.slice(self.state.cursor_start, self.cfg.window_points)
        self.plot.render(xs, ys)

        self.root.after(self.cfg.ui_tick_ms, self._tick)

    def close(self) -> None:
        try:
            if self.rec.active:
                self.rec.stop()
        except Exception:
            pass
        try:
            self.stream.stop()
        except Exception:
            pass
        try:
            self.link.close()
        except Exception:
            pass
        self.root.quit()
        self.root.destroy()

def main() -> None:
    root = tk.Tk()
    apply_theme(root)
    app = App(root)
    root.protocol("WM_DELETE_WINDOW", app.close)
    root.mainloop()
