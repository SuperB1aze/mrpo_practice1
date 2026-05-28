from __future__ import annotations

from decimal import Decimal
import tkinter as tk
from tkinter import messagebox

from ..config import (
    APP_TITLE,
    COLOR_ACCENT,
    COLOR_BG,
    COLOR_BG_SECONDARY,
    COLOR_DISCOUNT,
    COLOR_OUT_OF_STOCK,
    COLOR_PRICE_OLD,
)
from ..images import load_tk_image, resolve_product_image_path
from ..models import ProductRow, UserSession
from ..utils import build_font, normalize_role_name, safe_decimal_text


class ProductsScreen(tk.Frame):
    def __init__(self, master, session: UserSession) -> None:
        super().__init__(master, bg=COLOR_BG)

        self.master_app = master
        self.session = session
        self.role_code = normalize_role_name(session.role_name)
        self.image_cache: list = []

        self._build_ui()
        self._load_products()

    def _build_ui(self) -> None:
        self.master.title(f"{APP_TITLE} — Список товаров")

        header = tk.Frame(self, bg=COLOR_BG_SECONDARY, padx=12, pady=12)
        header.pack(fill="x")

        tk.Label(
            header,
            text=self._get_role_title(),
            bg=COLOR_BG_SECONDARY,
            font=build_font(18, weight="bold"),
        ).pack(side="left")

        right_panel = tk.Frame(header, bg=COLOR_BG_SECONDARY)
        right_panel.pack(side="right")

        tk.Label(
            right_panel,
            text=self.session.full_name,
            bg=COLOR_BG_SECONDARY,
            font=build_font(12, weight="bold"),
        ).pack(side="top", anchor="e")

        tk.Label(
            right_panel,
            text=self._get_role_name_russian(),
            bg=COLOR_BG_SECONDARY,
        ).pack(side="top", anchor="e")

        action_bar = tk.Frame(self, bg=COLOR_BG, padx=12, pady=10)
        action_bar.pack(fill="x")

        tk.Button(
            action_bar,
            text="Обновить список",
            command=self._load_products,
            bg=COLOR_ACCENT,
            activebackground=COLOR_ACCENT,
        ).pack(side="left")

        if self.role_code in {"manager", "admin"}:
            tk.Button(
                action_bar,
                text="Заказы",
                command=self._show_orders_stub,
            ).pack(side="left", padx=(8, 0))

        tk.Button(
            action_bar,
            text="Выйти на экран входа",
            command=self.master_app.show_login_screen,
        ).pack(side="right")

        list_container = tk.Frame(self, bg=COLOR_BG)
        list_container.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.canvas = tk.Canvas(list_container, bg=COLOR_BG, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(list_container, orient="vertical", command=self.canvas.yview)
        scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.scrollable_frame = tk.Frame(self.canvas, bg=COLOR_BG)
        self.canvas_window = self.canvas.create_window(
            (0, 0), window=self.scrollable_frame, anchor="nw"
        )

        self.scrollable_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _on_frame_configure(self, _event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _get_role_title(self) -> str:
        if self.role_code == "guest":
            return "Список товаров — режим гостя"
        if self.role_code == "client":
            return "Список товаров — авторизованный клиент"
        if self.role_code == "manager":
            return "Список товаров — менеджер"
        if self.role_code == "admin":
            return "Список товаров — администратор"
        return "Список товаров"

    def _get_role_name_russian(self) -> str:
        if self.role_code == "guest":
            return "Роль: гость"
        if self.role_code == "client":
            return "Роль: авторизованный клиент"
        if self.role_code == "manager":
            return "Роль: менеджер"
        if self.role_code == "admin":
            return "Роль: администратор"
        return f"Роль: {self.session.role_name}"

    def _load_products(self) -> None:
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        self.image_cache.clear()

        try:
            products = self.master_app.database.fetch_products()
        except Exception as error:
            messagebox.showerror(
                "Ошибка загрузки",
                f"Не удалось загрузить товары из базы данных.\n\nПодробности: {error}",
                parent=self,
            )
            return

        if not products:
            tk.Label(
                self.scrollable_frame,
                text="Товары не найдены.",
                bg=COLOR_BG,
                font=build_font(14),
            ).pack(pady=20)
            return

        for product in products:
            self._create_product_card(product)

    def _show_orders_stub(self) -> None:
        messagebox.showinfo(
            "Заказы",
            "Кнопка «Заказы» понадобится в модуле 4.\n"
            "Для модуля 2 достаточно интерфейса авторизации и списка товаров.",
            parent=self,
        )

    def _create_product_card(self, product: ProductRow) -> None:
        card_bg = COLOR_BG
        if product.stock_quantity == 0:
            card_bg = COLOR_OUT_OF_STOCK
        elif product.discount_percent > Decimal("15"):
            card_bg = COLOR_DISCOUNT

        card = tk.Frame(self.scrollable_frame, bg=card_bg, bd=2, relief="solid")
        card.pack(fill="x", pady=(0, 10))
        card.grid_columnconfigure(1, weight=1)

        left = tk.Frame(card, bg=card_bg, bd=1, relief="solid", padx=8, pady=8)
        left.grid(row=0, column=0, sticky="ns", padx=(6, 0), pady=6)

        center = tk.Frame(card, bg=card_bg, bd=1, relief="solid", padx=10, pady=8)
        center.grid(row=0, column=1, sticky="nsew", padx=0, pady=6)

        right = tk.Frame(card, bg=card_bg, bd=1, relief="solid", width=130, padx=8, pady=8)
        right.grid(row=0, column=2, sticky="ns", padx=(0, 6), pady=6)
        right.grid_propagate(False)

        image = load_tk_image(resolve_product_image_path(product), (150, 100))
        self.image_cache.append(image)
        tk.Label(left, image=image, bg=card_bg).pack()

        tk.Label(
            center,
            text=f"{product.category_name} | {product.product_name}",
            bg=card_bg,
            anchor="w",
            justify="left",
            font=build_font(13, weight="bold"),
        ).pack(fill="x", anchor="w")

        details = tk.Frame(center, bg=card_bg)
        details.pack(fill="x", anchor="w", pady=(4, 0))

        tk.Label(details, text=f"Категория: {product.category_name}", bg=card_bg, anchor="w").pack(fill="x")
        tk.Label(
            details,
            text=f"Описание: {product.description or 'Описание отсутствует'}",
            bg=card_bg,
            anchor="w",
            justify="left",
            wraplength=560,
        ).pack(fill="x")
        tk.Label(details, text=f"Производитель: {product.manufacturer_name}", bg=card_bg, anchor="w").pack(fill="x")
        tk.Label(details, text=f"Поставщик: {product.supplier_name}", bg=card_bg, anchor="w").pack(fill="x")
        tk.Label(details, text=f"Единица измерения: {product.unit_name}", bg=card_bg, anchor="w").pack(fill="x")
        tk.Label(details, text=f"Количество на складе: {product.stock_quantity}", bg=card_bg, anchor="w").pack(fill="x")

        price_frame = tk.Frame(details, bg=card_bg)
        price_frame.pack(fill="x", anchor="w", pady=(6, 0))

        tk.Label(price_frame, text="Цена:", bg=card_bg).pack(side="left", padx=(0, 4))

        if product.discount_percent > Decimal("0"):
            tk.Label(
                price_frame,
                text=f"{safe_decimal_text(product.price)} руб.",
                bg=card_bg,
                fg=COLOR_PRICE_OLD,
                font=build_font(12, overstrike=True),
            ).pack(side="left")

            tk.Label(
                price_frame,
                text=f"  {safe_decimal_text(product.final_price)} руб.",
                bg=card_bg,
                fg="black",
                font=build_font(12, weight="bold"),
            ).pack(side="left")
        else:
            tk.Label(
                price_frame,
                text=f"{safe_decimal_text(product.price)} руб.",
                bg=card_bg,
                fg="black",
                font=build_font(12, weight="bold"),
            ).pack(side="left")

        tk.Label(
            right,
            text="Действующая\nскидка",
            bg=card_bg,
            justify="center",
            font=build_font(11, weight="bold"),
        ).pack(anchor="n", pady=(8, 0))

        tk.Label(
            right,
            text=f"{safe_decimal_text(product.discount_percent)}%",
            bg=card_bg,
            fg="black",
            font=build_font(14, weight="bold"),
        ).pack(anchor="n", pady=(6, 10))
