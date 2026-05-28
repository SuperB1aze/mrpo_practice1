from __future__ import annotations

from decimal import Decimal

import psycopg
from psycopg import sql

from .models import ProductPayload, ProductRow, UserSession


class ProductInOrderError(Exception):
    pass


class Database:
    def __init__(self, config: dict[str, object]) -> None:
        self.config = config

    def get_connection(self) -> psycopg.Connection:
        return psycopg.connect(**self.config)

    def ping(self) -> None:
        with self.get_connection() as connection:
            connection.execute("select 1")

    def authenticate_user(self, login: str, password_text: str) -> UserSession | None:
        query = """
            select
                u.user_id,
                u.full_name,
                r.role_name
            from public.app_users u
            join public.roles r on r.role_id = u.role_id
            where btrim(lower(u.login)) = btrim(lower(%s))
              and btrim(u.password_text) = btrim(%s)
            limit 1
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, (login, password_text))
                row = cursor.fetchone()

        if row is None:
            return None

        return UserSession(
            user_id=int(row[0]),
            full_name=str(row[1]),
            role_name=str(row[2]),
            is_guest=False,
        )

    def fetch_products(self) -> list[ProductRow]:
        query = """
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
            order by p.product_name, p.article
        """

        products: list[ProductRow] = []

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()

        for row in rows:
            products.append(
                ProductRow(
                    product_id=int(row[0]),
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
            )

        return products

    def fetch_categories(self) -> list[str]:
        return self._fetch_lookup_names("categories", "category_name")

    def fetch_manufacturers(self) -> list[str]:
        return self._fetch_lookup_names("manufacturers", "manufacturer_name")

    def fetch_suppliers(self) -> list[str]:
        return self._fetch_lookup_names("suppliers", "supplier_name")

    def fetch_units(self) -> list[str]:
        return self._fetch_lookup_names("units", "unit_name")

    def get_next_product_id(self) -> int:
        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute("select coalesce(max(product_id), 0) + 1 from public.products")
                value = cursor.fetchone()[0]
                return int(value)

    def get_category_id_by_name(self, category_name: str) -> int | None:
        return self._find_lookup_id(
            table_name="categories",
            id_column="category_id",
            name_column="category_name",
            value=category_name,
        )

    def get_manufacturer_id_by_name(self, manufacturer_name: str) -> int | None:
        return self._find_lookup_id(
            table_name="manufacturers",
            id_column="manufacturer_id",
            name_column="manufacturer_name",
            value=manufacturer_name,
        )

    def get_or_create_supplier_id(self, supplier_name: str) -> int:
        return self._get_or_create_lookup_id(
            table_name="suppliers",
            id_column="supplier_id",
            name_column="supplier_name",
            value=supplier_name,
        )

    def get_or_create_unit_id(self, unit_name: str) -> int:
        return self._get_or_create_lookup_id(
            table_name="units",
            id_column="unit_id",
            name_column="unit_name",
            value=unit_name,
        )

    def create_product(self, payload: ProductPayload) -> int:
        query = """
            insert into public.products (
                article,
                product_name,
                unit_id,
                price,
                supplier_id,
                manufacturer_id,
                category_id,
                discount_percent,
                stock_quantity,
                description,
                photo_path
            )
            values (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            returning product_id
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    query,
                    (
                        payload.article,
                        payload.product_name,
                        payload.unit_id,
                        payload.price,
                        payload.supplier_id,
                        payload.manufacturer_id,
                        payload.category_id,
                        payload.discount_percent,
                        payload.stock_quantity,
                        payload.description,
                        payload.photo_path,
                    ),
                )
                product_id = int(cursor.fetchone()[0])

            connection.commit()

        return product_id

    def update_product(self, product_id: int, payload: ProductPayload) -> None:
        query = """
            update public.products
            set
                article = %s,
                product_name = %s,
                unit_id = %s,
                price = %s,
                supplier_id = %s,
                manufacturer_id = %s,
                category_id = %s,
                discount_percent = %s,
                stock_quantity = %s,
                description = %s,
                photo_path = %s
            where product_id = %s
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    query,
                    (
                        payload.article,
                        payload.product_name,
                        payload.unit_id,
                        payload.price,
                        payload.supplier_id,
                        payload.manufacturer_id,
                        payload.category_id,
                        payload.discount_percent,
                        payload.stock_quantity,
                        payload.description,
                        payload.photo_path,
                        product_id,
                    ),
                )

            connection.commit()

    def delete_product(self, product_id: int) -> None:
        if self.is_product_in_order(product_id):
            raise ProductInOrderError(
                "Товар нельзя удалить, потому что он присутствует в одном или нескольких заказах."
            )

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(
                    "delete from public.products where product_id = %s",
                    (product_id,),
                )
            connection.commit()

    def is_product_in_order(self, product_id: int) -> bool:
        query = """
            select 1
            from public.order_items
            where product_id = %s
            limit 1
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, (product_id,))
                return cursor.fetchone() is not None

    def count_products_with_photo_path(self, photo_path: str | None) -> int:
        if not photo_path:
            return 0

        query = """
            select count(*)
            from public.products
            where photo_path = %s
        """

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, (photo_path,))
                row = cursor.fetchone()
                return int(row[0])

    def _fetch_lookup_names(self, table_name: str, name_column: str) -> list[str]:
        query = sql.SQL("""
            select {name_column}
            from public.{table_name}
            order by {name_column}
        """).format(
            name_column=sql.Identifier(name_column),
            table_name=sql.Identifier(table_name),
        )

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query)
                rows = cursor.fetchall()

        return [str(row[0]) for row in rows]

    def _find_lookup_id(
        self,
        table_name: str,
        id_column: str,
        name_column: str,
        value: str,
    ) -> int | None:
        query = sql.SQL("""
            select {id_column}
            from public.{table_name}
            where lower({name_column}) = lower(%s)
            limit 1
        """).format(
            id_column=sql.Identifier(id_column),
            table_name=sql.Identifier(table_name),
            name_column=sql.Identifier(name_column),
        )

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                cursor.execute(query, (value.strip(),))
                row = cursor.fetchone()

        if row is None:
            return None

        return int(row[0])

    def _get_or_create_lookup_id(
        self,
        table_name: str,
        id_column: str,
        name_column: str,
        value: str,
    ) -> int:
        normalized_value = value.strip()

        with self.get_connection() as connection:
            with connection.cursor() as cursor:
                insert_query = sql.SQL("""
                    insert into public.{table_name} ({name_column})
                    values (%s)
                    on conflict ({name_column}) do nothing
                """).format(
                    table_name=sql.Identifier(table_name),
                    name_column=sql.Identifier(name_column),
                )
                cursor.execute(insert_query, (normalized_value,))

                select_query = sql.SQL("""
                    select {id_column}
                    from public.{table_name}
                    where lower({name_column}) = lower(%s)
                    limit 1
                """).format(
                    id_column=sql.Identifier(id_column),
                    table_name=sql.Identifier(table_name),
                    name_column=sql.Identifier(name_column),
                )
                cursor.execute(select_query, (normalized_value,))
                row = cursor.fetchone()

            connection.commit()

        if row is None:
            raise RuntimeError("Не удалось получить идентификатор справочника.")

        return int(row[0])
