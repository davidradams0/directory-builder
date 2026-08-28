"""
photos.py — Photo discovery, processing, and placeholder generation
"""
from __future__ import annotations
import os
import io
from typing import Optional, Tuple

import yaml
from PIL import Image, ImageDraw, ImageFont

EXTENSIONS = (".jpg", ".jpeg", ".png", ".webp")

# Photos are rasterised for print, not screen. 300 dpi is the press standard;
# the old 3x-of-points factor worked out to 216 dpi.
PRINT_DPI = 300

DEFAULT_CROP = {"zoom": 1.0, "focal": (50.0, 50.0)}


def px(points: float, dpi: int = PRINT_DPI) -> int:
    """Pixels needed to render `points` of layout at print resolution."""
    return int(round(points / 72.0 * dpi))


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


def find_staff_photo(member_id: str, photos_dir: str) -> Optional[str]:
    """
    Path of a person's headshot for the elders & staff page, or None.

    A staff headshot is usually a different, more formal photo than whatever
    appears elsewhere, so a `_staff` / `_headshot` suffix wins when present and
    the plain member photo is used otherwise. Mirrors find_family_photo.
    """
    for suffix in ("_staff", "-staff", "_headshot", "-headshot", ""):
        for ext in EXTENSIONS:
            path = os.path.join(photos_dir, f"{member_id}{suffix}{ext}")
            if os.path.exists(path):
                return path
    return None


def get_staff_image(member_id: str, photos_dir: str, width: int, height: int,
                    grayscale: bool = False, crops: Optional[dict] = None,
                    explicit_path: str = "") -> Optional[io.BytesIO]:
    """
    Portrait headshot for the elders & staff page, or None when there is no
    photo (the caller then draws a placeholder).

    Crop overrides are looked up as '<member_id>_staff' first so a headshot can
    be framed differently from the same person's directory portrait.
    """
    path = explicit_path or (find_staff_photo(member_id, photos_dir) if member_id else None)
    if not path or not os.path.exists(path):
        return None
    crops = crops or {}
    crop = crops.get(f"{member_id}_staff") or crops.get(member_id)
    try:
        return process_family_photo(path, width, height, grayscale=grayscale, crop=crop)
    except Exception as e:
        print(f"  ⚠️   Could not process staff photo {path}: {e}")
        return None


def load_crops(path: str) -> dict:
    """
    Load per-photo crop overrides from a YAML sidecar. Missing file -> {}.

    Each entry is keyed by household_id (family photos) or member_id (portraits):

        H004:
          zoom: 2.4          # 1.0 = widest crop that fits; higher = tighter
          focal: [48, 34]    # % across, % down — the point the crop centres on

    Malformed entries are skipped with a warning rather than failing the build.
    """
    if not path or not os.path.exists(path):
        return {}
    try:
        with open(path) as f:
            raw = yaml.safe_load(f) or {}
    except Exception as e:
        print(f"  ⚠️   Could not read crop file {path}: {e} — using centre crops")
        return {}

    crops = {}
    for key, spec in (raw.items() if isinstance(raw, dict) else []):
        if not isinstance(spec, dict):
            print(f"  ⚠️   Crop entry '{key}' is not a mapping — skipped")
            continue
        try:
            focal = spec.get("focal", (50.0, 50.0))
            crops[str(key)] = {
                "zoom": float(spec.get("zoom", 1.0)),
                "focal": (float(focal[0]), float(focal[1])),
            }
        except (TypeError, ValueError, IndexError):
            print(f"  ⚠️   Crop entry '{key}' has bad zoom/focal — skipped")
    return crops


def _crop_window(img_w: int, img_h: int, target_ratio: float,
                 zoom: float = 1.0, focal: Tuple[float, float] = (50.0, 50.0)):
    """
    Crop box of aspect `target_ratio`, sized by `zoom` and centred on `focal`.

    zoom 1.0 with a centred focal reproduces the old behaviour exactly: the
    largest window of the right shape, dead centre. Higher zoom shrinks the
    window (faces get bigger); focal slides it, clamped to the image edges.
    """
    zoom = max(1.0, zoom)
    if img_w / img_h > target_ratio:          # source wider than target
        base_w, base_h = img_h * target_ratio, float(img_h)
    else:                                       # source taller than target
        base_w, base_h = float(img_w), img_w / target_ratio

    cw, ch = base_w / zoom, base_h / zoom
    fx, fy = img_w * focal[0] / 100.0, img_h * focal[1] / 100.0
    left = min(max(fx - cw / 2, 0.0), img_w - cw)
    top = min(max(fy - ch / 2, 0.0), img_h - ch)
    return (round(left), round(top), round(left + cw), round(top + ch))


def _crop_to_square(img: Image.Image) -> Image.Image:
    """Center-crop an image to a square."""
    w, h = img.size
    side = min(w, h)
    left = (w - side) // 2
    top = (h - side) // 2
    return img.crop((left, top, left + side, top + side))


def process_photo(filepath: str, size: int = 200, grayscale: bool = False,
                  crop: Optional[dict] = None) -> io.BytesIO:
    """
    Load, crop to square, resize, and return as PNG bytes.
    size: pixel dimension of the output square
    crop: optional {"zoom", "focal"} override; None = centre crop.
    """
    img = Image.open(filepath).convert("RGB")
    if grayscale:
        img = img.convert("L")
    crop = crop or DEFAULT_CROP
    img = img.crop(_crop_window(img.width, img.height, 1.0,
                                crop["zoom"], crop["focal"]))
    img = img.resize((size, size), Image.LANCZOS)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return buf


def process_family_photo(filepath: str, width: int = 150, height: int = 120,
                         grayscale: bool = False, crop: Optional[dict] = None) -> io.BytesIO:
    """
    Load, crop to target ratio, resize, and return as PNG bytes.
    crop: optional {"zoom", "focal"} override; None = centre crop.
    """
    img = Image.open(filepath).convert("RGB")
    if grayscale:
        img = img.convert("L")
    crop = crop or DEFAULT_CROP
    img = img.crop(_crop_window(img.width, img.height, width / height,
                                crop["zoom"], crop["focal"]))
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
                     size: int = 200, grayscale: bool = False,
                     crops: Optional[dict] = None) -> io.BytesIO:
    """
    Return a processed square PNG for a member.
    Uses real photo if available, otherwise generates an initials avatar.
    """
    path = find_photo(member_id, photos_dir)
    if path:
        try:
            return process_photo(path, size, grayscale=grayscale,
                                 crop=(crops or {}).get(member_id))
        except Exception as e:
            print(f"  ⚠️   Could not process photo {path}: {e} — using initials")

    return make_initials_avatar(initials, size, grayscale=grayscale)


def get_family_image(household_id: str, photos_dir: str,
                     width: int = 150, height: int = 120, grayscale: bool = False,
                     crops: Optional[dict] = None) -> Optional[io.BytesIO]:
    """
    Return processed family photo bytes, or None if no family photo exists.
    """
    path = find_family_photo(household_id, photos_dir)
    if path:
        try:
            return process_family_photo(path, width, height, grayscale=grayscale,
                                        crop=(crops or {}).get(household_id))
        except Exception as e:
            print(f"  ⚠️   Could not process family photo {path}: {e}")
    return None
