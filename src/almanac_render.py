"""
almanac_render.py — Draws the "Almanac" directory design onto a reportlab
canvas, using the pure-data page plan from almanac_plan.py.
"""
from __future__ import annotations
import os
from datetime import date
from typing import List, Optional

from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen import canvas

from .models import Household
from .faces import FaceIndex
from .photos import (find_family_photo, find_photo, find_staff_photo, get_headshot_image,
                     get_household_image, get_staff_image, load_crops, px)
from . import almanac_theme as T
from . import almanac_plan as P

MONO = "Courier"


# ── Shared chrome: header bar + footer ───────────────────────────────────

def _header_bar(c: canvas.Canvas, cfg: dict, right_lines) -> None:
    """Top bar: wordmark on the left, one or two right-aligned elements.
    `right_lines` is a list of (text, font, size, color, tracking) drawn
    left-to-right ending flush with the right margin.
    """
    logo = cfg.get("logo_horizontal", "")
    if logo and os.path.exists(logo):
        T.draw_logo(c, logo, T.MARGIN, 40, 108, 22)

    x = T.PAGE_W - T.MARGIN
    # lay out right-to-left so the group ends flush right
    gap = 14
    widths = [T.tracked_width(t, f, s, tr) for (t, f, s, _, tr) in right_lines]
    cursor = x
    positions = []
    for w in reversed(widths):
        cursor -= w
        positions.insert(0, cursor)
        cursor -= gap

    # All entries share one baseline (the design bottom-aligns the eyebrow
    # label and the big guide word) rather than a shared box-top — different
    # font sizes have different ascents, so a shared top would misalign them.
    ref_size = max((s for (_, _, s, _, _) in right_lines), default=9)
    shared_baseline = T.baseline(49, ref_size)
    for (text, font, size, color, tracking), px in zip(right_lines, positions):
        line_top = T.PAGE_H - shared_baseline - size * 0.82
        T.draw_text(c, px, line_top, text, font, size, color, tracking=tracking)

    T.hline(c, T.MARGIN, T.PAGE_W - T.MARGIN, 74, T.SAND_LINE, sw=0.75)


def _footer(c: canvas.Canvas, cfg: dict, page_num: int) -> None:
    org = cfg.get("org_name", "")
    year = cfg.get("directory_year", str(date.today().year))
    top = 739.0
    T.hline(c, T.MARGIN, T.PAGE_W - T.MARGIN, top, T.HAIRLINE, sw=0.6)
    T.draw_text(c, T.MARGIN, top + 12, f"{org} · Member Directory {year}",
               "A400", 8, T.FAINT)
    T.draw_text(c, T.PAGE_W - T.MARGIN, top + 9, str(page_num), "J400", 12,
               T.TEAL, align="right")


def _page_bg(c: canvas.Canvas, color=T.PAGE_BG) -> None:
    c.saveState()
    c.setFillColor(color)
    c.rect(0, 0, T.PAGE_W, T.PAGE_H, fill=1, stroke=0)
    c.restoreState()


def _right_stat_block(c: canvas.Canvas, lines: List[str], bottom_top: float = 165.0) -> None:
    """Right-aligned monospace stat lines, bottom-anchored near `bottom_top`
    (baseline-aligned with the bottom of the headline/subhead column)."""
    if not lines:
        return
    c.saveState()
    c.setFont(MONO, 9)
    c.setFillColor(T.FAINT)
    step = 9 * 1.5
    start = bottom_top - (len(lines) - 1) * step
    for i, line in enumerate(lines):
        y = T.baseline(start + i * step, 9)
        c.drawRightString(T.PAGE_W - T.MARGIN, y, line)
    c.restoreState()


def _section_intro(c: canvas.Canvas, eyebrow: str, headline: str, sub: str,
                   sub_max_w: float, right_stat_lines: List[str]) -> None:
    T.draw_text(c, T.MARGIN, 92, headline, "J400", 32, T.TEAL)
    T.draw_paragraph(c, T.MARGIN, 134, sub, "A400", 10, T.MUTED, sub_max_w, leading=15.5)
    _right_stat_block(c, right_stat_lines)
    T.hline(c, T.MARGIN, T.PAGE_W - T.MARGIN, 186, T.SAND_LINE, sw=0.9)


# ── Cover ─────────────────────────────────────────────────────────────

def draw_cover(c: canvas.Canvas, cfg: dict, households: List[Household]) -> None:
    org = cfg.get("org_name", "Member Directory")
    year = cfg.get("directory_year", str(date.today().year))
    total_members = sum(len(h.members) for h in households)
    cities = len({(h.city or "").strip().title() for h in households if (h.city or "").strip()})

    _page_bg(c, T.COVER_BG)

    logo = cfg.get("logo_circle", "")
    if logo and os.path.exists(logo):
        T.draw_logo(c, logo, T.PAGE_W / 2 - 64, 92, 128, 128)

    T.draw_text(c, T.PAGE_W / 2, 268, "MEMBER DIRECTORY", "J300", 12, T.MIST,
               align="center", tracking=0.42)

    words = org.split()
    line1 = words[0] if words else org
    rest = " ".join(words[1:])
    max_w = T.PAGE_W - 2 * 68
    rest_lines = T.wrap_lines(rest, "J400", 44, max_w) if rest else []
    all_lines = [line1] + rest_lines
    ly = 306
    for line in all_lines:
        T.draw_text(c, T.PAGE_W / 2, ly, line, "J400", 44, T.CREAM, align="center")
        ly += 44 * 1.08

    c.saveState()
    c.setStrokeColor(T.SAND_LINE)
    c.setLineWidth(1)
    yy = T.Y(452)
    c.line(T.PAGE_W / 2 - 22, yy, T.PAGE_W / 2 + 22, yy)
    c.restoreState()

    T.draw_text(c, T.PAGE_W / 2, 478, "  ".join(year), "J300", 68, T.SAND_LINE,
               align="center", tracking=0.04)

    # bottom sand panel (from CSS top ~578 down to the page bottom)
    band_top = 578.0
    T.rect(c, 0, band_top, T.PAGE_W, T.PAGE_H - band_top, fc=T.COVER_PANEL)

    # Panel padding-top 30, then value (30pt line box) + 7pt gap + label (8pt
    # line box) — the label must clear the value's own height before the gap.
    stat_value_top = band_top + 30
    stat_label_top = stat_value_top + 30 + 7
    divider_top = stat_label_top + 8 + 24   # + label height + margin-top to divider
    footnote_top = divider_top + 14          # divider's padding-top

    stats = [(str(len(households)), "Households"), (str(total_members), "Members"),
             (str(cities), "Cities")]
    col_w = (T.PAGE_W - 2 * 56) / 3
    for i, (val, label) in enumerate(stats):
        sx = 56 + col_w * i + col_w / 2
        T.draw_text(c, sx, stat_value_top, val, "J400", 30, T.TEAL, align="center")
        T.draw_text(c, sx, stat_label_top, label.upper(), "A500", 8, T.SAGE,
                   align="center", tracking=0.16)

    T.hline(c, 56, T.PAGE_W - 56, divider_top, T.PANEL_LINE, sw=0.75)
    T.draw_text(c, 56, footnote_top,
               f"For the personal use of {org} members. Please don't reproduce or share.",
               "A400", 8.5, T.COVER_FOOTNOTE, align="left")
    T.draw_text(c, T.PAGE_W - 56, footnote_top, "CONFIDENTIAL", "A500", 8.5, T.TEAL,
               align="right", tracking=0.1)


# ── Welcome ───────────────────────────────────────────────────────────

def draw_welcome(c: canvas.Canvas, cfg: dict, contents: List[tuple], page_num: int) -> None:
    w = cfg.get("welcome", {}) or {}
    org = cfg.get("org_name", "Member Directory")

    c.showPage()
    _page_bg(c)
    T.rect(c, 0, 0, T.PAGE_W, 236, fc=T.COVER_BG)

    logo = cfg.get("logo_circle", "")
    if logo and os.path.exists(logo):
        T.draw_logo(c, logo, 54, 44, 58, 58)

    T.draw_text(c, 54, 132, w.get("eyebrow", "Welcome").upper(), "J300", 11, T.MIST, tracking=0.34)

    headline = w.get("headline", "")
    hl_lines = T.wrap_lines(headline, "J400", 30, T.PAGE_W - 54 - 120 - 54)
    hy = 160
    for line in hl_lines:
        T.draw_text(c, 54, hy, line, "J400", 30, T.CREAM)
        hy += 30 * 1.2

    left_w = T.PAGE_W - 54 - 192 - 24 - 54
    right_x = T.PAGE_W - 54 - 192

    cy = 286
    for para in w.get("paragraphs", []):
        cy = T.draw_paragraph(c, 54, cy, para, "A400", 11, T.BODY, left_w, leading=18.7) + 14

    if w.get("signoff_name"):
        cy += 10
        T.draw_text(c, 54, cy, w["signoff_name"], "J400", 15, T.TEAL)
        cy += 19
        T.draw_text(c, 54, cy, w.get("signoff_role", "").upper(), "A400", 8.5, T.MUTED_SOFT, tracking=0.1)

    # "How to use" box — measure each item's wrapped height first so the
    # box (and the Contents box below it) never overlap.
    box_top = 286
    item_w = 192 - 32 - 18
    items = w.get("how_to_use", [])
    item_lines = [T.wrap_lines(item, "A400", 9.5, item_w) for item in items]
    content_h = sum(max(len(lines) * 9.5 * 1.45, 9 * 1.4) + 8 for lines in item_lines)
    box_h = 16 + 12 + 8 + content_h + 8

    T.rect(c, right_x, box_top, 192, box_h, fc=T.SAND)
    T.draw_text(c, right_x + 16, box_top + 16, "HOW TO USE THIS BOOK", "A500", 9, T.SAGE, tracking=0.14)
    ny = box_top + 16 + 12 + 8
    for i, lines in enumerate(item_lines, start=1):
        T.draw_text(c, right_x + 16, ny, str(i), "J400", 11, T.TEAL)
        ly = ny
        for line in lines:
            T.draw_text(c, right_x + 16 + 18, ly, line, "A400", 9.5, T.BODY)
            ly += 9.5 * 1.45
        ny = max(ny + 9 * 1.4, ly) + 8

    # Contents box
    box2_top = box_top + box_h + 14
    row_h = 9.5 * 1.3 + 8
    box2_h = 16 + 9 + 9 + len(contents) * row_h
    T.rect(c, right_x, box2_top, 192, box2_h, sc=T.SAND_LINE, sw=1)
    T.draw_text(c, right_x + 16, box2_top + 15, "CONTENTS", "A500", 9, T.MUTED_SOFT, tracking=0.14)
    ry = box2_top + 15 + 9 + 9
    for name, pg in contents:
        T.draw_text(c, right_x + 16, ry, name, "A400", 9.5, T.BODY)
        T.draw_text(c, T.PAGE_W - 54 - 16, ry - 1, str(pg), "J400", 11, T.TEAL, align="right")
        T.hline(c, right_x + 16, T.PAGE_W - 54 - 16, ry + row_h - 8, T.HAIRLINE_LT, sw=0.5)
        ry += row_h

    T.hline(c, 54, T.PAGE_W - 54, 774 - 11, T.HAIRLINE, sw=0.6)
    T.draw_text(c, 54, 774, f"{org} · Member Directory {cfg.get('directory_year', '')}", "A400", 8, T.FAINT)
    T.draw_text(c, T.PAGE_W - 54, 771, str(page_num), "J400", 12, T.TEAL, align="right")


# ── Staff & elders ────────────────────────────────────────────────────

def draw_staff_pages(c: canvas.Canvas, cfg: dict, groups: List[P.StaffGroup],
                     start_page: int, photos_dir: str, crops: dict, faces=None) -> int:
    se = cfg.get("staff_elders", {}) or {}
    page_num = start_page

    c.showPage()
    _page_bg(c)
    right = [("WHO TO CALL", "A500", 9, T.MUTED_SOFT, 0.14)]
    _header_bar(c, cfg, right)
    _footer(c, cfg, page_num)

    T.draw_text(c, T.MARGIN, 92, "Elders & staff", "J400", 32, T.TEAL)
    T.hline(c, T.MARGIN, T.PAGE_W - T.MARGIN, P.STAFF_RULE_TOP, T.SAND_LINE, sw=0.9)

    cy = P.STAFF_TOP
    col_w = (T.PAGE_W - 2 * T.MARGIN - (P.STAFF_COLS - 1) * P.STAFF_COL_GAP) / P.STAFF_COLS

    for g in groups:
        rows = (len(g.people) + P.STAFF_COLS - 1) // P.STAFF_COLS
        gh = P.STAFF_GROUP_LABEL_H + rows * (P.STAFF_PERSON_H + P.STAFF_ROW_GAP)
        if cy + gh > T.PAGE_H - P.STAFF_BREAK_BOTTOM and cy > P.STAFF_TOP:
            page_num += 1
            c.showPage()
            _page_bg(c)
            _header_bar(c, cfg, right)
            _footer(c, cfg, page_num)
            cy = P.STAFF_CONT_TOP

        T.draw_text(c, T.MARGIN, cy, g.label.upper(), "A500", 9, T.TEAL, tracking=0.14)
        line_x = T.MARGIN + T.tracked_width(g.label.upper(), "A500", 9, 0.14) + 9
        note_w = pdfmetrics.stringWidth(g.note, MONO, 8) if g.note else 0
        line_end = T.PAGE_W - T.MARGIN - (note_w + 9 if g.note else 0)
        T.hline(c, line_x, max(line_x, line_end), cy + 5, T.HAIRLINE)
        if g.note:
            T.draw_text(c, T.PAGE_W - T.MARGIN, cy, g.note, MONO, 8, T.QUIET, align="right")
        cy += P.STAFF_GROUP_LABEL_H

        for i, p in enumerate(g.people):
            col = i % P.STAFF_COLS
            row = i // P.STAFF_COLS
            cell_x = T.MARGIN + col * (col_w + P.STAFF_COL_GAP)
            py = cy + row * (P.STAFF_PERSON_H + P.STAFF_ROW_GAP)

            head = get_staff_image(p.member_id, photos_dir,
                                   width=px(P.STAFF_PHOTO_W), height=px(P.STAFF_PHOTO_H),
                                   crops=crops, explicit_path=p.photo, faces=faces)
            if head is not None:
                T.draw_image_cover(c, head, cell_x, py, P.STAFF_PHOTO_W, P.STAFF_PHOTO_H)
            else:
                T.silhouette_placeholder(c, cell_x, py, P.STAFF_PHOTO_W, P.STAFF_PHOTO_H)

            tx = cell_x + P.STAFF_PHOTO_W + 10
            tw = col_w - (P.STAFF_PHOTO_W + 10)
            T.draw_text(c, tx, py + 1, T.fit_line(p.name, "A600", 10, tw), "A600", 10, T.INK)
            T.draw_text(c, tx, py + 14, T.fit_line(p.role, "A400", 8, tw), "A400", 8, T.TEAL_SOFT)
            T.draw_text(c, tx, py + 30, p.cell, "A400", 8.5, T.INK_SOFT)
            T.draw_text(c, tx, py + 42, T.fit_line(p.email, "A400", 7, tw), "A400", 7, T.FAINT)

        cy += rows * (P.STAFF_PERSON_H + P.STAFF_ROW_GAP) + P.STAFF_GROUP_GAP

    # Church office box (only if it fits, else a fresh page). Fixed height:
    # 16pt padding top/bottom + the label/address stack's own ~27pt content.
    box_h = P.STAFF_OFFICE_BOX_H
    if P.office_box_needs_new_page(cy):
        page_num += 1
        c.showPage()
        _page_bg(c)
        _header_bar(c, cfg, right)
        _footer(c, cfg, page_num)
        cy = P.STAFF_CONT_TOP
    box_top = max(cy - P.STAFF_GROUP_GAP + 10, P.STAFF_OFFICE_TOP)
    T.rect(c, T.MARGIN, box_top, T.PAGE_W - 2 * T.MARGIN, box_h, fc=T.SAND)
    T.draw_text(c, T.MARGIN + 18, box_top + 22, se.get("church_office_label", "Church office").upper(),
               "A500", 8.5, T.SAGE, tracking=0.14)
    T.draw_text(c, T.MARGIN + 18, box_top + 38, se.get("church_office_address", ""), "A400", 9.5, T.BODY)
    T.draw_text(c, T.PAGE_W - T.MARGIN - 18, box_top + 33, se.get("church_office_phone", ""),
               "J400", 18, T.TEAL, align="right")

    return page_num


# ── Households grid ───────────────────────────────────────────────────

def _headshot(c: canvas.Canvas, m, x: float, top: float, w: float, h: float,
              photos_dir: str, crops: dict, faces) -> None:
    """An adult's headshot framed on their face, or a neutral silhouette when
    none is on file (or the member set show_photo=FALSE)."""
    img = None
    if m.show_photo:
        # Short slots (a family tile's stacked headshots) crop in tighter so
        # the face stays a readable size.
        frac = 0.5 if h < 50 else 0.36
        img = get_headshot_image(m.member_id, photos_dir, px(w), px(h),
                                 crops=crops, faces=faces, face_frac=frac)
    if img is not None:
        T.draw_image_cover(c, img, x, top, w, h, radius=P.TILE_RADIUS)
    else:
        T.silhouette_placeholder(c, x, top, w, h, radius=P.TILE_RADIUS)


def _band(c: canvas.Canvas, hh: Household, layout: str, x: float, top: float, w: float,
          photos_dir: str, crops: dict, faces) -> None:
    """The 91pt photo band every tile opens with."""
    people = P.tile_people(hh)
    H, gap = P.BAND_H, P.BAND_GAP
    if layout == P.LAYOUT_FAMILY:
        pw = w - gap - P.FAMILY_HEAD_W
        img = get_household_image(hh.household_id, photos_dir, px(pw), px(H),
                                  crops=crops, faces=faces)
        if img is not None:
            T.draw_image_cover(c, img, x, top, pw, H, radius=P.TILE_RADIUS)
        else:                                      # file found at plan time but unreadable
            T.rect(c, x, top, pw, H, fc=T.STRIPE_A)
        n = len(people)
        hh_h = (H - gap * (n - 1)) / n
        hx = x + pw + gap
        for i, m in enumerate(people):           # stacked in contact-line order
            _headshot(c, m, hx, top + i * (hh_h + gap), P.FAMILY_HEAD_W, hh_h,
                      photos_dir, crops, faces)
    elif layout == P.LAYOUT_SINGLE:
        _headshot(c, people[0], x, top, P.SINGLE_HEAD_W, H, photos_dir, crops, faces)
    else:
        n = len(people)
        hw = (w - gap * (n - 1)) / n
        for i, m in enumerate(people):           # left to right in contact-line order
            _headshot(c, m, x + i * (hw + gap), top, hw, H, photos_dir, crops, faces)


def _name_block(c: canvas.Canvas, hh: Household, x: float, top: float, w: float,
                wrap: bool = False) -> None:
    """Household name and two address lines. `wrap` lets each item take a
    second line instead of truncating (SINGLE, where the column is narrow and
    the 91pt headshot beside it leaves vertical room)."""
    def lines(text, font, size):
        if not wrap:
            return [T.fit_line(text, font, size, w)]
        out = T.wrap_lines(text, font, size, w) or [""]
        if len(out) > 2:
            out = [out[0], T.fit_line(" ".join(out[1:]), font, size, w)]
        return out

    cy = top
    for ln in lines(hh.display_name, "A600", 10.5):
        T.draw_text(c, x, cy, ln, "A600", 10.5, T.INK)
        cy += P.NAME_H
    cy += 3
    if hh.address_hidden:
        T.draw_text(c, x, cy, "Address not listed", "A400", 8, T.TILE_GREY)
        return
    for text in (hh.address, hh.city_state):
        for ln in lines(text, "A400", 8):
            T.draw_text(c, x, cy, ln, "A400", 8, T.TILE_GREY)
            cy += P.ADDR_LINE_H


def _draw_tile(c: canvas.Canvas, x: float, top: float, w: float, hh: Household,
               layout: str, photos_dir: str, crops: dict, faces) -> None:
    people = P.tile_people(hh)
    _band(c, hh, layout, x, top, w, photos_dir, crops, faces)

    if layout == P.LAYOUT_SINGLE:
        tx = x + P.SINGLE_HEAD_W + P.SINGLE_GAP
        _name_block(c, hh, tx, top, x + w - tx, wrap=True)
        cy = top + P.BAND_H
    else:
        _name_block(c, hh, x, top + P.BAND_H + 6, w)
        cy = top + P.BAND_H + P.NAME_BLOCK_H

    cy += 6
    T.hline(c, x, x + w, cy + 0.5, T.SAND_LINE, sw=1.0)   # 1pt rule filling cy..cy+1
    cy += 1 + 5

    for i, m in enumerate(people):
        if i:
            cy += 4
        T.draw_text(c, x, cy, T.fit_line(m.first_name, "A600", 8.5, w * 0.5), "A600", 8.5, T.TEAL)
        T.draw_text(c, x + w, cy, m.cell, "A400", 8.5, T.INK_SOFT, align="right")
        cy += 8.5 * 1.2 + 1
        T.draw_text(c, x, cy, T.fit_line(m.email, "A400", 7, w), "A400", 7, T.TILE_GREY)
        cy += 7 * 1.2

    font, size, lines = P.kids_layout(hh)
    if lines:
        cy += 4
        T.draw_text(c, x, cy, "KIDS", "A500", 7, T.TILE_GREY, tracking=0.08)
        kx = x + P.kids_label_w()
        lh = P.kids_line_h(size)
        for i, ln in enumerate(lines):
            # keep the names' baseline on the label's when the size steps down
            T.draw_text(c, kx, cy + i * lh + (7.5 - size) * 0.82, ln, font, size,
                        T.TILE_GREY)


def draw_households_pages(c: canvas.Canvas, cfg: dict, plan: P.HouseholdsPlan,
                          photos_dir: str, start_page: int, crops: dict, faces) -> int:
    for pi, placements in enumerate(plan.pages):
        page_num = start_page + pi
        first_lt, last_lt = plan.guide_words[pi]
        guide = f"{first_lt} — {last_lt}" if first_lt or last_lt else ""

        c.showPage()
        _page_bg(c)

        right = [
            ("HOUSEHOLDS", "A500", 9, T.MUTED_SOFT, 0.14),
        ]
        if guide:
            right.append((guide, "J400", 22, T.TEAL, 0.02))
        _header_bar(c, cfg, right)
        _footer(c, cfg, page_num)

        for pl in placements:
            x, top = P.slot_xy(pl.row, pl.col)
            _draw_tile(c, x, top, P.TILE_W, pl.hh, plan.layouts[pl.hh.household_id],
                       photos_dir, crops, faces)

    return start_page + len(plan.pages) - 1


# ── First-name index ──────────────────────────────────────────────────

def draw_index_pages(c: canvas.Canvas, cfg: dict, colplan: P.ColumnPlan,
                     start_page: int, total_members: int, total_households: int) -> int:
    for pi, cols in enumerate(colplan.pages):
        page_num = start_page + pi
        c.showPage()
        _page_bg(c)
        right = [("INDEX", "A500", 9, T.MUTED_SOFT, 0.14)]
        _header_bar(c, cfg, right)
        _footer(c, cfg, page_num)

        if pi == 0:
            _section_intro(
                c, "Index", "Index of names",
                "Every member by first name — for when you know the face and the "
                "first name but not the family. Numbers are page numbers.",
                340, [f"{total_members} members", f"{total_households} households"])
            top = P.INDEX_TOP
        else:
            top = 96.0

        for ci, col in enumerate(cols):
            x = T.MARGIN + ci * (P.INDEX_COL_W + P.INDEX_COL_GAP)
            cy = top
            for e in col:
                if e.is_letter:
                    letter_top = cy + 10
                    T.draw_text(c, x, letter_top, e.letter, "J400", 13, T.TEAL)
                    T.hline(c, x + 18, x + P.INDEX_COL_W, T.text_mid(letter_top, 13),
                           T.SAND_LINE, sw=0.6)
                    cy += e.height
                else:
                    label = f"{e.first} {e.last}"
                    max_w = P.INDEX_COL_W - 22
                    fw = pdfmetrics.stringWidth(e.first + " ", "A600", 8.5)
                    T.draw_text(c, x, cy + 3, e.first + " ", "A600", 8.5, T.INK_SOFT)
                    remaining = max(0, max_w - fw)
                    T.draw_text(c, x + fw, cy + 3, T.fit_line(e.last, "A400", 8.5, remaining),
                               "A400", 8.5, T.INK_SOFT)
                    T.draw_text(c, x + P.INDEX_COL_W, cy + 3, str(e.page), "A400", 8.5, T.FAINT,
                               align="right")
                    T.hline(c, x, x + P.INDEX_COL_W, cy + e.height - 2, T.HAIRLINE_LT, sw=0.5)
                    cy += e.height

    return start_page + len(colplan.pages) - 1


# ── City & ZIP index ──────────────────────────────────────────────────

def draw_geo_pages(c: canvas.Canvas, cfg: dict, geoplan: P.GeoColumnPlan,
                   start_page: int, groups: List[P.GeoGroup], no_addr: int) -> int:
    total_hh = sum(len(g.rows) for g in groups)
    seen_groups = set()
    for pi, cols in enumerate(geoplan.pages):
        page_num = start_page + pi
        c.showPage()
        _page_bg(c)
        right = [("CITY & ZIP INDEX", "A500", 9, T.MUTED_SOFT, 0.14)]
        _header_bar(c, cfg, right)
        _footer(c, cfg, page_num)

        if pi == 0:
            stat_lines = [f"{len(groups)} city / ZIP groups", f"{total_hh} households"]
            if no_addr:
                stat_lines.append(f"{no_addr} without an address")
            _section_intro(
                c, "City & ZIP index", "By city & ZIP",
                "Every household again, grouped by city and ZIP, cities ordered "
                "geographically. The street address is enough — the city and "
                "ZIP are in the heading.",
                350, stat_lines)
            top = P.GEO_TOP
        else:
            top = 96.0

        for ci, col in enumerate(cols):
            x = T.MARGIN + ci * (P.GEO_COL_W + P.GEO_COL_GAP)
            cy = top
            for gi, (g, chunk) in enumerate(col):
                if gi:
                    cy += P.GEO_GROUP_GAP
                key = (g.city, g.zip)
                is_cont = key in seen_groups
                seen_groups.add(key)

                band_h = 18.0   # fixed box height; GEO_HEADER_H's extra pt is
                                 # clearance below the box, not a taller box
                T.rect(c, x, cy, P.GEO_COL_W, band_h, fc=T.SAND)

                # City, ZIP, and the count all sit on one shared baseline (the
                # design flex-aligns the whole row to it), positioned so the
                # row's tallest element is vertically centered in the band.
                city_txt = g.city.upper() + (" (CONT.)" if is_cont else "")
                zip_size = 10.0 if g.zip else 7.5
                ref_size = max(8.5, zip_size)
                anchor_top = band_h / 2 - ref_size * 0.47
                shared_baseline = T.baseline(cy + anchor_top, ref_size)

                def _row_top(size: float) -> float:
                    return T.PAGE_H - shared_baseline - size * 0.82

                T.draw_text(c, x + 8, _row_top(8.5), city_txt, "A600", 8.5, T.TEAL, tracking=0.11)
                cw = T.tracked_width(city_txt, "A600", 8.5, 0.11)
                if g.zip:
                    T.draw_text(c, x + 8 + cw + 7, _row_top(10), g.zip, "J400", 10, T.TEAL_SOFT, tracking=0.03)
                else:
                    T.draw_text(c, x + 8 + cw + 7, _row_top(7.5), "no ZIP on file", MONO, 7.5, T.FAINTER)
                count_txt = f"{len(chunk)} of {len(g.rows)}" if is_cont else str(len(g.rows))
                T.draw_text(c, x + P.GEO_COL_W - 8, _row_top(7.5), count_txt, "A400", 7.5,
                           T.SAGE_SOFT, align="right")
                cy += P.GEO_HEADER_H
                for r in chunk:
                    T.draw_text(c, x, cy, T.fit_line(r.name, "A600", 8.5, P.GEO_COL_W * 0.48),
                               "A600", 8.5, T.INK_SOFT)
                    T.draw_text(c, x + P.GEO_COL_W, cy, T.fit_line(r.addr, "A400", 7.5, P.GEO_COL_W * 0.55),
                               "A400", 7.5, T.FAINTER, align="right")
                    T.hline(c, x, x + P.GEO_COL_W, cy + 11, T.HAIRLINE_LT, sw=0.5)
                    cy += P.GEO_ROW_H

    return start_page + len(geoplan.pages) - 1


# ── Orchestrator ──────────────────────────────────────────────────────

def render_almanac(households: List[Household], photos_dir: str,
                   output_path: str, cfg: dict) -> str:
    """Two-pass render: plan the whole document as data first (so page
    numbers referenced on earlier pages are correct), then draw it."""

    crops = load_crops(cfg.get("photo_crops_file", ""))
    if crops:
        print(f"  ✓  Loaded {len(crops)} photo crop override(s)")

    # Find faces up front (cached; only new or changed photos are scanned) so
    # every crop can frame on them. face_framing: false turns this off.
    faces = FaceIndex(enabled=bool(cfg.get("face_framing", True)))
    wanted = []
    for hh in households:
        wanted.append(find_family_photo(hh.household_id, photos_dir))
        for m in hh.members:
            wanted.append(find_photo(m.member_id, photos_dir))
            wanted.append(find_staff_photo(m.member_id, photos_dir))
    faces.scan(p for p in wanted if p)

    staff_groups = P.staff_groups_from_members(households, cfg)
    staff_pages = max(1, P.staff_pages_needed(staff_groups))
    households_start = 3 + (staff_pages - 1) + 1  # p3 is the first staff page

    hh_plan = P.plan_households(households, photos_dir)
    tall = [pl.hh for pg in hh_plan.pages for pl in pg if pl.span > 1]
    if tall:
        print(f"  ℹ️   {len(tall)} household(s) too big for one tile take two slots:")
        for hh in tall:
            n, k = len(P.tile_people(hh)), len(hh.children)
            print(f"        • {hh.display_name} ({hh.household_id}): {n} adults"
                  + (f", {k} kid{'s' if k != 1 else ''}" if k else ""))
    households_end = households_start + len(hh_plan.pages) - 1

    index_start = households_end + 1
    total_members = sum(len(h.members) for h in households)
    index_entries = P.build_index_entries(households, hh_plan.page_of, households_start)
    index_plan = P.plan_columns(index_entries, P.INDEX_COLS, P.INDEX_TOP)
    index_end = index_start + len(index_plan.pages) - 1

    geo_start = index_end + 1
    geo_groups = P.build_geo_groups(households)
    no_addr = sum(1 for h in households if not h.address_hidden
                  and not (h.address or "").strip() and not (h.city or "").strip())
    geo_plan = P.plan_geo(geo_groups)

    contents = [
        ("Welcome", 2),
        ("Elders & staff", 3),
        ("Households A–Z", households_start),
        ("Index of names", index_start),
        ("By city & ZIP", geo_start),
    ]

    page_size = (T.PAGE_W, T.PAGE_H)
    c = canvas.Canvas(output_path, pagesize=page_size)

    draw_cover(c, cfg, households)
    draw_welcome(c, cfg, contents, 2)
    draw_staff_pages(c, cfg, staff_groups, 3, photos_dir, crops, faces)
    draw_households_pages(c, cfg, hh_plan, photos_dir, households_start, crops, faces)
    draw_index_pages(c, cfg, index_plan, index_start, total_members, len(households))
    draw_geo_pages(c, cfg, geo_plan, geo_start, geo_groups, no_addr)

    c.save()
    return output_path
