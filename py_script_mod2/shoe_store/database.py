from __future__ import annotations

from decimal import Decimal

import psycopg

from .config import DB_CONFIG
from .models import ProductRow, UserSession


class Database:
    def __init__(self, config: dict[str, object]) -> None:
        self.config = config

    def get_connection(self) -> psycopg.Connection:
        return psycopg.connect(**self.config)

    def ping(self) -> None:
        with self.get_connection() as connection:
            connection.execute("select 1")

    def authenticate_user(self, login: str, password_text: str) -> UserSession | None:
        sql = """
            select
                u.user_id,
                u.full_name,
                r.role_name
            from public.app_users u
            join public.roles r on r.role_id = u.role_id
            where u.login = %s
              and u.password_text = %s
            limit 1
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql, (login, password_text))
                row = cursor.fetchone()

        if row is None:
            return None

        return UserSession(
            user_id=row[0],
            full_name=row[1],
            role_name=str(row[2]),
            is_guest=False,
        )

    def fetch_products(self) -> list[ProductRow]:
        sql = """
            select
                p.product_id,
                p.article,
                p.product_name,
                c.category_name,
                p.description,
                m.manufacturer_name,
                s.supplier_name,
                p.price,
                u.unit_name,
                p.stock_quantity,
                p.discount_percent,
                round(p.price * (1 - p.discount_percent / 100.0), 2) as final_price,
                p.photo_path
            from public.products p
            join public.categories c on c.category_id = p.category_id
            join public.manufacturers m on m.manufacturer_id = p.manufacturer_id
            join public.suppliers s on s.supplier_id = p.supplier_id
            join public.units u on u.unit_id = p.unit_id
            order by p.product_name
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(sql)
                rows = cursor.fetchall()

        return [
            ProductRow(
                product_id=row[0],
                article=str(row[1]),
                product_name=str(row[2]),
                category_name=str(row[3]),
                description=row[4],
                manufacturer_name=str(row[5]),
                supplier_name=str(row[6]),
                price=Decimal(str(row[7])),
                unit_name=str(row[8]),
                stock_quantity=int(row[9]),
                discount_percent=Decimal(str(row[10])),
                final_price=Decimal(str(row[11])),
                photo_path=row[12],
            )
            for row in rows
        ]
