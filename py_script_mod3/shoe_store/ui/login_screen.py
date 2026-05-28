from __future__ import annotations

import tkinter as tk
from tkinter import messagebox
from typing import TYPE_CHECKING

from ..config import COLOR_ACCENT, COLOR_BG, COLOR_BG_SECONDARY, MAIN_LOGO
from ..images import load_tk_image
from ..models import UserSession
from ..utils import build_font

if TYPE_CHECKING:
    from .app_window import ShoeStoreApp


class LoginScreen(tk.Frame):
    def __init__(self, master: ShoeStoreApp) -> None:
        super().__init__(master, bg=COLOR_BG)

        self.master_app = master
        self.logo_image = None

        self._build_ui()

    def _build_ui(self) -> None:
        container = tk.Frame(self, bg=COLOR_BG)
        container.pack(expand=True)

        title_label = tk.Label(
            container,
            text="Окно входа",
            bg=COLOR_BG,
            font=build_font(20, weight="bold"),
        )
        title_label.pack(pady=(20, 10))

        if MAIN_LOGO.exists():
            try:
                self.logo_image = load_tk_image(MAIN_LOGO, (240, 120))
                logo_label = tk.Label(container, image=self.logo_image, bg=COLOR_BG)
                logo_label.pack(pady=(0, 15))
            except Exception:
                pass

        form_frame = tk.Frame(
            container,
            bg=COLOR_BG_SECONDARY,
            bd=1,
            relief="solid",
            padx=20,
            pady=20,
        )
        form_frame.pack()

        tk.Label(form_frame, text="Логин", bg=COLOR_BG_SECONDARY).grid(
            row=0,
            column=0,
            sticky="w",
            pady=(0, 6),
        )
        self.login_entry = tk.Entry(form_frame, width=30)
        self.login_entry.grid(row=1, column=0, pady=(0, 12))

        tk.Label(form_frame, text="Пароль", bg=COLOR_BG_SECONDARY).grid(
            row=2,
            column=0,
            sticky="w",
            pady=(0, 6),
        )
        self.password_entry = tk.Entry(form_frame, width=30, show="*")
        self.password_entry.grid(row=3, column=0, pady=(0, 16))

        login_button = tk.Button(
            form_frame,
            text="Войти",
            bg=COLOR_ACCENT,
            activebackground=COLOR_ACCENT,
            command=self._login,
            width=26,
        )
        login_button.grid(row=4, column=0, pady=(0, 10))

        guest_button = tk.Button(
            form_frame,
            text="Продолжить как гость",
            command=self._open_guest_mode,
            width=26,
        )
        guest_button.grid(row=5, column=0)

        self.login_entry.bind("<Return>", lambda _: self._login())
        self.password_entry.bind("<Return>", lambda _: self._login())

    def _login(self) -> None:
        login = self.login_entry.get().strip()
        # Пароль не обрезаем на клиенте, чтобы не исказить ввод пользователя.
        password_text = self.password_entry.get()

        if not login or not password_text.strip():
            messagebox.showerror(
                "Ошибка входа",
                "Введите логин и пароль.",
                parent=self,
            )
            return

        try:
            session = self.master_app.database.authenticate_user(login, password_text)
        except Exception as error:
            messagebox.showerror(
                "Ошибка подключения",
                "Не удалось выполнить авторизацию.\n\n"
                f"Подробности: {error}",
                parent=self,
            )
            return

        if session is None:
            messagebox.showerror(
                "Ошибка входа",
                "Пользователь с указанным логином и паролем не найден.\n\n"
                "Проверьте регистр символов в пароле и раскладку клавиатуры.",
                parent=self,
            )
            return

        self.master_app.show_products_screen(session)

    def _open_guest_mode(self) -> None:
        guest = UserSession(
            user_id=None,
            full_name="Гость",
            role_name="guest",
            is_guest=True,
        )
        self.master_app.show_products_screen(guest)
