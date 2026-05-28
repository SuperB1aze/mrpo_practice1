from __future__ import annotations

import tkinter as tk
import tkinter.font as tkfont

from ..config import (
    APP_ICON_ICO,
    APP_ICON_PNG,
    APP_TITLE,
    COLOR_BG,
    FONT_FAMILY,
)
from ..database import Database
from ..models import UserSession
from .login_screen import LoginScreen
from .products_screen import ProductsScreen


class ShoeStoreApp(tk.Tk):
    def __init__(self, database: Database) -> None:
        super().__init__()

        self.database = database
        self.current_frame: tk.Frame | None = None

        self.title(f"{APP_TITLE} - Авторизация")
        self.configure(bg=COLOR_BG)
        self.geometry("1250x800")
        self.minsize(1100, 700)

        default_font = tkfont.nametofont("TkDefaultFont")
        default_font.configure(family=FONT_FAMILY, size=11)

        self._set_icon()
        self.show_login_screen()

    def _set_icon(self) -> None:
        try:
            if APP_ICON_ICO.exists():
                self.iconbitmap(str(APP_ICON_ICO))
                return
        except Exception:
            pass

        try:
            if APP_ICON_PNG.exists():
                icon_image = tk.PhotoImage(file=str(APP_ICON_PNG))
                self.iconphoto(True, icon_image)
                self._icon_ref = icon_image
        except Exception:
            pass

    def set_screen(self, frame_class, *args) -> None:
        if self.current_frame is not None:
            self.current_frame.destroy()

        self.current_frame = frame_class(self, *args)
        self.current_frame.pack(fill="both", expand=True)

    def show_login_screen(self) -> None:
        self.title(f"{APP_TITLE} - Авторизация")
        self.set_screen(LoginScreen)

    def show_products_screen(self, session: UserSession) -> None:
        self.title(f"{APP_TITLE} - Список товаров")
        self.set_screen(ProductsScreen, session)
