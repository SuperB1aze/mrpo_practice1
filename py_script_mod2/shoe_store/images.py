from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageOps, ImageTk

from .config import BASE_DIR, COLOR_BG, DEFAULT_IMAGE, IMAGE_EXTENSIONS, PICS_DIR
from .models import ProductRow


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
                    for prefix in (PICS_DIR, BASE_DIR):
                        for path in (
                            prefix / f"{candidate}{extension}",
                            prefix / f"{candidate.name}{extension}",
                        ):
                            if path.is_file():
                                return path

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

    for folder in (PICS_DIR, BASE_DIR):
        if not folder.exists():
            continue
        for file_path in folder.iterdir():
            if not file_path.is_file():
                continue
            if file_path.suffix.lower() not in IMAGE_EXTENSIONS:
                continue
            if file_path.stem.lower() in lookup_keys:
                return file_path

    return DEFAULT_IMAGE


def load_tk_image(path: Path, size: tuple[int, int]) -> ImageTk.PhotoImage:
    image_path = path if (path is not None and path.is_file()) else DEFAULT_IMAGE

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

    return ImageTk.PhotoImage(Image.new("RGB", size, COLOR_BG))
