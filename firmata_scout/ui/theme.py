import tkinter as tk
from tkinter import ttk

def apply(root: tk.Tk) -> None:
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass
    style.configure("TButton", font=("Segoe UI", 10))
    style.configure("TLabel", font=("Segoe UI", 10))
    style.configure("TLabelframe", font=("Segoe UI", 11, "bold"))
    style.configure("TLabelframe.Label", font=("Segoe UI", 11, "bold"))
