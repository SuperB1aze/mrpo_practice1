from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

PRODUCTS_FILE = BASE_DIR / "Tovar.xlsx"
USERS_FILE = BASE_DIR / "user_import.xlsx"
ORDERS_FILE = BASE_DIR / "Заказ_import.xlsx"
PICKUP_FILE = BASE_DIR / "Пункты выдачи_import.xlsx"

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "postgres",
    "user": "postgres",
    "password": "postgres",
}
