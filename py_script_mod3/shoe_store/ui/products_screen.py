from __future__ import annotations

from decimal import Decimal
import tkinter as tk
from tkinter import messagebox, ttk

from ..config import (
    APP_TITLE,
    COLOR_ACCENT,
    COLOR_BG,
    COLOR_BG_SECONDARY,
    COLOR_DISCOUNT,
    COLOR_OUT_OF_STOCK,
    COLOR_PRICE_OLD,
)
from ..database import ProductInOrderError
from ..images import load_tk_image, resolve_product_image_path
from ..models import ProductRow, UserSession
from ..utils import build_font, normalize_role_name, safe_decimal_text
from .product_form import ProductFormWindow


class ProductsScreen(tk.Frame):
    SORT_NONE = "Без сортировки"
    SORT_STOCK_ASC = "Остаток: по возрастанию"
    SORT_STOCK_DESC = "Остаток: по убыванию"

    def __init__(self, master, session: UserSession) -> None:
        super().__init__(master, bg=COLOR_BG)

        self.master_app = master
        self.session = session
        self.role_code = normalize_role_name(session.role_name)

        self.search_var = tk.StringVar()
        self.supplier_var = tk.StringVar(value="Все поставщики")
        self.sort_var = tk.StringVar(value=self.SORT_NONE)

        self.all_products: list[ProductRow] = []
        self.image_cache = []
        self.product_form_window: ProductFormWindow | None = None

        self.search_entry: tk.Entry | None = None
        self.supplier_combobox: ttk.Combobox | None = None
        self.sort_combobox: ttk.Combobox | None = None

        self._build_ui()
        self._bind_realtime_filters()
        self._load_products()

    def _build_ui(self) -> None:
        self.master.title(f"{APP_TITLE} - Список товаров")

        header = tk.Frame(self, bg=COLOR_BG_SECONDARY, padx=12, pady=12)
        header.pack(fill="x")

        title_label = tk.Label(
            header,
            text=self._get_role_title(),
            bg=COLOR_BG_SECONDARY,
            font=build_font(18, weight="bold"),
        )
        title_label.pack(side="left")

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
            self._build_manager_controls(action_bar)

            tk.Button(
                action_bar,
                text="Заказы",
                command=self._show_orders_stub,
            ).pack(side="left", padx=(8, 0))

        if self.role_code == "admin":
            tk.Button(
                action_bar,
                text="Добавить товар",
                command=self._open_add_product_form,
            ).pack(side="left", padx=(8, 0))

        tk.Button(
            action_bar,
            text="Назад к входу",
            command=self.master_app.show_login_screen,
        ).pack(side="right")

        list_container = tk.Frame(self, bg=COLOR_BG)
        list_container.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        self.canvas = tk.Canvas(
            list_container,
            bg=COLOR_BG,
            highlightthickness=0,
        )
        self.canvas.pack(side="left", fill="both", expand=True)

        scrollbar = tk.Scrollbar(
            list_container,
            orient="vertical",
            command=self.canvas.yview,
        )
        scrollbar.pack(side="right", fill="y")

        self.canvas.configure(yscrollcommand=scrollbar.set)

        self.scrollable_frame = tk.Frame(self.canvas, bg=COLOR_BG)
        self.canvas_window = self.canvas.create_window(
            (0, 0),
            window=self.scrollable_frame,
            anchor="nw",
        )

        self.scrollable_frame.bind("<Configure>", self._on_frame_configure)
        self.canvas.bind("<Configure>", self._on_canvas_configure)

    def _build_manager_controls(self, action_bar: tk.Frame) -> None:
        tk.Label(action_bar, text="Поиск:", bg=COLOR_BG).pack(side="left", padx=(16, 4))
        self.search_entry = tk.Entry(action_bar, textvariable=self.search_var, width=30)
        self.search_entry.pack(side="left")

        tk.Label(action_bar, text="Поставщик:", bg=COLOR_BG).pack(side="left", padx=(10, 4))
        self.supplier_combobox = ttk.Combobox(
            action_bar,
            textvariable=self.supplier_var,
            values=["Все поставщики"],
            width=24,
            state="readonly",
        )
        self.supplier_combobox.pack(side="left")

        tk.Label(action_bar, text="Сортировка:", bg=COLOR_BG).pack(side="left", padx=(10, 4))
        self.sort_combobox = ttk.Combobox(
            action_bar,
            textvariable=self.sort_var,
            values=[self.SORT_NONE, self.SORT_STOCK_ASC, self.SORT_STOCK_DESC],
            width=24,
            state="readonly",
        )
        self.sort_combobox.pack(side="left")

    def _bind_realtime_filters(self) -> None:
        if self.role_code not in {"manager", "admin"}:
            return

        self.search_var.trace_add("write", lambda *_: self._apply_filters())
        self.supplier_var.trace_add("write", lambda *_: self._apply_filters())
        self.sort_var.trace_add("write", lambda *_: self._apply_filters())

    def _on_frame_configure(self, _event) -> None:
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))

    def _on_canvas_configure(self, event) -> None:
        self.canvas.itemconfig(self.canvas_window, width=event.width)

    def _get_role_title(self) -> str:
        if self.role_code == "guest":
            return "Список товаров - режим гостя"
        if self.role_code == "client":
            return "Список товаров - авторизованный клиент"
        if self.role_code == "manager":
            return "Список товаров - менеджер"
        if self.role_code == "admin":
            return "Список товаров - администратор"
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
        try:
            self.all_products = self.master_app.database.fetch_products()
        except Exception as error:
            messagebox.showerror(
                "Ошибка загрузки",
                "Не удалось загрузить товары из базы данных.\n\n"
                f"Подробности: {error}",
                parent=self,
            )
            return

        self._refresh_supplier_filter_values()
        self._apply_filters()

    def _refresh_supplier_filter_values(self) -> None:
        if self.supplier_combobox is None:
            return

        unique_suppliers = sorted({product.supplier_name for product in self.all_products})
        values = ["Все поставщики", *unique_suppliers]

        current_value = self.supplier_var.get().strip()
        self.supplier_combobox.configure(values=values)

        if current_value in values:
            self.supplier_var.set(current_value)
        else:
            self.supplier_var.set("Все поставщики")

    def _apply_filters(self) -> None:
        filtered_products = list(self.all_products)

        if self.role_code in {"manager", "admin"}:
            supplier_filter = self.supplier_var.get().strip()
            if supplier_filter and supplier_filter != "Все поставщики":
                filtered_products = [
                    product for product in filtered_products if product.supplier_name == supplier_filter
                ]

            search_text = self.search_var.get().strip().lower()
            if search_text:
                search_tokens = [token for token in search_text.split() if token]
                if search_tokens:
                    filtered_products = [
                        product
                        for product in filtered_products
                        if self._matches_search(product, search_tokens)
                    ]

            if self.sort_var.get() == self.SORT_STOCK_ASC:
                filtered_products.sort(key=lambda product: product.stock_quantity)
            elif self.sort_var.get() == self.SORT_STOCK_DESC:
                filtered_products.sort(key=lambda product: product.stock_quantity, reverse=True)

        self._render_products(filtered_products)

    def _matches_search(self, product: ProductRow, search_tokens: list[str]) -> bool:
        text_blob = " ".join(
            [
                product.article,
                product.product_name,
                product.category_name,
                product.description or "",
                product.manufacturer_name,
                product.supplier_name,
                product.unit_name,
            ]
        ).lower()

        return all(token in text_blob for token in search_tokens)

    def _render_products(self, products: list[ProductRow]) -> None:
        for widget in self.scrollable_frame.winfo_children():
            widget.destroy()

        self.image_cache.clear()

        if not products:
            empty_label = tk.Label(
                self.scrollable_frame,
                text="Товары не найдены. Уточните фильтр или поисковый запрос.",
                bg=COLOR_BG,
                font=build_font(14),
            )
            empty_label.pack(pady=20)
            return

        for product in products:
            self._create_product_card(product)

    def _show_orders_stub(self) -> None:
        messagebox.showinfo(
            "Заказы",
            "Раздел заказов недоступен в текущей версии приложения.",
            parent=self,
        )

    def _create_product_card(self, product: ProductRow) -> None:
        card_bg = COLOR_BG
        if product.stock_quantity == 0:
            card_bg = COLOR_OUT_OF_STOCK
        elif product.discount_percent > Decimal("15"):
            card_bg = COLOR_DISCOUNT

        card = tk.Frame(
            self.scrollable_frame,
            bg=card_bg,
            bd=2,
            relief="solid",
        )
        card.pack(fill="x", pady=(0, 10))
        card.grid_columnconfigure(1, weight=1)

        left = tk.Frame(card, bg=card_bg, bd=1, relief="solid", padx=8, pady=8)
        left.grid(row=0, column=0, sticky="ns", padx=(6, 0), pady=6)

        center = tk.Frame(card, bg=card_bg, bd=1, relief="solid", padx=10, pady=8)
        center.grid(row=0, column=1, sticky="nsew", padx=0, pady=6)

        right = tk.Frame(card, bg=card_bg, bd=1, relief="solid", width=170, padx=8, pady=8)
        right.grid(row=0, column=2, sticky="ns", padx=(0, 6), pady=6)
        right.grid_propagate(False)

        image_path = resolve_product_image_path(product)
        image = load_tk_image(image_path, (150, 100))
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

        description_text = product.description or "Описание отсутствует"
        tk.Label(
            details,
            text=f"Описание: {description_text}",
            bg=card_bg,
            anchor="w",
            justify="left",
            wraplength=560,
        ).pack(fill="x")

        tk.Label(details, text=f"Производитель: {product.manufacturer_name}", bg=card_bg, anchor="w").pack(
            fill="x"
        )
        tk.Label(details, text=f"Поставщик: {product.supplier_name}", bg=card_bg, anchor="w").pack(fill="x")
        tk.Label(details, text=f"Единица измерения: {product.unit_name}", bg=card_bg, anchor="w").pack(
            fill="x"
        )
        tk.Label(details, text=f"Количество на складе: {product.stock_quantity}", bg=card_bg, anchor="w").pack(
            fill="x"
        )

        price_frame = tk.Frame(details, bg=card_bg)
        price_frame.pack(fill="x", pady=(6, 0))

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
            font=build_font(14, weight="bold"),
        ).pack(anchor="n", pady=(6, 10))

        if self.role_code == "admin":
            buttons = tk.Frame(right, bg=card_bg)
            buttons.pack(fill="x", side="bottom", pady=(8, 0))

            tk.Button(
                buttons,
                text="Редактировать",
                command=lambda p=product: self._open_edit_product_form(p),
            ).pack(fill="x")

            tk.Button(
                buttons,
                text="Удалить",
                command=lambda p=product: self._delete_product(p),
            ).pack(fill="x", pady=(6, 0))

            self._bind_double_click_for_edit(card, product)

    def _bind_double_click_for_edit(self, widget: tk.Widget, product: ProductRow) -> None:
        if isinstance(widget, tk.Button):
            return

        widget.bind("<Double-Button-1>", lambda _event: self._open_edit_product_form(product))
        for child in widget.winfo_children():
            self._bind_double_click_for_edit(child, product)

    def _open_add_product_form(self) -> None:
        self._open_product_form(product=None)

    def _open_edit_product_form(self, product: ProductRow) -> None:
        self._open_product_form(product=product)

    def _open_product_form(self, product: ProductRow | None) -> None:
        if self.role_code != "admin":
            messagebox.showwarning(
                "Доступ запрещен",
                "Добавление и редактирование товаров доступно только администратору.",
                parent=self,
            )
            return

        if self.product_form_window is not None and self.product_form_window.winfo_exists():
            self.product_form_window.focus_force()
            messagebox.showinfo(
                "Форма уже открыта",
                "Закройте текущее окно редактирования перед открытием другого.",
                parent=self,
            )
            return

        self.product_form_window = ProductFormWindow(
            master=self,
            database=self.master_app.database,
            product=product,
            on_saved=self._load_products,
            on_closed=self._on_product_form_closed,
        )

    def _on_product_form_closed(self) -> None:
        self.product_form_window = None

    def _delete_product(self, product: ProductRow) -> None:
        if self.role_code != "admin":
            return

        approved = messagebox.askyesno(
            "Подтверждение удаления",
            "Удаление товара необратимо.\n\n"
            f"Товар: {product.product_name} ({product.article})\n"
            "Продолжить?",
            icon=messagebox.WARNING,
            parent=self,
        )
        if not approved:
            return

        try:
            self.master_app.database.delete_product(product.product_id)
            messagebox.showinfo(
                "Товар удален",
                "Товар успешно удален.",
                parent=self,
            )
            self._load_products()
        except ProductInOrderError as error:
            messagebox.showerror(
                "Удаление запрещено",
                str(error),
                parent=self,
            )
        except Exception as error:
            messagebox.showerror(
                "Ошибка удаления",
                "Не удалось удалить товар.\n\n"
                f"Подробности: {error}",
                parent=self,
            )
