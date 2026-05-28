from __future__ import annotations

from decimal import Decimal, InvalidOperation
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from ..config import APP_TITLE, COLOR_ACCENT, COLOR_BG, DEFAULT_IMAGE, IMAGE_EXTENSIONS
from ..database import Database
from ..images import load_tk_image, remove_image_file, resolve_image_path, store_uploaded_image
from ..models import ProductPayload, ProductRow
from ..utils import build_font


class ProductFormWindow(tk.Toplevel):
    def __init__(
        self,
        master: tk.Misc,
        database: Database,
        product: ProductRow | None,
        on_saved,
        on_closed,
    ) -> None:
        super().__init__(master)

        self.database = database
        self.product = product
        self.on_saved = on_saved
        self.on_closed = on_closed

        self.is_edit = product is not None
        self.original_photo_path = product.photo_path if product else None
        self.current_photo_path = self.original_photo_path
        self.selected_image_source: Path | None = None
        self.remove_image_requested = False
        self.preview_image = None

        self.category_names: list[str] = []
        self.manufacturer_names: list[str] = []
        self.supplier_names: list[str] = []
        self.unit_names: list[str] = []

        self._build_variables()

        self.title(
            f"{APP_TITLE} - {'Редактирование товара' if self.is_edit else 'Добавление товара'}"
        )
        self.configure(bg=COLOR_BG)
        self.resizable(False, False)
        self.protocol("WM_DELETE_WINDOW", self._close_window)

        try:
            self._load_reference_data()
            self._build_ui()
            self._load_product_data_if_edit()
        except Exception as error:
            messagebox.showerror(
                "Ошибка загрузки",
                "Не удалось открыть форму товара.\n\n"
                f"Подробности: {error}",
                parent=self,
            )
            self.after(0, self._close_window)
            return

        # Захват ввода делаем только после отображения окна,
        # иначе на некоторых системах tkinter выбрасывает:
        # "grab failed: window not viewable".
        self.after_idle(self._activate_modal_state)

    def _build_variables(self) -> None:
        self.article_var = tk.StringVar()
        self.name_var = tk.StringVar()
        self.category_var = tk.StringVar()
        self.manufacturer_var = tk.StringVar()
        self.supplier_var = tk.StringVar()
        self.price_var = tk.StringVar()
        self.unit_var = tk.StringVar()
        self.stock_var = tk.StringVar()
        self.discount_var = tk.StringVar()

    def _load_reference_data(self) -> None:
        self.category_names = self.database.fetch_categories()
        self.manufacturer_names = self.database.fetch_manufacturers()
        self.supplier_names = self.database.fetch_suppliers()
        self.unit_names = self.database.fetch_units()

    def _build_ui(self) -> None:
        root = tk.Frame(self, bg=COLOR_BG, padx=14, pady=14)
        root.pack(fill="both", expand=True)

        title_text = "Редактирование товара" if self.is_edit else "Добавление товара"
        tk.Label(
            root,
            text=title_text,
            bg=COLOR_BG,
            font=build_font(16, weight="bold"),
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 12))

        if self.is_edit and self.product is not None:
            tk.Label(root, text="ID", bg=COLOR_BG).grid(row=1, column=0, sticky="w")
            id_entry = tk.Entry(root, width=25)
            id_entry.grid(row=1, column=1, sticky="ew", pady=(0, 6))
            id_entry.insert(0, str(self.product.product_id))
            id_entry.configure(state="readonly")
            fields_start_row = 2
        else:
            fields_start_row = 1

        self._create_label_and_entry(root, "Артикул", self.article_var, fields_start_row)
        self._create_label_and_entry(root, "Наименование товара", self.name_var, fields_start_row + 1)

        tk.Label(root, text="Категория", bg=COLOR_BG).grid(
            row=fields_start_row + 2,
            column=0,
            sticky="w",
            pady=(0, 6),
        )
        self.category_combobox = ttk.Combobox(
            root,
            textvariable=self.category_var,
            values=self.category_names,
            state="readonly",
        )
        self.category_combobox.grid(row=fields_start_row + 2, column=1, sticky="ew", pady=(0, 6))

        tk.Label(root, text="Описание", bg=COLOR_BG).grid(
            row=fields_start_row + 3,
            column=0,
            sticky="nw",
            pady=(0, 6),
        )
        self.description_text = tk.Text(root, width=40, height=5, wrap="word")
        self.description_text.grid(row=fields_start_row + 3, column=1, sticky="ew", pady=(0, 6))

        tk.Label(root, text="Производитель", bg=COLOR_BG).grid(
            row=fields_start_row + 4,
            column=0,
            sticky="w",
            pady=(0, 6),
        )
        self.manufacturer_combobox = ttk.Combobox(
            root,
            textvariable=self.manufacturer_var,
            values=self.manufacturer_names,
            state="readonly",
        )
        self.manufacturer_combobox.grid(
            row=fields_start_row + 4,
            column=1,
            sticky="ew",
            pady=(0, 6),
        )

        tk.Label(root, text="Поставщик", bg=COLOR_BG).grid(
            row=fields_start_row + 5,
            column=0,
            sticky="w",
            pady=(0, 6),
        )
        self.supplier_combobox = ttk.Combobox(
            root,
            textvariable=self.supplier_var,
            values=self.supplier_names,
            state="normal",
        )
        self.supplier_combobox.grid(row=fields_start_row + 5, column=1, sticky="ew", pady=(0, 6))

        self._create_label_and_entry(root, "Цена", self.price_var, fields_start_row + 6)

        tk.Label(root, text="Единица измерения", bg=COLOR_BG).grid(
            row=fields_start_row + 7,
            column=0,
            sticky="w",
            pady=(0, 6),
        )
        self.unit_combobox = ttk.Combobox(
            root,
            textvariable=self.unit_var,
            values=self.unit_names,
            state="normal",
        )
        self.unit_combobox.grid(row=fields_start_row + 7, column=1, sticky="ew", pady=(0, 6))

        self._create_label_and_entry(root, "Количество на складе", self.stock_var, fields_start_row + 8)
        self._create_label_and_entry(root, "Скидка (%)", self.discount_var, fields_start_row + 9)

        tk.Label(root, text="Фото товара", bg=COLOR_BG).grid(
            row=fields_start_row + 10,
            column=0,
            sticky="nw",
            pady=(6, 6),
        )

        photo_frame = tk.Frame(root, bg=COLOR_BG)
        photo_frame.grid(row=fields_start_row + 10, column=1, sticky="w", pady=(6, 6))

        self.photo_preview_label = tk.Label(photo_frame, bg=COLOR_BG)
        self.photo_preview_label.pack(anchor="w")

        buttons_row = tk.Frame(photo_frame, bg=COLOR_BG)
        buttons_row.pack(anchor="w", pady=(8, 0))

        tk.Button(
            buttons_row,
            text="Выбрать изображение",
            command=self._choose_image,
        ).pack(side="left")

        tk.Button(
            buttons_row,
            text="Убрать изображение",
            command=self._clear_image,
        ).pack(side="left", padx=(8, 0))

        actions = tk.Frame(root, bg=COLOR_BG)
        actions.grid(row=fields_start_row + 11, column=0, columnspan=2, sticky="e", pady=(14, 0))

        tk.Button(actions, text="Назад", command=self._close_window).pack(side="left", padx=(0, 8))
        tk.Button(
            actions,
            text="Сохранить",
            bg=COLOR_ACCENT,
            activebackground=COLOR_ACCENT,
            command=self._save,
        ).pack(side="left")

        root.grid_columnconfigure(1, weight=1)

        self._refresh_preview()

    def _create_label_and_entry(
        self,
        root: tk.Frame,
        label: str,
        variable: tk.StringVar,
        row: int,
    ) -> None:
        tk.Label(root, text=label, bg=COLOR_BG).grid(row=row, column=0, sticky="w", pady=(0, 6))
        tk.Entry(root, textvariable=variable, width=45).grid(
            row=row,
            column=1,
            sticky="ew",
            pady=(0, 6),
        )

    def _load_product_data_if_edit(self) -> None:
        if not self.is_edit or self.product is None:
            return

        self.article_var.set(self.product.article)
        self.name_var.set(self.product.product_name)
        self.category_var.set(self.product.category_name)
        self.description_text.insert("1.0", self.product.description or "")
        self.manufacturer_var.set(self.product.manufacturer_name)
        self.supplier_var.set(self.product.supplier_name)
        self.price_var.set(str(self.product.price).replace(".", ","))
        self.unit_var.set(self.product.unit_name)
        self.stock_var.set(str(self.product.stock_quantity))
        self.discount_var.set(str(self.product.discount_percent).replace(".", ","))

    def _choose_image(self) -> None:
        filetypes = [
            (
                "Изображения",
                "*.jpg *.jpeg *.png *.bmp *.webp",
            ),
            ("Все файлы", "*.*"),
        ]
        selected = filedialog.askopenfilename(
            parent=self,
            title="Выберите изображение товара",
            filetypes=filetypes,
        )

        if not selected:
            return

        path = Path(selected)
        if path.suffix.lower() not in IMAGE_EXTENSIONS:
            messagebox.showerror(
                "Некорректный формат",
                "Выбранный файл не является поддерживаемым изображением.",
                parent=self,
            )
            return

        self.selected_image_source = path
        self.remove_image_requested = False
        self.current_photo_path = str(path)
        self._refresh_preview()

    def _clear_image(self) -> None:
        self.selected_image_source = None
        self.remove_image_requested = True
        self.current_photo_path = None
        self._refresh_preview()

    def _refresh_preview(self) -> None:
        source_path = resolve_image_path(self.current_photo_path)
        if self.remove_image_requested:
            source_path = DEFAULT_IMAGE

        self.preview_image = load_tk_image(source_path, (300, 200))
        self.photo_preview_label.configure(image=self.preview_image)

    def _save(self) -> None:
        try:
            payload = self._build_payload()
        except ValueError as error:
            messagebox.showerror(
                "Ошибка валидации",
                str(error),
                parent=self,
            )
            return
        except Exception as error:
            messagebox.showerror(
                "Ошибка",
                f"Не удалось подготовить данные товара.\n\nПодробности: {error}",
                parent=self,
            )
            return

        previous_photo = self.original_photo_path
        new_photo_path = payload.photo_path
        created_image_path: str | None = None

        try:
            if self.selected_image_source is not None:
                product_id_for_name = (
                    self.product.product_id if self.is_edit and self.product else self.database.get_next_product_id()
                )
                stem_hint = f"product_{product_id_for_name}_{payload.article}"
                created_image_path = store_uploaded_image(self.selected_image_source, stem_hint)
                payload.photo_path = created_image_path
                new_photo_path = created_image_path

            if self.is_edit and self.product is not None:
                self.database.update_product(self.product.product_id, payload)
                success_title = "Товар обновлен"
                success_text = "Данные товара успешно сохранены."
            else:
                self.database.create_product(payload)
                success_title = "Товар добавлен"
                success_text = "Новый товар успешно добавлен в базу данных."

            # Старое фото удаляется только после успешного сохранения,
            # чтобы не потерять изображение при ошибке в БД.
            if previous_photo and previous_photo != new_photo_path:
                usage_count = self.database.count_products_with_photo_path(previous_photo)
                if usage_count == 0:
                    remove_image_file(previous_photo)

            messagebox.showinfo(success_title, success_text, parent=self)
            self.on_saved()
            self._close_window()
        except Exception as error:
            if created_image_path:
                remove_image_file(created_image_path)

            messagebox.showerror(
                "Ошибка сохранения",
                "Не удалось сохранить изменения товара.\n\n"
                f"Подробности: {error}",
                parent=self,
            )

    def _build_payload(self) -> ProductPayload:
        article = self.article_var.get().strip()
        if not article:
            raise ValueError("Поле «Артикул» обязательно для заполнения.")

        product_name = self.name_var.get().strip()
        if not product_name:
            raise ValueError("Поле «Наименование товара» обязательно для заполнения.")

        category_name = self.category_var.get().strip()
        if not category_name:
            raise ValueError("Выберите категорию товара из списка.")

        manufacturer_name = self.manufacturer_var.get().strip()
        if not manufacturer_name:
            raise ValueError("Выберите производителя из списка.")

        supplier_name = self.supplier_var.get().strip()
        if not supplier_name:
            raise ValueError("Поле «Поставщик» обязательно для заполнения.")

        unit_name = self.unit_var.get().strip()
        if not unit_name:
            raise ValueError("Поле «Единица измерения» обязательно для заполнения.")

        price = self._parse_decimal(self.price_var.get().strip(), "Цена")
        if price < Decimal("0"):
            raise ValueError("Цена не может быть отрицательной.")

        stock_quantity = self._parse_int(self.stock_var.get().strip(), "Количество на складе")
        if stock_quantity < 0:
            raise ValueError("Количество на складе не может быть отрицательным.")

        discount_percent = self._parse_decimal(self.discount_var.get().strip(), "Скидка")
        if discount_percent < Decimal("0") or discount_percent > Decimal("100"):
            raise ValueError("Скидка должна быть в диапазоне от 0 до 100.")

        category_id = self.database.get_category_id_by_name(category_name)
        if category_id is None:
            raise ValueError("Выбранная категория не найдена в базе данных.")

        manufacturer_id = self.database.get_manufacturer_id_by_name(manufacturer_name)
        if manufacturer_id is None:
            raise ValueError("Выбранный производитель не найден в базе данных.")

        supplier_id = self.database.get_or_create_supplier_id(supplier_name)
        unit_id = self.database.get_or_create_unit_id(unit_name)

        description_raw = self.description_text.get("1.0", "end").strip()
        description = description_raw if description_raw else None

        photo_path = None
        if self.is_edit and not self.remove_image_requested:
            photo_path = self.original_photo_path

        return ProductPayload(
            article=article,
            product_name=product_name,
            category_id=category_id,
            description=description,
            manufacturer_id=manufacturer_id,
            supplier_id=supplier_id,
            price=price,
            unit_id=unit_id,
            stock_quantity=stock_quantity,
            discount_percent=discount_percent,
            photo_path=photo_path,
        )

    def _parse_decimal(self, value: str, field_name: str) -> Decimal:
        if not value:
            raise ValueError(f"Поле «{field_name}» обязательно для заполнения.")

        normalized = value.replace(",", ".")
        try:
            return Decimal(normalized)
        except InvalidOperation as error:
            raise ValueError(f"Поле «{field_name}» содержит некорректное число.") from error

    def _parse_int(self, value: str, field_name: str) -> int:
        if not value:
            raise ValueError(f"Поле «{field_name}» обязательно для заполнения.")

        try:
            return int(value)
        except ValueError as error:
            raise ValueError(f"Поле «{field_name}» должно быть целым числом.") from error

    def _close_window(self) -> None:
        try:
            self.grab_release()
        except Exception:
            pass

        self.on_closed()
        self.destroy()

    def _activate_modal_state(self) -> None:
        if not self.winfo_exists():
            return

        try:
            self.deiconify()
            self.lift()
            self.focus_force()
            self.grab_set()
        except tk.TclError:
            # Если окно еще не успело стать отображаемым, повторим чуть позже.
            self.after(30, self._activate_modal_state)
