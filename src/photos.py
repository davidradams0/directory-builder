"""
photos.py — Photo discovery, processing, and placeholder generation
"""
from __future__ import annotations
import os
import io
from typing import Optional, Tuple

from PIL import Image, ImageDraw, ImageFont

EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")


def find_photo(member_id: str, photos_dir: str) -> Optional[str]:
    """Return the path of a member's photo file, or None if not found."""
    for ext in EXTENSIONS:
        path = os.path.join(photos_dir, f"{member_id}{ext}")
        if os.path.exists(path):
            return path
    return None


def find_family_photo(household_id: str, photos_dir: str) -> Optional[str]:
    """Return the path of a household's family photo, or None if not found."""
    for suffix in ("_family", "-family", "_group", ""):
        for ext in EXTENSIONS:
            path = os.path.join(photos_dir, f"{household_id}{suffix}{ext}")
            if os.path.exists(path):
                return path
    return None


def _crop_to_square(img: Image.Image) -> Image.Image:
    """Center-crop an image to a square."""
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    return img.crop((left, top, left + side, top + side))


def process_photo(filepath: str, size: int = 200, grayscale: bool = False) -> io.BytesIO:
    """
    Load, crop to square, resize, and return as PNG bytes.
    size: pixel dimension of the output square
    """
    img = Image.open(filepath).convert("RGB")
    if grayscale:
        img = img.convert("L")
    img = _crop_to_square(img)
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def process_family_photo(filepath: str, width: int = 150, height: int = 120, grayscale: bool = False) -> io.BytesIO:
    """Load, crop to target ratio, resize, and return as PNG bytes."""
    img = Image.open(filepath).convert("RGB")
    if grayscale:
        img = img.convert("L")
    target_ratio = width / height
    w, h = img.size
    current_ratio = w / h

    if current_ratio > target_ratio:
        # wider than target — crop sides
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        img = img.crop((left, 0, left + new_w, h))
    else:
        # taller than target — crop top/bottom
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        img = img.crop((0, top, w, top + new_h))

    img = img.resize((width, height), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def make_initials_avatar(initials: str, size: int = 200,
                          bg_color: Tuple[int,int,int] = (35, 35, 32),
                          text_color: Tuple[int,int,int] = (242, 237, 224),
                          grayscale: bool = False) -> io.BytesIO:
    """
    Generate a square PNG avatar with initials on a dark background.
    """
    if grayscale:
        bg_color = (60, 60, 60)
        text_color = (255, 255, 255)
    
    img = Image.new("RGB", (size, size), bg_color)
    draw = ImageDraw.Draw(img)

    # Try to load a font; fall back to default
    font_size = int(size * 0.38)
    try:
        font_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "assets", "fonts", "PlayfairDisplay-Regular.ttf"
        )
        font = ImageFont.truetype(font_path, font_size)
    except Exception:
        font = ImageFont.load_default()

    text = initials[:2].upper() if initials else "?"
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    x = (size - tw) / 2 - bbox[0]
    y = (size - th) / 2 - bbox[1]
    draw.text((x, y), text, fill=text_color, font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def get_member_image(member_id: str, initials: str, photos_dir: str,
                     size: int = 200, grayscale: bool = False) -> io.BytesIO:
    """
    Return a processed square PNG for a member.
    Uses real photo if available, otherwise generates an initials avatar.
    """
    path = find_photo(member_id, photos_dir)
    if path:
        try:
            return process_photo(path, size, grayscale=grayscale)
        except Exception as e:
            print(f"  ⚠️   Could not process photo {path}: {e} — using initials")

    return make_initials_avatar(initials, size, grayscale=grayscale)


def get_family_image(household_id: str, photos_dir: str,
                     width: int = 150, height: int = 120, grayscale: bool = False) -> Optional[io.BytesIO]:
    """
    Return processed family photo bytes, or None if no family photo exists.
    """
    path = find_family_photo(household_id, photos_dir)
    if path:
        try:
            return process_family_photo(path, width, height, grayscale=grayscale)
        except Exception as e:
            print(f"  ⚠️   Could not process family photo {path}: {e}")
    return None
