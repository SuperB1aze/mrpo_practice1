from __future__ import annotations

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
PICS_DIR = BASE_DIR / "pics"

DB_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "dbname": "postgres",
    "user": "postgres",
    "password": "15b834x9",
}

APP_TITLE = "ООО «Обувь»"
FONT_FAMILY = "Times New Roman"

COLOR_BG = "#FFFFFF"
COLOR_BG_SECONDARY = "#7FFF00"
COLOR_ACCENT = "#00FA9A"
COLOR_DISCOUNT = "#2E8B57"
COLOR_OUT_OF_STOCK = "#87CEFA"
COLOR_PRICE_OLD = "#CC0000"

DEFAULT_IMAGE = PICS_DIR / "picture.png"
APP_ICON_ICO = PICS_DIR / "Icon.ico"
APP_ICON_PNG = PICS_DIR / "Icon.png"
MAIN_LOGO = PICS_DIR / "Icon.png"

MAX_IMAGE_SIZE = (300, 200)
IMAGE_EXTENSIONS = (".jpg", ".jpeg", ".png", ".bmp", ".webp")
