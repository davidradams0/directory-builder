"""
style_alternatives.py — Preview of 3 distinct design themes
"""
import os
import io
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader

# ── Font Setup ───────────────────────────────────────────────────────────────
BASE = os.path.dirname(os.path.abspath(__file__))
FONT_DIR = os.path.join(BASE, "assets", "fonts")

def reg(name, filename):
    path = os.path.join(FONT_DIR, filename)
    if os.path.exists(path):
        pdfmetrics.registerFont(TTFont(name, path))

reg("PF",  "PlayfairDisplay-Regular.ttf")
reg("PFI", "PlayfairDisplay-Italic.ttf")
reg("IR",  "Inter-Regular.ttf")
reg("IM",  "Inter-Medium.ttf")
reg("ISB", "Inter-SemiBold.ttf")

# ── Themes ───────────────────────────────────────────────────────────────────

THEMES = {
    "SLATE": {
        "bg": colors.HexColor("#FFFFFF"),
        "card_bg": colors.HexColor("#F9FAFB"),
        "accent": colors.HexColor("#1E293B"), # Navy
        "accent_lt": colors.HexColor("#E2E8F0"), # Silver
        "text": colors.HexColor("#0F172A"),
        "subtext": colors.HexColor("#64748B"),
        "avatar_shape": "rrect",
        "name_font": "ISB",
        "header_font": "PF",
    },
    "FOREST": {
        "bg": colors.HexColor("#FAF9F6"), # Cream
        "card_bg": colors.HexColor("#FFFFFF"),
        "accent": colors.HexColor("#2D4F36"), # Forest
        "accent_lt": colors.HexColor("#C5A059"), # Bronze
        "text": colors.HexColor("#1A1A1A"),
        "subtext": colors.HexColor("#5F5D59"),
        "avatar_shape": "circle",
        "name_font": "PFI",
        "header_font": "PF",
    },
    "EDITORIAL": {
        "bg": colors.HexColor("#FFFFFF"),
        "card_bg": colors.HexColor("#FFFFFF"),
        "accent": colors.HexColor("#000000"), # Black
        "accent_lt": colors.HexColor("#C41E3A"), # Red
        "text": colors.HexColor("#000000"),
        "subtext": colors.HexColor("#404040"),
        "avatar_shape": "rect",
        "name_font": "IM",
        "header_font": "PF",
    }
}

# ── Sample Data ──────────────────────────────────────────────────────────────
HH = {
    "name": "John & Jane Smith",
    "addr": "123 Maple Drive, Fayetteville, AR",
    "members": [
        {"name": "John Smith", "cell": "(479) 555-0101", "email": "john@email.com", "ini": "JS"},
        {"name": "Jane Smith", "cell": "(479) 555-0102", "email": "jane@email.com", "ini": "JS"}
    ],
    "children": "Emma, Caleb"
}

# ── Drawing Utils ────────────────────────────────────────────────────────────

def rrect(c, x, y, w, h, r=6, fc=None, sc=None, sw=0.5):
    p = c.beginPath()
    p.moveTo(x+r, y); p.lineTo(x+w-r, y); p.arcTo(x+w-r, y, x+w, y+r, -90, 90)
    p.lineTo(x+w, y+h-r); p.arcTo(x+w-r, y+h-r, x+w, y+h, 0, 90)
    p.lineTo(x+r, y+h); p.arcTo(x, y+h-r, x+r, y+h, 90, 90)
    p.lineTo(x, y+r); p.arcTo(x, y, x+r, y+r, 180, 90); p.close()
    if fc: c.setFillColor(fc)
    if sc: c.setStrokeColor(sc); c.setLineWidth(sw)
    c.drawPath(p, fill=1 if fc else 0, stroke=1 if sc else 0)

def draw_preview_card(c, x, y_top, theme_name):
    t = THEMES[theme_name]
    w = 3.4 * inch
    h = 2.4 * inch
    y = y_top - h

    # Card
    if theme_name == "SLATE":
        rrect(c, x, y, w, h, r=10, fc=t["card_bg"], sc=t["accent_lt"], sw=1)
    elif theme_name == "FOREST":
        rrect(c, x, y, w, h, r=0, fc=t["card_bg"], sc=t["accent_lt"], sw=0.5)
        c.setStrokeColor(t["accent_lt"]); c.setLineWidth(2)
        c.line(x, y_top, x+w, y_top)
    else: # EDITORIAL
        c.setStrokeColor(t["accent"]); c.setLineWidth(1.5)
        c.rect(x, y, w, h, fill=0, stroke=1)
        c.setFillColor(t["accent"])
        c.rect(x, y_top - 0.35*inch, w, 0.35*inch, fill=1, stroke=0)

    # Header
    ty = y_top - 0.15*inch
    if theme_name == "EDITORIAL":
        c.setFont(t["header_font"], 12); c.setFillColor(colors.white)
        c.drawString(x+10, ty - 0.1*inch, HH["name"].upper())
    else:
        c.setFont(t["header_font"], 13); c.setFillColor(t["accent"])
        c.drawString(x+10, ty - 0.1*inch, HH["name"])
    
    ty -= 0.4*inch
    c.setFont("IR", 7.5); c.setFillColor(t["subtext"])
    c.drawString(x+10, ty, HH["addr"])

    # Members
    ty -= 0.35*inch
    ar = 0.22 * inch
    for m in HH["members"]:
        ax = x + 10 + ar
        ay = ty - ar
        
        # Avatar
        c.setFillColor(t["accent"])
        if t["avatar_shape"] == "circle":
            c.circle(ax, ay, ar, fill=1, stroke=0)
        elif t["avatar_shape"] == "rrect":
            rrect(c, ax-ar, ay-ar, ar*2, ar*2, r=5, fc=t["accent"])
        else:
            c.rect(ax-ar, ay-ar, ar*2, ar*2, fill=1, stroke=0)
            
        c.setFillColor(colors.white); c.setFont("PF", ar*0.8)
        c.drawCentredString(ax, ay - ar*0.3, m["ini"])

        tx = ax + ar + 8
        c.setFont(t["name_font"], 9); c.setFillColor(t["text"])
        c.drawString(tx, ay + 0.05*inch, m["name"])
        c.setFont("IR", 7); c.setFillColor(t["accent_lt"] if theme_name != "EDITORIAL" else t["accent_lt"])
        c.drawString(tx, ay - 0.08*inch, f"{m['cell']}  ·  {m['email']}")
        
        ty -= 0.55*inch

# ── Main ─────────────────────────────────────────────────────────────────────

def make_previews():
    c = canvas.Canvas("style_alternatives.pdf", pagesize=letter)
    pw, ph = letter
    m = 0.75 * inch

    for i, name in enumerate(["SLATE", "FOREST", "EDITORIAL"]):
        t = THEMES[name]
        
        # Page BG
        c.setFillColor(t["bg"])
        c.rect(0, 0, pw, ph, fill=1, stroke=0)
        
        # Title
        c.setFont("PF", 24); c.setFillColor(t["accent"])
        c.drawCentredString(pw/2, ph - 1.2*inch, f"Style Option {i+1}: {name.title()}")
        c.setFont("IR", 10); c.setFillColor(t["subtext"])
        c.drawCentredString(pw/2, ph - 1.5*inch, "Alternative aesthetic for Harvest Community Church")
        
        # Draw 2 columns of cards
        draw_preview_card(c, m, ph - 2.5*inch, name)
        draw_preview_card(c, pw - m - 3.4*inch, ph - 2.5*inch, name)
        
        draw_preview_card(c, m, ph - 5.2*inch, name)
        draw_preview_card(c, pw - m - 3.4*inch, ph - 5.2*inch, name)
        
        # Footer note
        c.setFont("IR", 8); c.setFillColor(t["subtext"])
        c.drawCentredString(pw/2, 0.5*inch, "Sample layout preview · All data remains local")
        
        c.showPage()

    c.save()
    print("✅ Saved style_alternatives.pdf")

if __name__ == "__main__":
    make_previews()
