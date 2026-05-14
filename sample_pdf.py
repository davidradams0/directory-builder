"""
Member Directory — Premium Redesign
Fonts: Playfair Display (headings) + Inter (body)
"""
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
import os

# ── Font registration ─────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "assets", "fonts")

pdfmetrics.registerFont(TTFont("PF",  os.path.join(FONT_DIR, "PlayfairDisplay-Regular.ttf")))
pdfmetrics.registerFont(TTFont("PFI", os.path.join(FONT_DIR, "PlayfairDisplay-Italic.ttf")))
pdfmetrics.registerFont(TTFont("IR",  os.path.join(FONT_DIR, "Inter-Regular.ttf")))
pdfmetrics.registerFont(TTFont("IM",  os.path.join(FONT_DIR, "Inter-Medium.ttf")))
pdfmetrics.registerFont(TTFont("ISB", os.path.join(FONT_DIR, "Inter-SemiBold.ttf")))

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
CARD_BG    = colors.HexColor("#FFFFFF")

ZONE_COLORS = {
    "North Nashville":   colors.HexColor("#3D6B60"),
    "Central Nashville": colors.HexColor("#3D5A7A"),
    "South Nashville":   colors.HexColor("#7A5A2A"),
    "East Nashville":    colors.HexColor("#5A3D6B"),
}

PAGE_W, PAGE_H = letter
M       = 0.62 * inch
COL_GAP = 0.22 * inch
COL_W   = (PAGE_W - 2 * M - COL_GAP) / 2

# ── Sample data ───────────────────────────────────────────────────────────────
HOUSEHOLDS = [
    {"family_name": "The Anderson Family", "address": "88 Ridge Road",
     "city_state": "Goodlettsville, TN 37072", "home_phone": "(615) 555-0110",
     "zone": "North Nashville",
     "members": [
         {"name": "Mark Anderson",  "role": "Head",     "cell": "(615) 555-0111", "email": "mark.anderson@email.com",  "ini": "MA"},
         {"name": "Carol Anderson", "role": "Spouse",   "cell": "(615) 555-0112", "email": "carol.anderson@email.com", "ini": "CA"},
         {"name": "Luke, Sophie",   "role": "Children", "cell": "",               "email": "",                         "ini": ""},
     ]},
    {"family_name": "The Collins Family", "address": "204 Pine Street",
     "city_state": "Madison, TN 37115", "home_phone": "(615) 555-0120",
     "zone": "North Nashville",
     "members": [
         {"name": "David Collins", "role": "Head", "cell": "(615) 555-0121", "email": "david.collins@email.com", "ini": "DC"},
     ]},
    {"family_name": "The Hernandez Family", "address": "33 Church Street",
     "city_state": "Nashville, TN 37203", "home_phone": "(615) 555-0130",
     "zone": "Central Nashville",
     "members": [
         {"name": "Luis Hernandez",  "role": "Head",     "cell": "(615) 555-0131", "email": "luis.h@email.com",  "ini": "LH"},
         {"name": "Maria Hernandez", "role": "Spouse",   "cell": "(615) 555-0132", "email": "maria.h@email.com", "ini": "MH"},
         {"name": "Sofia, Carlos",   "role": "Children", "cell": "",               "email": "",                  "ini": ""},
     ]},
    {"family_name": "The Johnson Family", "address": "99 Forest Drive",
     "city_state": "Franklin, TN 37064", "home_phone": "(615) 555-0140",
     "zone": "South Nashville",
     "members": [
         {"name": "Mike Johnson",  "role": "Head",   "cell": "(615) 555-0141", "email": "mike.j@email.com", "ini": "MJ"},
         {"name": "Lisa Johnson",  "role": "Spouse", "cell": "(615) 555-0142", "email": "lisa.j@email.com", "ini": "LJ"},
     ]},
    {"family_name": "The Kim Family", "address": "710 Broadway",
     "city_state": "Nashville, TN 37203", "home_phone": "(615) 555-0150",
     "zone": "Central Nashville",
     "members": [
         {"name": "Andrew Kim", "role": "Head",     "cell": "(615) 555-0151", "email": "andrew.kim@email.com", "ini": "AK"},
         {"name": "Rachel Kim", "role": "Spouse",   "cell": "(615) 555-0152", "email": "rachel.kim@email.com", "ini": "RK"},
         {"name": "Noah, Ella", "role": "Children", "cell": "",               "email": "",                     "ini": ""},
     ]},
    {"family_name": "The Nguyen Family", "address": "512 Elm Avenue",
     "city_state": "Hendersonville, TN 37075", "home_phone": "(615) 555-0160",
     "zone": "North Nashville",
     "members": [
         {"name": "Peter Nguyen", "role": "Head",   "cell": "(615) 555-0161", "email": "peter.n@email.com", "ini": "PN"},
         {"name": "Amy Nguyen",   "role": "Spouse", "cell": "(615) 555-0162", "email": "amy.n@email.com",   "ini": "AN"},
     ]},
    {"family_name": "The Smith Family", "address": "123 Maple Drive",
     "city_state": "Nashville, TN 37205", "home_phone": "(615) 555-0170",
     "zone": "Central Nashville",
     "members": [
         {"name": "John Smith",  "role": "Head",     "cell": "(615) 555-0171", "email": "john.smith@email.com", "ini": "JS"},
         {"name": "Jane Smith",  "role": "Spouse",   "cell": "(615) 555-0172", "email": "jane.smith@email.com", "ini": "JS"},
         {"name": "Emma, Caleb", "role": "Children", "cell": "",               "email": "",                     "ini": ""},
     ]},
    {"family_name": "The Thompson Family", "address": "456 Oak Avenue",
     "city_state": "Brentwood, TN 37027", "home_phone": "(615) 555-0180",
     "zone": "South Nashville",
     "members": [
         {"name": "Robert Thompson", "role": "Head",     "cell": "(615) 555-0181", "email": "robert.t@email.com", "ini": "RT"},
         {"name": "Susan Thompson",  "role": "Spouse",   "cell": "(615) 555-0182", "email": "susan.t@email.com",  "ini": "ST"},
         {"name": "Madison",         "role": "Children", "cell": "",               "email": "",                   "ini": ""},
     ]},
    {"family_name": "The Williams Family", "address": "18 Magnolia Lane",
     "city_state": "Nolensville, TN 37135", "home_phone": "(615) 555-0190",
     "zone": "South Nashville",
     "members": [
         {"name": "Tom Williams",  "role": "Head",   "cell": "(615) 555-0191", "email": "tom.w@email.com",  "ini": "TW"},
         {"name": "Beth Williams", "role": "Spouse", "cell": "(615) 555-0192", "email": "beth.w@email.com", "ini": "BW"},
     ]},
]

# ── Drawing utilities ─────────────────────────────────────────────────────────

def rrect(c, x, y, w, h, r=6, fc=None, sc=None, sw=0.5):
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

def draw_avatar(c, cx, cy, r, initials):
    """Circular avatar with initials and gold ring."""
    c.saveState()
    p = c.beginPath(); p.circle(cx, cy, r + 1.8)
    c.setFillColor(GOLD_LT); c.drawPath(p, fill=1, stroke=0)
    p = c.beginPath(); p.circle(cx, cy, r)
    c.setFillColor(colors.HexColor("#232320")); c.drawPath(p, fill=1, stroke=0)
    fs = r * 0.68
    c.setFillColor(CREAM); c.setFont("PF", fs)
    c.drawCentredString(cx, cy - fs * 0.33, initials[:2] if initials else "")
    c.restoreState()

def draw_family_photo_placeholder(c, x, y, w, h):
    """Elegant placeholder for a family photo."""
    # Rounded rect frame
    rrect(c, x, y, w, h, r=5, fc=GHOST, sc=STONE_LT, sw=0.6)

    # Camera body shape (simplified)
    cx = x + w / 2
    cy = y + h / 2 + 0.02 * inch
    cr = min(w, h) * 0.22

    c.saveState()
    c.setStrokeColor(STONE_LT)
    c.setLineWidth(1.0)
    c.setFillColor(colors.HexColor("#D8D4CC"))

    # lens circle
    p = c.beginPath(); p.circle(cx, cy, cr)
    c.drawPath(p, fill=1, stroke=0)

    # inner lens ring
    p = c.beginPath(); p.circle(cx, cy, cr * 0.65)
    c.setFillColor(STONE_LT)
    c.drawPath(p, fill=1, stroke=0)

    # label
    c.setFont("IR", 6.5)
    c.setFillColor(STONE)
    c.drawCentredString(cx, y + 0.13 * inch, "family photo")
    c.restoreState()

def page_bg(c):
    c.saveState()
    c.setFillColor(BG)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)
    c.restoreState()

def draw_header(c, pg):
    c.saveState()
    c.setFillColor(GOLD)
    c.rect(0, PAGE_H - 0.055 * inch, PAGE_W, 0.055 * inch, fill=1, stroke=0)
    c.setFillColor(WHITE)
    c.rect(0, PAGE_H - 0.50 * inch, PAGE_W, 0.445 * inch, fill=1, stroke=0)
    c.setFont("PF", 10); c.setFillColor(CHARCOAL)
    c.drawString(M, PAGE_H - 0.32 * inch, "Grace Community Church")
    c.setFont("IR", 8.5); c.setFillColor(STONE)
    c.drawRightString(PAGE_W - M, PAGE_H - 0.32 * inch, f"Member Directory  ·  2026  ·  {pg}")
    c.setStrokeColor(GHOST); c.setLineWidth(0.5)
    c.line(M, PAGE_H - 0.50 * inch, PAGE_W - M, PAGE_H - 0.50 * inch)
    c.restoreState()

def draw_footer(c):
    c.saveState()
    c.setStrokeColor(STONE_LT); c.setLineWidth(0.4)
    c.line(M, 0.48 * inch, PAGE_W - M, 0.48 * inch)
    c.setFont("IR", 6.8); c.setFillColor(STONE)
    c.drawCentredString(PAGE_W / 2, 0.26 * inch,
                        "Confidential — for members only · Grace Community Church")
    c.restoreState()

# ── Card layout ───────────────────────────────────────────────────────────────
AVATAR_R  = 0.19 * inch
ROW_H     = 0.68 * inch
HEADER_H  = 0.48 * inch
CHILD_H   = 0.72 * inch   # photo placeholder height + padding
GAP       = 0.14 * inch

def card_height(hh):
    adults   = [m for m in hh["members"] if m["role"] != "Children"]
    children = [m for m in hh["members"] if m["role"] == "Children"]
    return HEADER_H + len(adults) * ROW_H + (CHILD_H if children else 0) + GAP

def draw_card(c, x, y_top, w, hh):
    adults   = [m for m in hh["members"] if m["role"] != "Children"]
    children = [m for m in hh["members"] if m["role"] == "Children"]
    h = card_height(hh)
    y = y_top - h

    # subtle drop shadow
    rrect(c, x + 2, y - 2, w, h, r=7, fc=SHADOW)
    # card body
    rrect(c, x, y, w, h, r=7, fc=CARD_BG)
    # gold left accent
    c.saveState()
    c.setFillColor(GOLD)
    c.rect(x, y + 7, 3, h - 14, fill=1, stroke=0)
    c.restoreState()

    # ── Header ───────────────────────────────────────────────────────────────
    ty = y_top - 0.04 * inch

    # Build display name dynamically (Option 1)
    adults_list = [m for m in adults if m["role"] != "Children"]
    if len(adults_list) == 1:
        display_name = adults_list[0]["name"]
    elif len(adults_list) >= 2:
        m1, m2 = adults_list[0], adults_list[1]
        last1 = m1["name"].split()[-1]
        last2 = m2["name"].split()[-1]
        first1 = m1["name"].split()[0]
        first2 = m2["name"].split()[0]
        if last1 == last2:
            display_name = f"{first1} & {first2} {last1}"
        else:
            display_name = f"{m1['name']} & {m2['name']}"
    else:
        display_name = hh["family_name"]

    c.saveState()
    c.setFont("PF", 11.5); c.setFillColor(CHARCOAL)
    c.drawString(x + 14, ty - 0.175 * inch, display_name)
    ty -= 0.27 * inch

    c.setFont("IR", 7.5); c.setFillColor(STONE)
    c.drawString(x + 14, ty - 0.12 * inch,
                 f"{hh['address']}  ·  {hh['city_state']}")
    ty -= 0.21 * inch

    # separator — extra breathing room after address
    c.setStrokeColor(GHOST); c.setLineWidth(0.5)
    c.line(x + 10, ty, x + w - 10, ty)
    c.restoreState()

    row_y = ty

    # ── Adult rows ────────────────────────────────────────────────────────────
    for mem in adults:
        row_y -= ROW_H
        ax = x + 16 + AVATAR_R
        ay = row_y + ROW_H * 0.5
        draw_avatar(c, ax, ay, AVATAR_R, mem["ini"])

        tx = ax + AVATAR_R + 10
        c.saveState()
        c.setFont("PF", 9.5); c.setFillColor(CHARCOAL)
        c.drawString(tx, ay + 0.095 * inch, mem["name"])
        if mem["cell"]:
            c.setFont("IR", 7.5); c.setFillColor(STONE)
            c.drawString(tx, ay - 0.045 * inch, mem["cell"])
        if mem["email"]:
            c.setFont("IR", 7.0); c.setFillColor(GOLD)
            c.drawString(tx, ay - 0.165 * inch, mem["email"])
        c.setStrokeColor(GHOST); c.setLineWidth(0.3)
        c.line(x + 10, row_y, x + w - 10, row_y)
        c.restoreState()

    # ── Children + family photo placeholder ──────────────────────────────────
    if children:
        photo_w = 0.75 * inch
        photo_h = 0.58 * inch
        photo_x = x + w - photo_w - 10
        photo_y = row_y - CHILD_H + (CHILD_H - photo_h) / 2

        draw_family_photo_placeholder(c, photo_x, photo_y, photo_w, photo_h)

        c.saveState()
        c.setFont("PFI", 7.8); c.setFillColor(STONE)
        names = ", ".join(m["name"] for m in children)
        c.drawString(x + 14, row_y - 0.22 * inch, "Children")
        c.setFont("IR", 8.0); c.setFillColor(CHARCOAL)
        c.drawString(x + 14, row_y - 0.38 * inch, names)
        c.restoreState()

    return h + 0.11 * inch

# ── Cover page ────────────────────────────────────────────────────────────────

def draw_cover(c):
    c.saveState()
    # Dark base
    c.setFillColor(DARK_COVER)
    c.rect(0, 0, PAGE_W, PAGE_H, fill=1, stroke=0)

    # Warm dark top
    c.setFillColor(colors.HexColor("#18170F"))
    c.rect(0, PAGE_H - 4.2 * inch, PAGE_W, 4.2 * inch, fill=1, stroke=0)

    # Gold rule
    c.setFillColor(GOLD)
    c.rect(M, PAGE_H - 4.38 * inch, PAGE_W - 2 * M, 0.03 * inch, fill=1, stroke=0)

    # Eyebrow label
    c.setFont("IR", 8.5); c.setFillColor(GOLD)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 1.55 * inch, "M E M B E R   D I R E C T O R Y")

    # Main title
    c.setFont("PF", 38); c.setFillColor(CREAM)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 2.35 * inch, "Grace Community")
    c.setFont("PFI", 30); c.setFillColor(colors.HexColor("#C8BFA0"))
    c.drawCentredString(PAGE_W / 2, PAGE_H - 2.95 * inch, "Church")

    # Year
    c.setFont("IR", 13); c.setFillColor(STONE)
    c.drawCentredString(PAGE_W / 2, PAGE_H - 4.65 * inch, "2 0 2 6")

    # Stats panel
    py = PAGE_H - 7.4 * inch
    rrect(c, M, py, PAGE_W - 2 * M, 2.65 * inch, r=8,
          fc=colors.HexColor("#1A1912"))

    for i, (label, val) in enumerate([("Households","9"),("Members","21"),("Neighborhoods","3")]):
        sx = M + (PAGE_W - 2*M) / 6 + i * (PAGE_W - 2*M) / 3
        c.setFont("PF", 26); c.setFillColor(CREAM)
        c.drawCentredString(sx, py + 1.75 * inch, val)
        c.setFont("IR", 7.5); c.setFillColor(STONE)
        c.drawCentredString(sx, py + 1.42 * inch, label.upper())

    # vertical dividers in stats
    for i in [1, 2]:
        dx = M + i * (PAGE_W - 2 * M) / 3
        c.setStrokeColor(colors.HexColor("#2E2D22")); c.setLineWidth(0.5)
        c.line(dx, py + 1.15 * inch, dx, py + 2.05 * inch)

    c.setFont("IR", 8.5); c.setFillColor(STONE)
    c.drawCentredString(PAGE_W / 2, py + 0.88 * inch,
                        "Prepared exclusively for the personal use of Grace Community Church members.")
    c.setFont("IR", 7.5); c.setFillColor(colors.HexColor("#4A4840"))
    c.drawCentredString(PAGE_W / 2, py + 0.60 * inch,
                        "Please do not reproduce or distribute without authorization.")

    # Bottom bar
    c.setFillColor(GOLD)
    c.rect(0, 0, PAGE_W, 0.045 * inch, fill=1, stroke=0)
    c.setFont("IR", 7); c.setFillColor(STONE)
    c.drawCentredString(PAGE_W / 2, 0.18 * inch, "CONFIDENTIAL")
    c.restoreState()

# ── Main directory pages ──────────────────────────────────────────────────────

def draw_directory_pages(c, pg):
    sorted_hh = sorted(HOUSEHOLDS, key=lambda h: h["family_name"].split()[-2])

    top_y    = PAGE_H - 0.68 * inch
    bottom_y = 0.62 * inch
    col_xs   = [M, M + COL_W + COL_GAP]
    col, cy, last_letter = 0, top_y, ""

    def next_col():
        nonlocal col, cy
        if col == 0:
            col = 1; cy = top_y
        else:
            draw_footer(c); c.showPage(); pg[0] += 1
            page_bg(c); draw_header(c, pg[0]); col = 0; cy = top_y

    page_bg(c)
    draw_header(c, pg[0])

    for hh in sorted_hh:
        words = hh["family_name"].split()
        letter = (words[-2] if len(words) >= 2 else words[0])[0].upper()
        ch = card_height(hh)
        div_h = 0.34 * inch if letter != last_letter else 0

        if cy - (ch + div_h + 0.11 * inch) < bottom_y:
            next_col()

        x = col_xs[col]

        if letter != last_letter:
            c.saveState()
            c.setFont("PF", 11); c.setFillColor(STONE)
            c.drawString(x, cy - 0.24 * inch, letter)
            c.setStrokeColor(GOLD); c.setLineWidth(0.5)
            c.line(x + 18, cy - 0.19 * inch, x + COL_W, cy - 0.19 * inch)
            c.restoreState()
            cy -= 0.34 * inch
            last_letter = letter

        used = draw_card(c, x, cy, COL_W, hh)
        cy -= used

    draw_footer(c)

# ── Geographic appendix ───────────────────────────────────────────────────────

def draw_appendix(c, pg):
    c.showPage(); pg[0] += 1
    page_bg(c); draw_header(c, pg[0])

    ty = PAGE_H - 0.84 * inch

    c.saveState()
    c.setFont("PF", 19); c.setFillColor(CHARCOAL)
    c.drawString(M, ty, "Geographic Appendix")
    ty -= 0.26 * inch
    c.setFont("PFI", 10); c.setFillColor(STONE)
    c.drawString(M, ty, "Members organized by neighborhood proximity")
    ty -= 0.08 * inch
    c.setStrokeColor(GOLD); c.setLineWidth(0.8)
    c.line(M, ty, PAGE_W - M, ty)
    ty -= 0.14 * inch
    c.setFont("IR", 7.5); c.setFillColor(STONE_LT)
    c.drawString(M, ty, "Zones are determined automatically using ZIP code proximity clustering — no manual setup required.")
    ty -= 0.38 * inch
    c.restoreState()

    zone_map = {}
    for hh in HOUSEHOLDS:
        zone_map.setdefault(hh["zone"], []).append(hh)

    for zone, members in zone_map.items():
        zc = ZONE_COLORS.get(zone, CHARCOAL)
        sorted_m = sorted(members, key=lambda h: h["family_name"].split()[-2])

        c.saveState()
        c.setFillColor(zc)
        c.rect(M, ty - 0.22 * inch, 3.5, 0.28 * inch, fill=1, stroke=0)
        c.setFont("ISB", 9); c.setFillColor(zc)
        c.drawString(M + 12, ty - 0.15 * inch, zone.upper())
        ty -= 0.32 * inch

        for hh in sorted_m:
            adults = [m for m in hh["members"] if m["role"] != "Children"]
            last   = hh["family_name"].split()[-2]
            firsts = " & ".join(m["name"].split()[0] for m in adults[:2])
            c.setFont("IM", 8.5); c.setFillColor(CHARCOAL)
            c.drawString(M + 12, ty, f"{last}, {firsts}")
            c.setFont("IR", 8); c.setFillColor(STONE)
            c.drawString(M + 2.15 * inch, ty,
                         f"{hh['address']}  ·  {hh['city_state']}   {hh['home_phone']}")
            c.setStrokeColor(GHOST); c.setLineWidth(0.3)
            c.line(M + 12, ty - 0.05 * inch, PAGE_W - M, ty - 0.05 * inch)
            ty -= 0.22 * inch

        ty -= 0.22 * inch
        c.restoreState()

    draw_footer(c)

# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    out = os.path.join(BASE, "sample_directory.pdf")
    c = canvas.Canvas(out, pagesize=letter)
    c.setTitle("Grace Community Church — Member Directory 2026")

    draw_cover(c)

    c.showPage()
    pg = [2]
    draw_directory_pages(c, pg)
    draw_appendix(c, pg)

    c.save()
    print(f"✅  Saved → {out}")

if __name__ == "__main__":
    main()
