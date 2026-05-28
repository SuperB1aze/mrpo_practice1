from __future__ import annotations

from decimal import Decimal

import pandas as pd

from .config import ORDERS_FILE, PICKUP_FILE, PRODUCTS_FILE, USERS_FILE


def normalize_text(value) -> str | None:
    if pd.isna(value):
        return None
    return str(value).strip()


def load_dataframes():
    products_df = pd.read_excel(PRODUCTS_FILE)
    users_df = pd.read_excel(USERS_FILE)
    orders_df = pd.read_excel(ORDERS_FILE)
    pickup_df = pd.read_excel(PICKUP_FILE, header=None, names=["address_text"])

    pickup_df["address_text"] = pickup_df["address_text"].apply(normalize_text)
    pickup_df["pickup_point_id"] = range(1, len(pickup_df) + 1)
    pickup_df = pickup_df[["pickup_point_id", "address_text"]]

    products_df = products_df.rename(
        columns={
            "Артикул": "article",
            "Наименование товара": "product_name",
            "Единица измерения": "unit_name",
            "Цена": "price",
            "Поставщик": "supplier_name",
            "Производитель": "manufacturer_name",
            "Категория товара": "category_name",
            "Действующая скидка": "discount_percent",
            "Кол-во на складе": "stock_quantity",
            "Описание товара": "description",
            "Фото": "photo_path",
        }
    )

    users_df = users_df.rename(
        columns={
            "Роль сотрудника": "role_name",
            "ФИО": "full_name",
            "Логин": "login",
            "Пароль": "password_text",
        }
    )

    orders_df = orders_df.rename(
        columns={
            "Номер заказа": "order_id",
            "Артикул заказа": "order_articles",
            "Дата заказа": "order_date",
            "Дата доставки": "delivery_date",
            "Адрес пункта выдачи": "pickup_point_id",
            "ФИО авторизированного клиента": "customer_full_name",
            "Код для получения": "receive_code",
            "Статус заказа": "status_name",
        }
    )

    for column in [
        "article", "product_name", "unit_name", "supplier_name",
        "manufacturer_name", "category_name", "description", "photo_path",
    ]:
        products_df[column] = products_df[column].apply(normalize_text)

    for column in ["role_name", "full_name", "login", "password_text"]:
        users_df[column] = users_df[column].apply(normalize_text)

    for column in ["order_articles", "customer_full_name", "receive_code", "status_name"]:
        orders_df[column] = orders_df[column].apply(normalize_text)

    products_df["price"] = products_df["price"].apply(lambda x: Decimal(str(x)))
    products_df["discount_percent"] = products_df["discount_percent"].apply(lambda x: Decimal(str(x)))
    products_df["stock_quantity"] = products_df["stock_quantity"].astype(int)

    orders_df["order_id"] = orders_df["order_id"].astype(int)
    orders_df["receive_code"] = orders_df["receive_code"].astype(str).str.strip()
    orders_df["status_name"] = orders_df["status_name"].str.strip()
    orders_df["pickup_point_id"] = orders_df["pickup_point_id"].astype(int)

    orders_df["order_date"] = pd.to_datetime(
        orders_df["order_date"], errors="coerce", dayfirst=True
    ).dt.date

    orders_df["delivery_date"] = pd.to_datetime(
        orders_df["delivery_date"], errors="coerce", dayfirst=True
    ).dt.date

    # в исходных данных есть некорректная дата 30.02.2025 для заказа №7
    # заменяем её на 28.02.2025, чтобы импорт не падал
    orders_df.loc[orders_df["order_id"] == 7, "order_date"] = pd.to_datetime("2025-02-28").date()

    return products_df, users_df, orders_df, pickup_df


def parse_order_items(order_articles: str) -> list[tuple[str, int]]:
    parts = [part.strip() for part in order_articles.split(",")]

    if len(parts) % 2 != 0:
        raise ValueError(f"Некорректное поле состава заказа: {order_articles}")

    return [(parts[i], int(parts[i + 1])) for i in range(0, len(parts), 2)]
