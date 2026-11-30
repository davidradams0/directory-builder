"""
almanac_plan.py — Pure-data pagination for the Almanac design.

Every page in the directory after the households grid needs to reference a
page number that isn't known until layout happens (the Contents box, the
first-name index, the "guide word" in the households header). Rather than
guess, we compute the *entire* page layout once, as plain data (no canvas,
no drawing) — then the renderer just walks that plan and draws it. This
guarantees the numbers on the page always match where things actually land.
"""
from __future__ import annotations
import csv
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from reportlab.pdfbase import pdfmetrics

from .models import Household, Member

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP_CENTROIDS_PATH = os.path.join(BASE, "assets", "zip_centroids.csv")
NO_ADDRESS_LABEL = "No address on file"

PAGE_W, PAGE_H, MARGIN = 612.0, 792.0, 54.0
CONTENT_BOTTOM = 88.0          # pt from page bottom; nothing draws below this
COLUMN_GAP = 19.0
ROW_GAP = 15.0

TILE_TOP = 96.0                # CSS top where the households grid starts
TILE_COLS = 3
TILE_W = (PAGE_W - 2 * MARGIN - (TILE_COLS - 1) * COLUMN_GAP) / TILE_COLS

# Households grid: layout "3a" (Directory Layout Tests in the design canvas).
# A fixed 3 x 3 grid, every tile 202pt, so each page holds nine households and
# rows line up from page to page. Each tile opens with a 91pt photo band:
#   FAMILY  household photo on file: photo + the adults' headshots stacked beside it
#   SINGLE  one adult: headshot with the name and address beside it
#   COUPLE  two or more adults: headshots side by side
# A household whose contents can't fit in 202pt spans two slots in its column.
LAYOUT_FAMILY, LAYOUT_SINGLE, LAYOUT_COUPLE = "family", "single", "couple"
TILE_ROWS = 3
TILE_H = 202.0
TILE_ROW_GAP = 12.0
TILE_SPAN_H = 2 * TILE_H + TILE_ROW_GAP
TILE_RADIUS = 2.0
BAND_H = 91.0
BAND_GAP = 4.0                 # between photos inside the band
FAMILY_HEAD_W = 52.0           # FAMILY: headshot column beside the household photo
SINGLE_HEAD_W = 73.0
SINGLE_GAP = 8.0
SINGLE_TEXT_W = TILE_W - SINGLE_HEAD_W - SINGLE_GAP
# Kids line: try each (font, size) in turn to stay on one line, then wrap.
# Archivo throughout (the mockup's monospace was too wide for big families and
# mixing the two looked inconsistent); a wrapped line can push a tile into a
# second slot, so it steps down (to 6.75pt at most) before wrapping.
KIDS_FONTS = (("A400", 7.5), ("A400", 7.0), ("A400", 6.75))

INDEX_TOP = 200.0
INDEX_COLS = 4
INDEX_COL_GAP = 22.0
INDEX_COL_W = (PAGE_W - 2 * MARGIN - (INDEX_COLS - 1) * INDEX_COL_GAP) / INDEX_COLS
INDEX_LETTER_H = 23.0
INDEX_ROW_H = 14.5

GEO_TOP = 200.0                 # matches INDEX_TOP's 14pt gap below the intro rule
GEO_COLS = 2
GEO_COL_GAP = 30.0
GEO_COL_W = (PAGE_W - 2 * MARGIN - (GEO_COLS - 1) * GEO_COL_GAP) / GEO_COLS
GEO_HEADER_H = 25.0             # 18pt band + 7pt clearance before the first row
GEO_ROW_H = 14.5
GEO_GROUP_GAP = 13.0

STAFF_RULE_TOP = 146.0          # rule under the "Elders & staff" title
STAFF_TOP = STAFF_RULE_TOP + 20.0
STAFF_COLS = 3
STAFF_COL_GAP = 19.0
STAFF_ROW_GAP = 18.0
STAFF_PERSON_H = 64.0
STAFF_PHOTO_W = 52.0
STAFF_PHOTO_H = 64.0
STAFF_GROUP_LABEL_H = 21.0
STAFF_GROUP_GAP = 34.0
STAFF_BREAK_BOTTOM = 100.0      # a group that would end below PAGE_H - this moves on
STAFF_CONT_TOP = 60.0           # where content resumes on a continuation page
STAFF_OFFICE_BOX_H = 60.0
STAFF_OFFICE_TOP = 704.0        # the office box is pinned here unless content runs past it


def _font_h(size: float, line_height: float) -> float:
    return size * line_height


# ── Households grid ─────────────────────────────────────────────────────

def tile_people(hh: Household) -> List[Member]:
    """The adults who get headshots and contact lines on a tile."""
    return hh.adults or hh.members


def tile_layout(hh: Household, has_household_photo: bool) -> str:
    if has_household_photo:
        return LAYOUT_FAMILY
    return LAYOUT_SINGLE if len(tile_people(hh)) == 1 else LAYOUT_COUPLE


# Vertical measurements (CSS line boxes), shared by plan and render.
NAME_H = _font_h(10.5, 1.15)
ADDR_LINE_H = _font_h(8, 1.35)
NAME_BLOCK_H = 6 + NAME_H + 3 + 2 * ADDR_LINE_H     # below the band: name, street, city
CONTACT_H = _font_h(8.5, 1.2) + 1 + _font_h(7, 1.2)   # first name + cell / email


def kids_label_w() -> float:
    """Width of the "KIDS" label plus its 5pt gap; names start after it."""
    from .almanac_theme import tracked_width
    return tracked_width("KIDS", "A500", 7, 0.08) + 5


def kids_layout(hh: Household) -> Tuple[str, float, List[str]]:
    """(font, size, lines) for the kids line: the first of KIDS_FONTS that fits
    on one line; past that, wraps between names (never mid-name)."""
    names = [m.first_name for m in hh.children if m.first_name]
    font, size = KIDS_FONTS[0]
    if not names:
        return font, size, []
    max_w = TILE_W - kids_label_w()
    one = " · ".join(names)
    for f, sz in KIDS_FONTS:
        if pdfmetrics.stringWidth(one, f, sz) <= max_w:
            return f, sz, [one]
    font, size = KIDS_FONTS[-1]
    lines, cur = [], ""
    for name in names:
        trial = f"{cur} · {name}" if cur else name
        if cur and pdfmetrics.stringWidth(trial, font, size) > max_w:
            lines.append(cur + " ·")
            cur = name
        else:
            cur = trial
    lines.append(cur)
    return font, size, lines


def kids_line_h(size: float) -> float:
    return max(_font_h(7, 1.2), _font_h(size, 1.2))


def tile_content_height(hh: Household, layout: str) -> float:
    people = tile_people(hh)
    h = BAND_H
    if layout != LAYOUT_SINGLE:          # SINGLE puts the name block beside its headshot
        h += NAME_BLOCK_H
    h += 6 + 1 + 5                       # divider, contacts margin-top
    h += len(people) * CONTACT_H + 4 * max(0, len(people) - 1)
    _, size, lines = kids_layout(hh)
    if lines:
        h += 4 + len(lines) * kids_line_h(size)
    return h


def tile_span(hh: Household, layout: str) -> int:
    return 1 if tile_content_height(hh, layout) <= TILE_H else 2


def slot_xy(row: int, col: int) -> Tuple[float, float]:
    return (MARGIN + col * (TILE_W + COLUMN_GAP), TILE_TOP + row * (TILE_H + TILE_ROW_GAP))


@dataclass
class Placement:
    hh: Household
    row: int
    col: int
    span: int                    # 1, or 2 = also takes the slot below


@dataclass
class HouseholdsPlan:
    pages: List[List[Placement]]
    page_of: Dict[str, int]                 # household_id -> 1-based index within this section
    guide_words: List[Tuple[str, str]]      # per page: (first last-name, last last-name)
    layouts: Dict[str, str] = field(default_factory=dict)   # household_id -> LAYOUT_*


def plan_households(households: List[Household], photos_dir: str = "") -> HouseholdsPlan:
    """
    Fill each page's 3 x 3 slots in reading order. A two-slot household that
    lands on the bottom row waits for the next page while the households after
    it fill this one, so no slot is left empty for it (at most a couple of
    households print one slot out of alphabetical order).
    """
    from .photos import find_family_photo
    layouts = {
        hh.household_id: tile_layout(
            hh, bool(photos_dir and find_family_photo(hh.household_id, photos_dir)))
        for hh in households
    }
    ordered = sorted(households, key=lambda h: h.sort_key)

    pages: List[List[Placement]] = []
    page: List[Placement] = []
    used = [[False] * TILE_COLS for _ in range(TILE_ROWS)]

    def try_place(hh: Household) -> bool:
        span = tile_span(hh, layouts[hh.household_id])
        for r in range(TILE_ROWS - span + 1):
            for c in range(TILE_COLS):
                if all(not used[r + k][c] for k in range(span)):
                    for k in range(span):
                        used[r + k][c] = True
                    page.append(Placement(hh, r, c, span))
                    return True
        return False

    def new_page():
        nonlocal page, used
        if page:
            pages.append(page)
        page = []
        used = [[False] * TILE_COLS for _ in range(TILE_ROWS)]

    waiting: List[Household] = []
    for hh in ordered:
        if try_place(hh):
            continue
        if tile_span(hh, layouts[hh.household_id]) > 1 and any(not u for row in used for u in row):
            waiting.append(hh)           # only the bottom row is free: let others fill it
            continue
        new_page()
        for w in waiting:
            try_place(w)
        waiting = []
        try_place(hh)
    if waiting:
        new_page()
        for w in waiting:
            try_place(w)
    new_page()

    if not pages:
        pages = [[]]

    page_of: Dict[str, int] = {}
    guide_words: List[Tuple[str, str]] = []
    for i, pg in enumerate(pages):
        for pl in pg:
            page_of[pl.hh.household_id] = i + 1
        names = sorted((pl.hh for pl in pg), key=lambda h: h.sort_key)
        if names:
            guide_words.append(((names[0].last_name[:2] or "—").capitalize(),
                                (names[-1].last_name[:2] or "—").capitalize()))
        else:
            guide_words.append(("", ""))

    return HouseholdsPlan(pages=pages, page_of=page_of, guide_words=guide_words,
                          layouts=layouts)


# ── First-name index ────────────────────────────────────────────────────

@dataclass
class IndexEntry:
    is_letter: bool
    letter: str = ""
    first: str = ""
    last: str = ""
    page: int = 0

    @property
    def height(self) -> float:
        return INDEX_LETTER_H if self.is_letter else INDEX_ROW_H


def build_index_entries(households: List[Household], hh_page: Dict[str, int],
                        section_start: int) -> List[IndexEntry]:
    people: List[Tuple[str, str, int]] = []
    for hh in households:
        pg = section_start + hh_page.get(hh.household_id, 1) - 1
        for m in hh.adults:
            if m.first_name:
                people.append((m.first_name, hh.last_name, pg))
    people.sort(key=lambda t: (t[0].lower(), t[1].lower()))

    entries: List[IndexEntry] = []
    cur_letter = ""
    for first, last, pg in people:
        L = first[0].upper()
        if L != cur_letter:
            entries.append(IndexEntry(is_letter=True, letter=L))
            cur_letter = L
        entries.append(IndexEntry(is_letter=False, first=first, last=last, page=pg))
    return entries


@dataclass
class ColumnPlan:
    pages: List[List[List[IndexEntry]]]     # pages -> columns -> entries


def plan_columns(entries: List[IndexEntry], cols: int, top: float,
                 avoid_orphan: bool = True) -> ColumnPlan:
    """Flow fixed-height entries through `cols` columns per page, top to bottom,
    left to right, breaking pages as needed. A lone header at the bottom of a
    column is pushed to the next column instead."""
    avail_h = PAGE_H - CONTENT_BOTTOM - top

    pages: List[List[List[IndexEntry]]] = []
    cur_cols: List[List[IndexEntry]] = [[] for _ in range(cols)]
    col_i = 0
    col_y = 0.0

    def next_column():
        nonlocal col_i, col_y
        col_i += 1
        col_y = 0.0

    def flush_page():
        nonlocal cur_cols, col_i, col_y
        pages.append(cur_cols)
        cur_cols = [[] for _ in range(cols)]
        col_i = 0
        col_y = 0.0

    i = 0
    while i < len(entries):
        e = entries[i]
        h = e.height
        # orphan guard: a header needs itself + at least one row to follow
        need = h
        if avoid_orphan and e.is_letter and i + 1 < len(entries):
            need = h + entries[i + 1].height

        if col_y + need > avail_h:
            if col_i < cols - 1:
                next_column()
            else:
                flush_page()
            continue

        cur_cols[col_i].append(e)
        col_y += h
        i += 1

    if any(cur_cols):
        pages.append(cur_cols)

    if not pages:
        pages = [[[] for _ in range(cols)]]
    return ColumnPlan(pages=pages)


# ── City & ZIP index ─────────────────────────────────────────────────────

@dataclass
class GeoRow:
    name: str
    addr: str


@dataclass
class GeoGroup:
    city: str
    zip: str
    rows: List[GeoRow]

    @property
    def header_height(self) -> float:
        return GEO_HEADER_H

    @property
    def height(self) -> float:
        return GEO_HEADER_H + len(self.rows) * GEO_ROW_H


def _load_zip_centroids() -> Dict[str, Tuple[float, float]]:
    """{zip: (lat, lng)} from the bundled centroid CSV, or {} if missing."""
    if not os.path.exists(ZIP_CENTROIDS_PATH):
        return {}
    out: Dict[str, Tuple[float, float]] = {}
    with open(ZIP_CENTROIDS_PATH, newline="") as f:
        for row in csv.DictReader(f):
            try:
                out[row["zip"].strip().zfill(5)] = (float(row["lat"]), float(row["lng"]))
            except (KeyError, ValueError):
                continue
    return out


def _order_cities_geographically(by_city: Dict[str, List["GeoGroup"]],
                                 zip_coords: Dict[str, Tuple[float, float]]) -> List[str]:
    """Order city names so nearby cities land next to each other, instead of
    alphabetically. Each city's position is the mean of its ZIPs' centroids;
    cities are then visited by a greedy nearest-neighbor tour starting from
    the city with the most households (typically the church's home city) —
    reads like a natural drive through the area rather than a dictionary.
    Cities with no matching ZIP centroid fall back to the alphabetical end.
    """
    real_cities = [c for c in by_city if c != NO_ADDRESS_LABEL]

    city_coord: Dict[str, Tuple[float, float]] = {}
    for city in real_cities:
        coords = [zip_coords[g.zip.zfill(5)] for g in by_city[city]
                 if g.zip and g.zip.zfill(5) in zip_coords]
        if coords:
            city_coord[city] = (sum(c[0] for c in coords) / len(coords),
                               sum(c[1] for c in coords) / len(coords))

    known = [c for c in real_cities if c in city_coord]
    unknown = sorted(c for c in real_cities if c not in city_coord)

    ordered: List[str] = []
    if known:
        remaining = set(known)
        start = max(remaining, key=lambda c: sum(len(g.rows) for g in by_city[c]))
        ordered.append(start)
        remaining.discard(start)
        cur = start
        while remaining:
            clat, clon = city_coord[cur]
            nxt = min(remaining, key=lambda c: (city_coord[c][0] - clat) ** 2
                                              + (city_coord[c][1] - clon) ** 2)
            ordered.append(nxt)
            remaining.discard(nxt)
            cur = nxt

    return ordered + unknown


def build_geo_groups(households: List[Household]) -> List[GeoGroup]:
    buckets: Dict[Tuple[str, str], List[Household]] = {}
    for hh in households:
        # Opted-out households stay off this index entirely: even the city
        # heading would say roughly where they live.
        if hh.address_hidden:
            continue
        city = (hh.city or "").strip().title() or NO_ADDRESS_LABEL
        zip_c = (hh.zip_code or "").strip()
        buckets.setdefault((city, zip_c), []).append(hh)

    by_city: Dict[str, List[GeoGroup]] = {}
    for (city, zip_c), hhs in buckets.items():
        hhs = sorted(hhs, key=lambda h: h.sort_key)
        rows = []
        for hh in hhs:
            adults = hh.adults
            firsts = " & ".join(m.first_name for m in adults[:2])
            display = f"{hh.last_name}, {firsts}" if firsts and hh.last_name else (hh.last_name or firsts or "—")
            rows.append(GeoRow(name=display, addr=hh.address or "—"))
        by_city.setdefault(city, []).append(GeoGroup(city=city, zip=zip_c, rows=rows))

    for city, gs in by_city.items():
        gs.sort(key=lambda g: g.zip)

    zip_coords = _load_zip_centroids()
    city_order = _order_cities_geographically(
        {c: gs for c, gs in by_city.items() if c != NO_ADDRESS_LABEL}, zip_coords)

    groups: List[GeoGroup] = []
    for city in city_order:
        groups.extend(by_city[city])
    if NO_ADDRESS_LABEL in by_city:
        groups.extend(by_city[NO_ADDRESS_LABEL])
    return groups


@dataclass
class GeoColumnPlan:
    pages: List[List[List[Tuple[GeoGroup, List[GeoRow]]]]]  # pages -> columns -> [(group, its rows on this chunk)]


def plan_geo(groups: List[GeoGroup]) -> GeoColumnPlan:
    avail_h = PAGE_H - CONTENT_BOTTOM - GEO_TOP
    pages: List[List[List[Tuple[GeoGroup, List[GeoRow]]]]] = []
    cur_cols: List[List[Tuple[GeoGroup, List[GeoRow]]]] = [[] for _ in range(GEO_COLS)]
    col_i = 0
    col_y = 0.0

    def next_column():
        nonlocal col_i, col_y
        col_i += 1
        col_y = 0.0

    def flush_page():
        nonlocal cur_cols, col_i, col_y
        pages.append(cur_cols)
        cur_cols = [[] for _ in range(GEO_COLS)]
        col_i = 0
        col_y = 0.0

    def advance():
        nonlocal col_i, col_y
        if col_i < GEO_COLS - 1:
            next_column()
        else:
            flush_page()

    for g in groups:
        remaining = list(g.rows)
        first_chunk = True
        while remaining:
            gap = GEO_GROUP_GAP if (col_y > 0) else 0.0
            header_h = GEO_HEADER_H if first_chunk else GEO_HEADER_H
            # how many rows fit in current column
            budget = avail_h - col_y - gap - header_h
            if budget < GEO_ROW_H:
                advance()
                continue
            n = min(len(remaining), int(budget // GEO_ROW_H))
            if n <= 0:
                advance()
                continue
            chunk, remaining = remaining[:n], remaining[n:]
            col_y += gap + header_h + n * GEO_ROW_H
            cur_cols[col_i].append((g, chunk))
            first_chunk = False

    if any(any(col) for col in cur_cols):
        pages.append(cur_cols)
    if not pages:
        pages = [[[] for _ in range(GEO_COLS)]]
    return GeoColumnPlan(pages=pages)


# ── Staff & elders ───────────────────────────────────────────────────────

@dataclass
class StaffPerson:
    name: str
    role: str
    cell: str
    email: str
    member_id: str = ""      # used to find the headshot; "" = no photo
    photo: str = ""          # explicit path, for people not in the member CSV


@dataclass
class StaffGroup:
    label: str
    note: str
    people: List[StaffPerson]


# Section order on the page. Elders lead, staff follow; pastors have no section
# of their own and list under staff with their own title.
SERVING_SECTIONS = [("elder", "Elders"), ("staff", "Staff")]

# serving_order is 1-based and optional. Unset (0) means "no preference", which
# sorts *after* everyone who asked for a position, then alphabetically.
_NO_ORDER = 10 ** 6


def _order_key(order: int) -> int:
    return order if order > 0 else _NO_ORDER


def staff_groups_from_members(households, cfg: dict) -> List[StaffGroup]:
    """
    Build the elders & staff groups from members tagged in the CSV.

    Contact details come from the member row, so there is exactly one source of
    truth and nothing to keep in sync by hand. `staff_elders.extra_people` in
    settings.yaml covers anyone serving who is not in the member data.

    Falls back to the legacy `staff_elders.groups` block when nothing is tagged,
    so an untagged CSV still renders the page it rendered before.
    """
    se = cfg.get("staff_elders") or {}

    # Members who opted out of the directory are already filtered out upstream in
    # parser.parse(), which warns when it drops someone who was serving.
    by_group: dict = {key: [] for key, _ in SERVING_SECTIONS}
    for hh in households:
        for m in hh.members:
            if not m.active:
                continue
            # A pastor who is also an elder appears in both sections.
            for group in m.serving_groups:
                if group not in by_group:
                    continue
                by_group[group].append(
                    (_order_key(m.serving_order), m.last_name.lower(), m.first_name.lower(),
                     StaffPerson(name=m.full_name, role=m.serving_label(group),
                                 cell=m.cell, email=m.email,
                                 member_id=m.member_id if m.show_photo else ""))
                )

    # Anyone serving who is not in the member CSV.
    for extra in (se.get("extra_people") or []):
        key = str(extra.get("group", "")).strip().lower()
        if key in by_group:
            by_group[key].append(
                (_order_key(int(extra.get("order", 0) or 0)),
                 str(extra.get("name", "")).split()[-1:][0].lower() if extra.get("name") else "",
                 "",
                 StaffPerson(name=extra.get("name", ""), role=extra.get("role", ""),
                             cell=extra.get("cell", ""), email=extra.get("email", ""),
                             photo=str(extra.get("photo", "") or "")))
            )

    total = sum(len(v) for v in by_group.values())
    if total == 0:
        legacy = staff_groups_from_cfg(cfg)
        if not legacy:
            print("  ⚠️   No one is tagged serving_group=elder/staff in the CSV — "
                  "the elders & staff page will be blank")
        return legacy

    notes = se.get("notes") or {}
    groups = []
    for key, label in SERVING_SECTIONS:
        people = [sp for _, _, _, sp in sorted(by_group[key], key=lambda t: t[:3])]
        if people:
            groups.append(StaffGroup(label=label, note=str(notes.get(key, "")), people=people))
    return groups


def staff_groups_from_cfg(cfg: dict) -> List[StaffGroup]:
    raw = (cfg.get("staff_elders") or {}).get("groups") or []
    groups = []
    for g in raw:
        people = [StaffPerson(name=p.get("name", ""), role=p.get("role", ""),
                              cell=p.get("cell", ""), email=p.get("email", ""))
                 for p in (g.get("people") or [])]
        groups.append(StaffGroup(label=g.get("label", ""), note=g.get("note", ""), people=people))
    return groups


def office_box_needs_new_page(cy: float) -> bool:
    """`cy` is just past the last group, trailing STAFF_GROUP_GAP included. The
    box is pinned at STAFF_OFFICE_TOP, so it only moves to a fresh page when the
    last row of people actually runs into it (10pt clearance)."""
    return cy - STAFF_GROUP_GAP + 10 > STAFF_OFFICE_TOP


def staff_pages_needed(groups: List[StaffGroup]) -> int:
    """
    Pages the elders & staff section will take. This must break pages by the
    same rules as almanac_render.draw_staff_pages, or the households section
    starts on the wrong page (and an empty continuation page gets inserted).
    """
    limit = PAGE_H - STAFF_BREAK_BOTTOM
    cy, pages = STAFF_TOP, 1
    for g in groups:
        rows = (len(g.people) + STAFF_COLS - 1) // STAFF_COLS
        gh = STAFF_GROUP_LABEL_H + rows * (STAFF_PERSON_H + STAFF_ROW_GAP)
        if cy + gh > limit and cy > STAFF_TOP:
            pages += 1
            cy = STAFF_CONT_TOP
        cy += gh + STAFF_GROUP_GAP
    if office_box_needs_new_page(cy):
        pages += 1
    return pages