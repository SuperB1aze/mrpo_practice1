from __future__ import annotations

from pathlib import Path
import re
from uuid import uuid4

from PIL import Image, ImageOps, ImageTk

from .config import (
    BASE_DIR,
    COLOR_BG,
    DEFAULT_IMAGE,
    IMAGE_EXTENSIONS,
    MAX_IMAGE_SIZE,
    PICS_DIR,
)
from .models import ProductRow

PROTECTED_IMAGE_NAMES = {
    "picture.png",
    "icon.png",
    "icon.jpg",
    "icon.ico",
}


def resolve_image_path(photo_path: str | None) -> Path:
    if photo_path:
        raw = str(photo_path).strip().strip('"\'')
        if raw:
            candidate = Path(raw.replace("\\", "/"))

            if candidate.is_absolute() and candidate.is_file():
                return candidate

            search_paths = [
                BASE_DIR / candidate,
                PICS_DIR / candidate,
                BASE_DIR / candidate.name,
                PICS_DIR / candidate.name,
            ]

            for possible_path in search_paths:
                if possible_path.is_file():
                    return possible_path

            if candidate.suffix == "":
                for extension in IMAGE_EXTENSIONS:
                    for prefix in (BASE_DIR, PICS_DIR):
                        extended_full = prefix / f"{candidate}{extension}"
                        if extended_full.is_file():
                            return extended_full

                        extended_name = prefix / f"{candidate.name}{extension}"
                        if extended_name.is_file():
                            return extended_name

            target_name = candidate.name.lower()
            if target_name:
                for folder in (PICS_DIR, BASE_DIR):
                    if not folder.exists():
                        continue
                    for file_path in folder.iterdir():
                        if file_path.is_file() and file_path.name.lower() == target_name:
                            return file_path

    return DEFAULT_IMAGE


def resolve_product_image_path(product: ProductRow) -> Path:
    image_path = resolve_image_path(product.photo_path)
    if image_path != DEFAULT_IMAGE and image_path.is_file():
        return image_path

    lookup_keys = {
        str(product.product_id).lower(),
        product.article.strip().lower(),
    }

    if PICS_DIR.exists():
        for file_path in PICS_DIR.iterdir():
            if not file_path.is_file():
                continue
            if file_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            if file_path.stem.lower() in lookup_keys:
                return file_path

    return DEFAULT_IMAGE


def load_tk_image(path: Path, size: tuple[int, int]) -> ImageTk.PhotoImage:
    image_path = path if path.is_file() else DEFAULT_IMAGE

    if image_path.is_file():
        image = Image.open(image_path)
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGBA")
        image = ImageOps.contain(image, size)

        canvas = Image.new("RGBA", size, COLOR_BG)
        x_offset = (size[0] - image.width) // 2
        y_offset = (size[1] - image.height) // 2
        canvas.paste(image, (x_offset, y_offset), image)
        return ImageTk.PhotoImage(canvas.convert("RGB"))

    fallback = Image.new("RGB", size, COLOR_BG)
    return ImageTk.PhotoImage(fallback)


def _safe_stem(value: str) -> str:
    cleaned = re.sub(r"[^a-zA-Z0-9_-]+", "_", value.strip())
    cleaned = cleaned.strip("_")
    if not cleaned:
        return "product"
    return cleaned[:40]


def store_uploaded_image(source_path: Path, stem_hint: str) -> str:
    PICS_DIR.mkdir(parents=True, exist_ok=True)

    image = Image.open(source_path)
    image = ImageOps.exif_transpose(image)
    image = image.convert("RGB")

    contained = ImageOps.contain(image, MAX_IMAGE_SIZE)
    canvas = Image.new("RGB", MAX_IMAGE_SIZE, COLOR_BG)

    x_offset = (MAX_IMAGE_SIZE[0] - contained.width) // 2
    y_offset = (MAX_IMAGE_SIZE[1] - contained.height) // 2
    canvas.paste(contained, (x_offset, y_offset))

    target_name = f"{_safe_stem(stem_hint)}_{uuid4().hex[:8]}.jpg"
    target_path = PICS_DIR / target_name
    canvas.save(target_path, format="JPEG", quality=88, optimize=True)

    return str(Path("pics") / target_name)


def is_deletable_managed_image(photo_path: str | None) -> bool:
    if not photo_path:
        return False

    resolved = resolve_image_path(photo_path)
    if not resolved.exists():
        return False

    if resolved.parent != PICS_DIR:
        return False

    return resolved.name.lower() not in PROTECTED_IMAGE_NAMES


def remove_image_file(photo_path: str | None) -> None:
    if not is_deletable_managed_image(photo_path):
        return

    resolved = resolve_image_path(photo_path)
    try:
        resolved.unlink(missing_ok=True)
    except OSError:
        pass
