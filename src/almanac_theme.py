"""
almanac_theme.py — Palette, fonts, and small drawing helpers for the
"Almanac" directory design (Jost + Archivo, teal/sand palette).

Page geometry is 612 x 792pt — exactly US Letter at 72dpi — which is the
canvas the design was authored on, so CSS "top/left" pixel values from the
design file translate 1:1 to PDF points via the Y() helper below.
"""
from __future__ import annotations
import os
from typing import List, Optional, Sequence

from reportlab.lib import colors
from reportlab.lib.utils import simpleSplit, ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(BASE, "assets", "fonts")

PAGE_W, PAGE_H = 612.0, 792.0
MARGIN = 54.0


def _reg(name: str, filename: str) -> bool:
    path = os.path.join(FONT_DIR, filename)
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
        return True
    return False


_reg("J300", "Jost-Light.ttf")
_reg("J400", "Jost-Regular.ttf")
_reg("J500", "Jost-Medium.ttf")
_reg("J600", "Jost-SemiBold.ttf")
_reg("A400", "Archivo-Regular.ttf")
_reg("A500", "Archivo-Medium.ttf")
_reg("A600", "Archivo-SemiBold.ttf")
_reg("A700", "Archivo-Bold.ttf")

# ── Palette ──────────────────────────────────────────────────────────────
TEAL        = colors.HexColor("#104B4D")   # brand / headings / accents
TEAL_SOFT   = colors.HexColor("#4A7A78")   # secondary teal (roles, zips)
SAGE        = colors.HexColor("#6E7A6C")   # box eyebrow labels
SAGE_SOFT   = colors.HexColor("#7E8B78")   # counts
PAGE_BG     = colors.HexColor("#FAFAF8")   # page background
CREAM       = colors.HexColor("#FBFBF8")   # text on dark teal
MIST        = colors.HexColor("#A8BEBB")   # muted text on dark teal
COVER_BG    = colors.HexColor("#104B4D")   # cover / band background
COVER_PANEL = colors.HexColor("#E1E1D8")   # sand panel on cover
SAND        = colors.HexColor("#E1E1D8")   # box backgrounds
SAND_LINE   = colors.HexColor("#D5D0B3")   # hairline rules (gold-sand)
HAIRLINE    = colors.HexColor("#E4E2D6")   # lighter footer/divider rule
HAIRLINE_LT = colors.HexColor("#EDEBE0")   # faintest row divider
INK         = colors.HexColor("#1C1D19")   # near-black headings
INK_SOFT    = colors.HexColor("#2E2F29")   # body / numbers
BODY        = colors.HexColor("#3B3C36")   # paragraph text
MUTED       = colors.HexColor("#74736A")   # subheads
MUTED_SOFT  = colors.HexColor("#9C9A90")   # eyebrow labels
FAINT       = colors.HexColor("#A09E94")   # footer text / addresses
FAINTER     = colors.HexColor("#8E8C83")   # zip / secondary addresses
GHOST       = colors.HexColor("#918F86")   # emails
QUIET       = colors.HexColor("#B0AEA3")   # kids list / notes
PANEL_LINE  = colors.HexColor("#C7C7BC")   # cover stat divider
COVER_FOOTNOTE = colors.HexColor("#7E7D73")  # cover panel small print
STRIPE_A    = colors.HexColor("#DEDDD3")   # photo-placeholder stripes
STRIPE_B    = colors.HexColor("#EAE9E2")
PLACEHOLDER_TXT = colors.HexColor("#8B8981")
TILE_GREY   = colors.HexColor("#6A6960")   # tile address / email / kids (4.5:1 on page)

WHITE = colors.white
BLACK = colors.black


def Y(top: float, page_h: float = PAGE_H) -> float:
    """Convert a CSS-style 'top' offset (px from page top) to a PDF y (pt from bottom)."""
    return page_h - top


# ── Text helpers ────────────────────────────────────────────────────────

def baseline(top: float, font_size: float, page_h: float = PAGE_H) -> float:
    """Baseline y for a single line of text whose CSS box top is `top`."""
    return Y(top, page_h) - font_size * 0.82


def text_mid(top: float, font_size: float) -> float:
    """CSS 'top' offset of the visual (cap-height) centerline of a single
    line of text whose box top is `top` — useful for centering a rule or
    another element against that text rather than against its box top."""
    return top + font_size * 0.47


def draw_text(c: canvas.Canvas, x: float, top: float, text: str,
              font: str, size: float, color, align: str = "left",
              tracking: float = 0.0, page_h: float = PAGE_H) -> None:
    """Draw one line of text with its CSS box top-left at (x, top)."""
    c.saveState()
    c.setFont(font, size)
    c.setFillColor(color)
    y = baseline(top, size, page_h)
    if tracking:
        _draw_tracked(c, x, y, text, font, size, tracking, align)
    else:
        if align == "left":
            c.drawString(x, y, text)
        elif align == "center":
            c.drawCentredString(x, y, text)
        elif align == "right":
            c.drawRightString(x, y, text)
    c.restoreState()


def _draw_tracked(c: canvas.Canvas, x: float, y: float, text: str,
                   font: str, size: float, tracking: float, align: str) -> None:
    """Draw text with extra letter-spacing (tracking, in em)."""
    space = tracking * size
    total_w = pdfmetrics.stringWidth(text, font, size) + space * max(0, len(text) - 1)
    if align == "center":
        x -= total_w / 2
    elif align == "right":
        x -= total_w
    cx = x
    for ch in text:
        c.drawString(cx, y, ch)
        cx += pdfmetrics.stringWidth(ch, font, size) + space


def tracked_width(text: str, font: str, size: float, tracking: float) -> float:
    space = tracking * size
    return pdfmetrics.stringWidth(text, font, size) + space * max(0, len(text) - 1)


def fit_line(text: str, font: str, size: float, max_w: float) -> str:
    """Truncate text with an ellipsis if it doesn't fit max_w."""
    if not text:
        return text
    if pdfmetrics.stringWidth(text, font, size) <= max_w:
        return text
    ell = "…"
    lo, hi = 0, len(text)
    while lo < hi:
        mid = (lo + hi) // 2
        candidate = text[:mid].rstrip() + ell
        if pdfmetrics.stringWidth(candidate, font, size) <= max_w:
            lo = mid + 1
        else:
            hi = mid
    return text[:max(0, lo - 1)].rstrip() + ell


def wrap_lines(text: str, font: str, size: float, max_w: float) -> List[str]:
    return simpleSplit(text, font, size, max_w)


def wrap_anywhere(text: str, font: str, size: float, max_w: float) -> List[str]:
    """Break text at any character so each line fits (CSS overflow-wrap: anywhere).
    For emails, which have no spaces to break at."""
    lines: List[str] = []
    cur = ""
    for ch in text or "":
        if cur and pdfmetrics.stringWidth(cur + ch, font, size) > max_w:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    return lines


def draw_paragraph(c: canvas.Canvas, x: float, top: float, text: str,
                    font: str, size: float, color, max_w: float,
                    leading: float, page_h: float = PAGE_H) -> float:
    """Draw a wrapped paragraph; returns the CSS 'top' just below the last line."""
    lines = wrap_lines(text, font, size, max_w)
    c.saveState()
    c.setFont(font, size)
    c.setFillColor(color)
    cur_top = top
    for i, line in enumerate(lines):
        y = baseline(cur_top, size, page_h)
        c.drawString(x, y, line)
        cur_top += leading
    c.restoreState()
    return cur_top


# ── Shapes ──────────────────────────────────────────────────────────────

def rect(c: canvas.Canvas, x: float, top: float, w: float, h: float,
         fc=None, sc=None, sw: float = 0.6, page_h: float = PAGE_H) -> None:
    y = Y(top, page_h) - h
    c.saveState()
    if fc:
        c.setFillColor(fc)
    if sc:
        c.setStrokeColor(sc)
        c.setLineWidth(sw)
    c.rect(x, y, w, h, fill=1 if fc else 0, stroke=1 if sc else 0)
    c.restoreState()


def hline(c: canvas.Canvas, x1: float, x2: float, top: float, color,
          sw: float = 0.6, page_h: float = PAGE_H) -> None:
    c.saveState()
    c.setStrokeColor(color)
    c.setLineWidth(sw)
    y = Y(top, page_h)
    c.line(x1, y, x2, y)
    c.restoreState()


def _clip_box(c: canvas.Canvas, x: float, y_bottom: float, w: float, h: float,
              radius: float) -> None:
    p = c.beginPath()
    if radius:
        p.roundRect(x, y_bottom, w, h, radius)
    else:
        p.rect(x, y_bottom, w, h)
    c.clipPath(p, stroke=0, fill=0)


def stripe_placeholder(c: canvas.Canvas, x: float, top: float, w: float, h: float,
                        page_h: float = PAGE_H, radius: float = 0) -> None:
    """A 135°-repeating-stripe placeholder block, like the CSS repeating-linear-gradient."""
    y_bottom = Y(top, page_h) - h
    c.saveState()
    p = c.beginPath()
    if radius:
        p.roundRect(x, y_bottom, w, h, radius)
    else:
        p.rect(x, y_bottom, w, h)
    c.clipPath(p, stroke=0, fill=0)
    c.setFillColor(STRIPE_B)
    c.rect(x, y_bottom, w, h, fill=1, stroke=0)
    c.setFillColor(STRIPE_A)
    step = 10.0
    diag = w + h
    n = int(diag / step) + 2
    c.setLineWidth(step * 0.5)
    c.setStrokeColor(STRIPE_A)
    for i in range(-n, n):
        x0 = x + i * step
        c.line(x0, y_bottom - h, x0 + h, y_bottom + h * 2)
    c.restoreState()


SILHOUETTE_BG = colors.HexColor("#E9E8E1")
SILHOUETTE_FG = colors.HexColor("#D3D1C6")


def silhouette_placeholder(c: canvas.Canvas, x: float, top: float, w: float, h: float,
                           radius: float = 0, page_h: float = PAGE_H) -> None:
    """Fallback for a missing headshot: the mockup's neutral head-and-shoulders
    silhouette (a 40x50 drawing, scaled to fit and anchored bottom-centre, like
    SVG preserveAspectRatio="xMidYMax meet")."""
    y_bottom = Y(top, page_h) - h
    c.saveState()
    _clip_box(c, x, y_bottom, w, h, radius)
    c.setFillColor(SILHOUETTE_BG)
    c.rect(x, y_bottom, w, h, fill=1, stroke=0)
    k = min(w / 40.0, h / 50.0)
    ox = x + (w - 40 * k) / 2
    oy = y_bottom                         # drawing's y=50 sits on the box bottom

    def pt(sx, sy):                       # drawing coords (y down) -> PDF
        return ox + sx * k, oy + (50 - sy) * k

    c.setFillColor(SILHOUETTE_FG)
    cx, cy = pt(20, 19)
    c.circle(cx, cy, 9 * k, stroke=0, fill=1)
    p = c.beginPath()
    p.moveTo(*pt(3, 52))
    p.curveTo(*pt(3, 38), *pt(11, 32), *pt(20, 32))
    p.curveTo(*pt(29, 32), *pt(37, 38), *pt(37, 52))
    p.close()
    c.drawPath(p, stroke=0, fill=1)
    c.restoreState()


def draw_image_cover(c: canvas.Canvas, path_or_buf, x: float, top: float,
                      w: float, h: float, page_h: float = PAGE_H,
                      radius: float = 0) -> None:
    y = Y(top, page_h) - h
    c.saveState()
    if radius:
        _clip_box(c, x, y, w, h, radius)
    reader = ImageReader(path_or_buf)
    c.drawImage(reader, x, y, width=w, height=h, preserveAspectRatio=False, mask="auto")
    c.restoreState()


def draw_logo(c: canvas.Canvas, path: str, x: float, top: float,
              w: float, h: float, page_h: float = PAGE_H) -> None:
    if not path or not os.path.exists(path):
        return
    y = Y(top, page_h) - h
    c.saveState()
    try:
        c.drawImage(ImageReader(path), x, y, width=w, height=h,
                    preserveAspectRatio=True, mask="auto", anchor="c")
    except Exception:
        pass
    c.restoreState()
