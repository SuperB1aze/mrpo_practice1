from __future__ import annotations

from decimal import Decimal
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import messagebox

from .config import FONT_FAMILY


def normalize_role_name(role_name: str) -> str:
    role = role_name.strip().lower()

    if "админ" in role:
        return "admin"
    if "менедж" in role:
        return "manager"
    if "клиент" in role:
        return "client"
    if "гость" in role:
        return "guest"

    return role


def safe_decimal_text(value: Decimal) -> str:
    return f"{value:.2f}".replace(".", ",")


def build_font(
    size: int,
    weight: str = "normal",
    overstrike: bool = False,
) -> tkfont.Font:
    return tkfont.Font(
        family=FONT_FAMILY,
        size=size,
        weight=weight,
        overstrike=overstrike,
    )


def show_startup_error(title: str, message: str) -> None:
    try:
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(title, message)
        root.destroy()
    except tk.TclError:
        print(f"{title}: {message}", file=sys.stderr)
