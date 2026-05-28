from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal


@dataclass
class UserSession:
    user_id: int | None
    full_name: str
    role_name: str
    is_guest: bool = False


@dataclass
class ProductRow:
    product_id: int
    article: str
    product_name: str
    category_name: str
    description: str | None
    manufacturer_name: str
    supplier_name: str
    price: Decimal
    unit_name: str
    stock_quantity: int
    discount_percent: Decimal
    final_price: Decimal
    photo_path: str | None


@dataclass
class ProductPayload:
    article: str
    product_name: str
    category_id: int
    description: str | None
    manufacturer_id: int
    supplier_id: int
    price: Decimal
    unit_id: int
    stock_quantity: int
    discount_percent: Decimal
    photo_path: str | None
