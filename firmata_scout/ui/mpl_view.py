from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import List

import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

class MplPlot(ttk.Frame):
    """График Matplotlib в Tkinter."""

    def __init__(self, master: tk.Widget, y_min: int, y_max: int) -> None:
        super().__init__(master)
        self.fig, self.ax = plt.subplots(figsize=(10, 4))
        self.ax.set_ylim(y_min, y_max + 10)
        self.ax.grid(True, alpha=0.25)
        self.ax.set_xlabel("sample index")
        self.ax.set_ylabel("value")

        (self._line,) = self.ax.plot([], [], linewidth=1.6)

        self._canvas = FigureCanvasTkAgg(self.fig, master=self)
        self._canvas.draw()
        self._canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

    def set_title(self, title: str) -> None:
        self.ax.set_title(title)
        self._canvas.draw_idle()

    def render(self, xs: List[int], ys: List[int]) -> None:
        self._line.set_data(xs, ys)
        if xs:
            lo, hi = xs[0], xs[-1] if xs[-1] != xs[0] else xs[0] + 1
            self.ax.set_xlim(lo, hi)
        self._canvas.draw()
