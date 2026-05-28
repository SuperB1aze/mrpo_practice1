from __future__ import annotations

import psycopg

from .config import DB_CONFIG
from .loader import load_dataframes, parse_order_items


def get_connection() -> psycopg.Connection:
    return psycopg.connect(**DB_CONFIG)


def insert_reference_values(
    cursor,
    table_name: str,
    column_name: str,
    values,
) -> None:
    sql = f"""
        insert into public.{table_name} ({column_name})
        values (%s)
        on conflict ({column_name}) do nothing
    """
    for value in values:
        cursor.execute(sql, (value,))


def import_all() -> None:
    products_df, users_df, orders_df, pickup_df = load_dataframes()

    with get_connection() as connection:
        with connection.cursor() as cursor:
            insert_reference_values(
                cursor, "roles", "role_name",
                sorted(users_df["role_name"].dropna().unique()),
            )
            insert_reference_values(
                cursor, "categories", "category_name",
                sorted(products_df["category_name"].dropna().unique()),
            )
            insert_reference_values(
                cursor, "manufacturers", "manufacturer_name",
                sorted(products_df["manufacturer_name"].dropna().unique()),
            )
            insert_reference_values(
                cursor, "suppliers", "supplier_name",
                sorted(products_df["supplier_name"].dropna().unique()),
            )
            insert_reference_values(
                cursor, "units", "unit_name",
                sorted(products_df["unit_name"].dropna().unique()),
            )
            insert_reference_values(
                cursor, "order_statuses", "status_name",
                sorted(orders_df["status_name"].dropna().unique()),
            )

            for _, row in pickup_df.iterrows():
                cursor.execute(
                    """
                    insert into public.pickup_points (pickup_point_id, address_text)
                    overriding system value
                    values (%s, %s)
                    on conflict (pickup_point_id) do nothing
                    """,
                    (int(row["pickup_point_id"]), row["address_text"]),
                )

            for _, row in users_df.iterrows():
                cursor.execute(
                    """
                    insert into public.app_users (full_name, login, password_text, role_id)
                    values (
                        %s, %s, %s,
                        (select role_id from public.roles where role_name = %s)
                    )
                    on conflict (login) do nothing
                    """,
                    (row["full_name"], row["login"], row["password_text"], row["role_name"]),
                )

            for _, row in products_df.iterrows():
                cursor.execute(
                    """
                    insert into public.products (
                        article, product_name, unit_id, price,
                        supplier_id, manufacturer_id, category_id,
                        discount_percent, stock_quantity, description, photo_path
                    )
                    values (
                        %s, %s,
                        (select unit_id from public.units where unit_name = %s),
                        %s,
                        (select supplier_id from public.suppliers where supplier_name = %s),
                        (select manufacturer_id from public.manufacturers where manufacturer_name = %s),
                        (select category_id from public.categories where category_name = %s),
                        %s, %s, %s, %s
                    )
                    on conflict (article) do nothing
                    """,
                    (
                        row["article"], row["product_name"], row["unit_name"],
                        row["price"], row["supplier_name"], row["manufacturer_name"],
                        row["category_name"], row["discount_percent"],
                        row["stock_quantity"], row["description"], row["photo_path"],
                    ),
                )

            for _, row in orders_df.iterrows():
                cursor.execute(
                    """
                    insert into public.orders (
                        order_id, order_date, delivery_date, pickup_point_id,
                        customer_user_id, receive_code, status_id
                    )
                    values (
                        %s, %s, %s, %s,
                        (select user_id from public.app_users where full_name = %s limit 1),
                        %s,
                        (select status_id from public.order_statuses where status_name = %s)
                    )
                    on conflict (order_id) do nothing
                    """,
                    (
                        int(row["order_id"]), row["order_date"], row["delivery_date"],
                        int(row["pickup_point_id"]), row["customer_full_name"],
                        row["receive_code"], row["status_name"],
                    ),
                )

            for _, row in orders_df.iterrows():
                for article, quantity in parse_order_items(row["order_articles"]):
                    cursor.execute(
                        """
                        insert into public.order_items (order_id, product_id, quantity)
                        values (
                            %s,
                            (select product_id from public.products where article = %s),
                            %s
                        )
                        on conflict (order_id, product_id) do update
                        set quantity = excluded.quantity
                        """,
                        (int(row["order_id"]), article, quantity),
                    )

        connection.commit()

    print("Импорт завершён успешно.")
