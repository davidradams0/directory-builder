"""
renderer.py — Full PDF layout engine
Produces: cover page, A-Z directory pages, geographic appendix
"""
from __future__ import annotations
import os
import io
from datetime import date
from typing import List, Dict, Optional

from reportlab.lib.pagesizes import letter, A4
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

from .models import Household, Member
from .photos import get_member_image, get_family_image

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(BASE, "assets", "fonts")


def _reg(name: str, filename: str) -> bool:
    path = os.path.join(FONT_DIR, filename)
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))
        return True
    return False


_reg("PF",  "PlayfairDisplay-Regular.ttf")
_reg("PFI", "PlayfairDisplay-Italic.ttf")
_reg("IR",  "Inter-Regular.ttf")
_reg("IM",  "Inter-Medium.ttf")
_reg("ISB", "Inter-SemiBold.ttf")

# ── Palette ───────────────────────────────────────────────────────────────────
BG         = colors.HexColor("#F8F6F2")
WHITE      = colors.HexColor("#FFFFFF")
CHARCOAL   = colors.HexColor("#1A1A1A")
DARK_COVER = colors.HexColor("#111110")
CREAM      = colors.HexColor("#F2EDE0")
GOLD       = colors.HexColor("#B5924A")
GOLD_LT    = colors.HexColor("#DDD0A8")
STONE      = colors.HexColor("#898680")
STONE_LT   = colors.HexColor("#D4D0C8")
GHOST      = colors.HexColor("#EEEAE3")
SHADOW     = colors.HexColor("#E2DDD6")

ZONE_PALETTE = [
    colors.HexColor("#3D6B60"),
    colors.HexColor("#3D5A7A"),
    colors.HexColor("#7A5A2A"),
    colors.HexColor("#5A3D6B"),
    colors.HexColor("#3D6040"),
    colors.HexColor("#6B3D3D"),
]

# ── Layout constants ──────────────────────────────────────────────────────────
AVATAR_R = 0.19 * inch
ROW_H    = 0.68 * inch
HEADER_H = 0.48 * inch
CHILD_H  = 0.72 * inch
CARD_GAP = 0.11 * inch


# ── Utility drawing functions ─────────────────────────────────────────────────

def rrect(c: canvas.Canvas, x, y, w, h, r=6, fc=None, sc=None, sw=0.5):
    p = c.beginPath()
    p.moveTo(x+r, y); p.lineTo(x+w-r, y)
    p.arcTo(x+w-r, y, x+w, y+r, -90, 90); p.lineTo(x+w, y+h-r)
    p.arcTo(x+w-r, y+h-r, x+w, y+h, 0, 90); p.lineTo(x+r, y+h)
    p.arcTo(x, y+h-r, x+r, y+h, 90, 90); p.lineTo(x, y+r)
    p.arcTo(x, y, x+r, y+r, 180, 90); p.close()
    c.saveState()
    if fc: c.setFillColor(fc)
    if sc: c.setStrokeColor(sc); c.setLineWidth(sw)
    c.drawPath(p, fill=1 if fc else 0, stroke=1 if sc else 0)
    c.restoreState()


def draw_circle_image(c: canvas.Canvas, img_buf: io.BytesIO,
                       cx: float, cy: float, r: float, booklet_mode: bool = False):
    """Draw an image clipped to a circle."""
    c.saveState()
    # Ring
    p = c.beginPath(); p.circle(cx, cy, r + 1.8)
    c.setFillColor(colors.lightgrey if booklet_mode else GOLD_LT); c.drawPath(p, fill=1, stroke=0)
    # Clip to circle
    p = c.beginPath(); p.circle(cx, cy, r)
    c.clipPath(p, fill=0, stroke=0)
    reader = ImageReader(img_buf)
    c.drawImage(reader, cx - r, cy - r, width=2*r, height=2*r,
                preserveAspectRatio=False)
    c.restoreState()


def draw_family_photo_box(c: canvas.Canvas, x, y, w, h,
                           img_buf: Optional[io.BytesIO] = None,
                           booklet_mode: bool = False):
    """Draw the family photo box — real image if available, placeholder if not."""
    rrect(c, x, y, w, h, r=5, fc=GHOST, sc=STONE_LT, sw=0.6)
    if img_buf:
        c.saveState()
        reader = ImageReader(img_buf)
        c.drawImage(reader, x + 1, y + 1, width=w - 2, height=h - 2,
                    preserveAspectRatio=False, mask="auto")
        c.restoreState()
    else:
        # Placeholder
        cx = x + w / 2
        cy = y + h / 2 + 0.04 * inch
        cr = min(w, h) * 0.20
        c.saveState()
        p = c.beginPath(); p.circle(cx, cy, cr)
        c.setFillColor(colors.HexColor("#D8D4CC")); c.drawPath(p, fill=1, stroke=0)
        p = c.beginPath(); p.circle(cx, cy, cr * 0.62)
        c.setFillColor(STONE_LT); c.drawPath(p, fill=1, stroke=0)
        c.setFont("IR", 6.5); c.setFillColor(STONE)
        c.drawCentredString(cx, y + 0.12 * inch, "photo")
        c.restoreState()


def page_bg(c: canvas.Canvas, page_w, page_h, booklet_mode: bool = False):
    if booklet_mode: return
    c.saveState()
    c.setFillColor(BG)
    c.rect(0, 0, page_w, page_h, fill=1, stroke=0)
    c.restoreState()


def draw_header(c: canvas.Canvas, pg: int, org_name: str, year: str,
                page_w, page_h, margin, booklet_mode: bool = False):
    c.saveState()
    if booklet_mode:
        c.setStrokeColor(colors.black); c.setLineWidth(0.8)
        c.line(margin, page_h - 0.45*inch, page_w - margin, page_h - 0.45*inch)
        c.setFont("PF", 9); c.setFillColor(colors.black)
        c.drawString(margin, page_h - 0.35*inch, org_name.upper())
        c.setFont("IR", 8); c.drawRightString(page_w - margin, page_h - 0.35*inch, f"{pg}")
    else:
        c.setFillColor(GOLD)
        c.rect(0, page_h - 0.055*inch, page_w, 0.055*inch, fill=1, stroke=0)
        c.setFillColor(WHITE)
        c.rect(0, page_h - 0.50*inch, page_w, 0.445*inch, fill=1, stroke=0)
        c.setFont("PF", 10); c.setFillColor(CHARCOAL)
        c.drawString(margin, page_h - 0.32*inch, org_name)
        c.setFont("IR", 8.5); c.setFillColor(STONE)
        c.drawRightString(page_w - margin, page_h - 0.32*inch,
                          f"Directory · {year} · {pg}")
        c.setStrokeColor(GHOST); c.setLineWidth(0.5)
        c.line(margin, page_h - 0.50*inch, page_w - margin, page_h - 0.50*inch)
    c.restoreState()


def draw_footer(c: canvas.Canvas, org_name: str, page_w, margin, booklet_mode: bool = False):
    c.saveState()
    c.setStrokeColor(colors.black if booklet_mode else STONE_LT); c.setLineWidth(0.4)
    c.line(margin, 0.48*inch, page_w - margin, 0.48*inch)
    c.setFont("IR", 6.5); c.setFillColor(colors.black if booklet_mode else STONE)
    c.drawCentredString(page_w / 2, 0.26*inch, f"Harvest Community Church Directory")
    c.restoreState()


# ── Card height calculation ───────────────────────────────────────────────────

def card_height(hh: Household) -> float:
    adults   = hh.adults
    children = hh.children
    return HEADER_H + len(adults) * ROW_H + (CHILD_H if children else 0) + 0.14*inch


# ── Draw a single household card ─────────────────────────────────────────────

def draw_card(c: canvas.Canvas, x: float, y_top: float, w: float,
              hh: Household, photos_dir: str, cfg: dict, booklet_mode: bool = False) -> float:
    h = card_height(hh)
    y = y_top - h

    # Shadow + card body
    if not booklet_mode:
        rrect(c, x+2, y-2, w, h, r=7, fc=SHADOW)
    rrect(c, x, y, w, h, r=7, fc=WHITE, sc=colors.black if booklet_mode else None, sw=0.5)
    
    # Gold left accent
    if not booklet_mode:
        c.saveState()
        c.setFillColor(GOLD)
        c.rect(x, y+7, 3, h-14, fill=1, stroke=0)
        c.restoreState()

    # ── Header: family name + address ────────────────────────────────────────
    ty = y_top - 0.04*inch
    c.saveState()
    c.setFont("PF", 11.5); c.setFillColor(colors.black if booklet_mode else CHARCOAL)
    c.drawString(x+14, ty - 0.175*inch, hh.display_name)
    ty -= 0.27*inch

    c.setFont("IR", 7.5); c.setFillColor(colors.black if booklet_mode else STONE)
    addr_line = hh.address
    if hh.city_state:
        addr_line = f"{hh.address}  ·  {hh.city_state}" if hh.address else hh.city_state
    c.drawString(x+14, ty - 0.12*inch, addr_line)
    ty -= 0.21*inch

    c.setStrokeColor(colors.lightgrey if booklet_mode else GHOST); c.setLineWidth(0.5)
    c.line(x+10, ty, x+w-10, ty)
    c.restoreState()

    row_y = ty

    # ── Adult member rows ─────────────────────────────────────────────────────
    for member in hh.adults:
        row_y -= ROW_H
        ax = x + 16 + AVATAR_R
        ay = row_y + ROW_H * 0.5

        # Photo / avatar
        if member.show_photo:
            img_size = int(AVATAR_R * 2 * 3)
            img_buf = get_member_image(member.member_id, member.initials,
                                       photos_dir, size=img_size, grayscale=booklet_mode)
            draw_circle_image(c, img_buf, ax, ay, AVATAR_R, booklet_mode=booklet_mode)
        else:
            c.saveState()
            # Ring
            p = c.beginPath(); p.circle(ax, ay, AVATAR_R + 1.8)
            c.setFillColor(colors.HexColor("#DDDDDD") if booklet_mode else GOLD_LT)
            c.drawPath(p, fill=1, stroke=0)
            # Circle
            p = c.beginPath(); p.circle(ax, ay, AVATAR_R)
            c.setFillColor(colors.HexColor("#333333") if booklet_mode else colors.HexColor("#232320"))
            c.drawPath(p, fill=1, stroke=0)
            
            fs = AVATAR_R * 0.68
            c.setFillColor(colors.white); c.setFont("PF", fs)
            c.drawCentredString(ax, ay - fs*0.33, member.initials)
            c.restoreState()

        tx = ax + AVATAR_R + 10
        c.saveState()
        c.setFont("PF", 9.5); c.setFillColor(colors.black if booklet_mode else CHARCOAL)
        c.drawString(tx, ay + 0.095*inch, member.full_name)
        if member.cell and cfg.get("show_cell", True):
            c.setFont("IR", 7.5); c.setFillColor(colors.black if booklet_mode else STONE)
            c.drawString(tx, ay - 0.045*inch, member.cell)
        if member.email and cfg.get("show_email", True):
            c.setFont("IR", 7.0); c.setFillColor(colors.black if booklet_mode else GOLD)
            c.drawString(tx, ay - 0.165*inch, member.email)
        c.setStrokeColor(colors.lightgrey if booklet_mode else GHOST); c.setLineWidth(0.3)
        c.line(x+10, row_y, x+w-10, row_y)
        c.restoreState()

    # ── Children row + family photo ───────────────────────────────────────────
    if hh.children:
        photo_w = 0.78*inch
        photo_h = 0.58*inch
        photo_x = x + w - photo_w - 10
        photo_y = row_y - CHILD_H + (CHILD_H - photo_h) / 2

        fam_img = get_family_image(hh.household_id, photos_dir,
                                   width=int(photo_w * 3),
                                   height=int(photo_h * 3),
                                   grayscale=booklet_mode)
        draw_family_photo_box(c, photo_x, photo_y, photo_w, photo_h, fam_img, booklet_mode=booklet_mode)

        c.saveState()
        c.setFont("PFI", 7.8); c.setFillColor(colors.black if booklet_mode else STONE)
        c.drawString(x+14, row_y - 0.22*inch, "Children")
        names = ", ".join(m.first_name for m in hh.children)
        c.setFont("IR", 8.0); c.setFillColor(colors.black if booklet_mode else CHARCOAL)
        c.drawString(x+14, row_y - 0.38*inch, names)
        c.restoreState()

    return h + CARD_GAP


# ── Cover page ────────────────────────────────────────────────────────────────

def draw_cover(c: canvas.Canvas, cfg: dict, households: List[Household],
               page_w, page_h, margin, booklet_mode: bool = False):
    org   = cfg.get("org_name", "Member Directory")
    year  = cfg.get("directory_year", str(date.today().year))
    total = sum(len(h.members) for h in households)

    if booklet_mode:
        c.saveState()
        c.setStrokeColor(colors.black); c.setLineWidth(1.5)
        c.rect(margin, margin, page_w - 2*margin, page_h - 2*margin)
        
        # Wrap the church name if it's too long for 5.5"
        from reportlab.lib.utils import simpleSplit
        lines = simpleSplit(org.upper(), "PF", 20, page_w - 2*margin - 0.4*inch)
        
        c.setFont("PF", 20); c.setFillColor(colors.black)
        curr_y = page_h - 2.5*inch
        for line in lines:
            c.drawCentredString(page_w/2, curr_y, line)
            curr_y -= 0.3*inch
            
        c.setFont("PFI", 14)
        c.drawCentredString(page_w/2, curr_y - 0.2*inch, "Member Directory")
        c.setFont("IR", 12)
        c.drawCentredString(page_w/2, curr_y - 0.7*inch, year)
        
        c.setFont("IR", 8)
        c.drawCentredString(page_w/2, 2.0*inch, f"{len(households)} Households · {total} Members")
        c.drawCentredString(page_w/2, 1.7*inch, "Private & Confidential")
        c.restoreState()
        return

    c.saveState()
    c.setFillColor(DARK_COVER)
    c.rect(0, 0, page_w, page_h, fill=1, stroke=0)

    c.setFillColor(colors.HexColor("#18170F"))
    c.rect(0, page_h - 4.2*inch, page_w, 4.2*inch, fill=1, stroke=0)

    c.setFillColor(GOLD)
    c.rect(margin, page_h - 4.38*inch, page_w - 2*margin, 0.03*inch, fill=1, stroke=0)

    c.setFont("IR", 8.5); c.setFillColor(GOLD)
    c.drawCentredString(page_w/2, page_h - 1.55*inch, "M E M B E R   D I R E C T O R Y")

    # Split org name for display
    words = org.split()
    line1 = " ".join(words[:-1]) if len(words) > 1 else org
    line2 = words[-1] if len(words) > 1 else ""

    c.setFont("PF", 36); c.setFillColor(CREAM)
    c.drawCentredString(page_w/2, page_h - 2.30*inch, line1)
    if line2:
        c.setFont("PFI", 28); c.setFillColor(colors.HexColor("#C8BFA0"))
        c.drawCentredString(page_w/2, page_h - 2.88*inch, line2)

    c.setFont("IR", 13); c.setFillColor(STONE)
    c.drawCentredString(page_w/2, page_h - 4.62*inch,
                        "  ".join(year))  # spaced e.g. "2 0 2 6"

    # Stats panel
    py = page_h - 7.35*inch
    rrect(c, margin, py, page_w - 2*margin, 2.6*inch, r=8,
          fc=colors.HexColor("#1A1912"))

    stats = [("Households", str(len(households))),
             ("Members",    str(total)),
             ("Areas",      "Local")]
    for i, (label, val) in enumerate(stats):
        sx = margin + (page_w - 2*margin)/6 + i*(page_w - 2*margin)/3
        c.setFont("PF", 26); c.setFillColor(CREAM)
        c.drawCentredString(sx, py + 1.72*inch, val)
        c.setFont("IR", 7.5); c.setFillColor(STONE)
        c.drawCentredString(sx, py + 1.40*inch, label.upper())

    for i in [1, 2]:
        dx = margin + i*(page_w - 2*margin)/3
        c.setStrokeColor(colors.HexColor("#2E2D22")); c.setLineWidth(0.5)
        c.line(dx, py + 1.12*inch, dx, py + 2.02*inch)

    c.setFont("IR", 8.5); c.setFillColor(STONE)
    c.drawCentredString(page_w/2, py + 0.85*inch,
        f"Prepared exclusively for the personal use of {org} members.")
    c.setFont("IR", 7.5); c.setFillColor(colors.HexColor("#4A4840"))
    c.drawCentredString(page_w/2, py + 0.58*inch,
        "Please do not reproduce or distribute without authorization.")

    c.setFillColor(GOLD)
    c.rect(0, 0, page_w, 0.045*inch, fill=1, stroke=0)
    c.setFont("IR", 7); c.setFillColor(STONE)
    c.drawCentredString(page_w/2, 0.18*inch, "CONFIDENTIAL")
    c.restoreState()

    # Optional logo
    logo_path = cfg.get("logo", "")
    if logo_path and os.path.exists(logo_path):
        try:
            lw = 1.2*inch
            c.drawImage(logo_path, page_w/2 - lw/2,
                        page_h - 1.15*inch, width=lw, preserveAspectRatio=True,
                        mask="auto")
        except Exception:
            pass


# ── Main directory pages ──────────────────────────────────────────────────────

def draw_directory_pages(c: canvas.Canvas, households: List[Household],
                         photos_dir: str, cfg: dict,
                         page_w, page_h, margin, pg: list, booklet_mode: bool = False):
    col_gap = 0.22*inch
    cols_n  = 1 if booklet_mode else 2
    col_w   = (page_w - 2*margin - (col_gap if cols_n > 1 else 0)) / cols_n
    col_xs  = [margin] if cols_n == 1 else [margin, margin + col_w + col_gap]

    top_y    = page_h - 0.65*inch
    bottom_y = 0.65*inch

    col, cy, last_letter = 0, top_y, ""
    org  = cfg.get("org_name", "")
    year = cfg.get("directory_year", "")

    def next_col():
        nonlocal col, cy
        if cols_n > 1 and col < cols_n - 1:
            col += 1; cy = top_y
        else:
            draw_footer(c, org, page_w, margin, booklet_mode=booklet_mode)
            c.showPage(); pg[0] += 1
            page_bg(c, page_w, page_h, booklet_mode=booklet_mode)
            draw_header(c, pg[0], org, year, page_w, page_h, margin, booklet_mode=booklet_mode)
            col = 0; cy = top_y

    page_bg(c, page_w, page_h, booklet_mode=booklet_mode)
    draw_header(c, pg[0], org, year, page_w, page_h, margin, booklet_mode=booklet_mode)

    sorted_hh = sorted(households, key=lambda h: h.sort_key)

    for hh in sorted_hh:
        letter = hh.last_name[0].upper() if hh.last_name else "#"
        ch     = card_height(hh)
        div_h  = 0.34*inch if letter != last_letter else 0

        if cy - (ch + div_h + CARD_GAP) < bottom_y:
            next_col()

        x = col_xs[col]

        if letter != last_letter:
            c.saveState()
            c.setFont("PF", 11); c.setFillColor(colors.black if booklet_mode else STONE)
            c.drawString(x, cy - 0.24*inch, letter)
            c.setStrokeColor(colors.black if booklet_mode else GOLD); c.setLineWidth(0.8 if booklet_mode else 0.5)
            c.line(x+18, cy - 0.19*inch, x + col_w, cy - 0.19*inch)
            c.restoreState()
            cy -= 0.34*inch
            last_letter = letter

        used = draw_card(c, x, cy, col_w, hh, photos_dir, cfg, booklet_mode=booklet_mode)
        cy -= used

    draw_footer(c, org, page_w, margin, booklet_mode=booklet_mode)


# ── Geographic appendix ───────────────────────────────────────────────────────

def draw_appendix(c: canvas.Canvas, households: List[Household],
                  cfg: dict, page_w, page_h, margin, pg: list, booklet_mode: bool = False):
    org  = cfg.get("org_name", "")
    year = cfg.get("directory_year", "")

    c.showPage(); pg[0] += 1
    page_bg(c, page_w, page_h, booklet_mode=booklet_mode)
    draw_header(c, pg[0], org, year, page_w, page_h, margin, booklet_mode=booklet_mode)

    ty = page_h - 0.84*inch
    c.saveState()
    c.setFont("PF", 19 if not booklet_mode else 16); c.setFillColor(colors.black if booklet_mode else CHARCOAL)
    c.drawString(margin, ty, "Geographic Appendix")
    ty -= 0.26*inch
    c.setFont("PFI", 10); c.setFillColor(colors.black if booklet_mode else STONE)
    c.drawString(margin, ty, "Members organized by neighborhood")
    ty -= 0.08*inch
    c.setStrokeColor(colors.black if booklet_mode else GOLD); c.setLineWidth(1 if booklet_mode else 0.8)
    c.line(margin, ty, page_w - margin, ty)
    ty -= 0.38*inch
    c.restoreState()

    bottom_y = 0.85 * inch

    zone_map: Dict[str, List[Household]] = {}
    for hh in households:
        zone_map.setdefault(hh.zone or "Other", []).append(hh)

    zone_color_map = {
        zone: (colors.black if booklet_mode else ZONE_PALETTE[i % len(ZONE_PALETTE)])
        for i, zone in enumerate(sorted(zone_map.keys()))
    }

    for zone in sorted(zone_map.keys()):
        members = sorted(zone_map[zone], key=lambda h: h.sort_key)
        
        # Soften the header bar: Light grey instead of heavy black
        zc = colors.HexColor("#EEEEEE") if booklet_mode else zone_color_map.get(zone, colors.black)

        if ty < bottom_y + 0.6 * inch:
            draw_footer(c, org, page_w, margin, booklet_mode=booklet_mode)
            c.showPage(); pg[0] += 1
            page_bg(c, page_w, page_h, booklet_mode=booklet_mode)
            draw_header(c, pg[0], org, year, page_w, page_h, margin, booklet_mode=booklet_mode)
            ty = page_h - 0.84 * inch

        c.saveState()
        c.setFillColor(zc)
        bar_h = 0.28 * inch
        # Draw the bar
        c.rect(margin, ty - bar_h, page_w - 2*margin, bar_h, fill=1, stroke=0)
        
        # Vertically center the text in the bar
        text_y = ty - (bar_h / 2) - 3
        
        c.setFont("ISB", 9); c.setFillColor(colors.black)
        c.drawString(margin + 12, text_y, zone.upper())
        
        # Add padding below the bar
        ty -= (bar_h + 0.18 * inch)

        for hh in members:
            if ty < bottom_y:
                c.restoreState()
                draw_footer(c, org, page_w, margin, booklet_mode=booklet_mode)
                c.showPage(); pg[0] += 1
                page_bg(c, page_w, page_h, booklet_mode=booklet_mode)
                draw_header(c, pg[0], org, year, page_w, page_h, margin, booklet_mode=booklet_mode)
                ty = page_h - 0.84 * inch
                c.saveState()
                c.setFillColor(zc)
                c.setFont("ISB", 7); c.setFillColor(colors.white if booklet_mode else zc)
                c.drawString(margin + 12, ty - 0.15*inch, f"{zone.upper()} (CONTINUED)")
                ty -= 0.32*inch

            adults = hh.adults
            last   = hh.last_name
            firsts = " & ".join(m.first_name for m in adults[:2])
            display = f"{last}, {firsts}" if firsts else last

            c.setFont("IM", 8.5); c.setFillColor(colors.black)
            c.drawString(margin + 12, ty, display)
            c.setFont("IR", 8); c.setFillColor(colors.black if booklet_mode else STONE)
            addr = hh.address
            if hh.city_state:
                addr = f"{addr} · {hh.city_state}" if addr else hh.city_state
            
            c.drawRightString(page_w - margin, ty, addr)
            
            c.setStrokeColor(colors.lightgrey if booklet_mode else GHOST); c.setLineWidth(0.3)
            c.line(margin+12, ty - 0.05*inch, page_w - margin, ty - 0.05*inch)
            ty -= 0.22*inch

        ty -= 0.2*inch
        c.restoreState()

    draw_footer(c, org, page_w, margin, booklet_mode=booklet_mode)


def render(households: List[Household], photos_dir: str,
           output_path: str, cfg: dict, booklet_mode: bool = False) -> str:
    """Render the full PDF (Digital or Imposed Booklet)."""

    if booklet_mode:
        # We render to a temporary buffer first to get the individual pages,
        # then we impose them onto the final Landscape sheets.
        tmp_buffer = io.BytesIO()
        # Booklet pages are 5.5 x 8.5
        b_size = (5.5 * inch, 8.5 * inch)
        c = canvas.Canvas(tmp_buffer, pagesize=b_size)
        margin = 0.45 * inch
        
        org  = cfg.get("org_name", "Directory")
        year = cfg.get("directory_year", "2026")
        
        # 1. Draw individual booklet pages to buffer
        draw_cover(c, cfg, households, 5.5*inch, 8.5*inch, margin, booklet_mode=True)
        c.showPage()
        pg = [2]
        draw_directory_pages(c, households, photos_dir, cfg, 5.5*inch, 8.5*inch, margin, pg, booklet_mode=True)
        draw_appendix(c, households, cfg, 5.5*inch, 8.5*inch, margin, pg, booklet_mode=True)
        
        # Pad to multiple of 4 in ReportLab
        while pg[0] % 4 != 0:
            c.showPage()
            pg[0] += 1
            
        c.save()
        
        # 2. Re-read the buffer and impose 2-up on Landscape 11x8.5
        from pdfrw import PdfReader, PdfWriter, PageMerge
        
        tmp_buffer.seek(0)
        reader = PdfReader(tmp_buffer)
        pages = reader.pages
            
        num_pages = len(pages)
        output = PdfWriter()
        
        # Booklet Imposition Math
        # For 8 pages: (8,1), (2,7), (6,3), (4,5)
        for i in range(num_pages // 2):
            # Create a new landscape page
            new_page = PageMerge()
            
            if i % 2 == 0: # Front of sheet
                p_left_idx = num_pages - 1 - i
                p_right_idx = i
            else: # Back of sheet
                p_left_idx = i
                p_right_idx = num_pages - 1 - i
            
            p_left = pages[p_left_idx]
            p_right = pages[p_right_idx]
            
            # Place them side by side
            p_left_obj = new_page.add(p_left)[0]
            p_left_obj.x = 0
            
            p_right_obj = new_page.add(p_right)[0]
            p_right_obj.x = 5.5 * inch
            
            # Add to final PDF
            res_page = new_page.render()
            output.addpage(res_page)
            
        with open(output_path, "wb") as f:
            output.write(f)
            
    else:
        # Standard Digital Layout
        size_key = cfg.get("page_size", "letter").lower()
        page_size = A4 if size_key == "a4" else letter
        margin = 0.62 * inch
        page_w, page_h = page_size
        
        c = canvas.Canvas(output_path, pagesize=page_size)
        org  = cfg.get("org_name", "Member Directory")
        year = cfg.get("directory_year", str(date.today().year))
        
        draw_cover(c, cfg, households, page_w, page_h, margin)
        c.showPage()
        pg = [2]
        draw_directory_pages(c, households, photos_dir, cfg, page_w, page_h, margin, pg)
        draw_appendix(c, households, cfg, page_w, page_h, margin, pg)
        c.save()

    return output_path
