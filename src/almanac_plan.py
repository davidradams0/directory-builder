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
TILE_PHOTO_H = 86.0
TILE_COLS = 3
TILE_W = (PAGE_W - 2 * MARGIN - (TILE_COLS - 1) * COLUMN_GAP) / TILE_COLS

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

STAFF_TOP = 206.0
STAFF_COLS = 3
STAFF_COL_GAP = 19.0
STAFF_ROW_GAP = 18.0
STAFF_PERSON_H = 64.0
STAFF_PHOTO_W = 52.0
STAFF_PHOTO_H = 64.0
STAFF_GROUP_LABEL_H = 21.0
STAFF_GROUP_GAP = 34.0


def _font_h(size: float, line_height: float) -> float:
    return size * line_height


# ── Households grid ─────────────────────────────────────────────────────

def tile_height(hh: Household) -> float:
    h = TILE_PHOTO_H
    h += 6 + _font_h(10.5, 1.15)          # name (margin-top 6)
    h += 3 + _font_h(8, 1.35)               # address (margin-top 3)
    h += _font_h(8, 1.35)                    # city / state / zip
    h += 6 + 1                                # divider (margin-top 6, height 1)
    h += 5                                     # people container margin-top
    people = hh.adults or hh.members
    for i, _ in enumerate(people):
        if i:
            h += 4
        h += _font_h(8.5, 1.2) + 1 + _font_h(7, 1.2)
    if hh.children:
        h += 4 + max(_font_h(7, 1.2), _font_h(7.5, 1.2))
    return h


@dataclass
class HouseholdsPlan:
    pages: List[List[List[Household]]]     # pages -> rows -> up to 3 households
    page_of: Dict[str, int]                 # household_id -> 1-based index within this section
    guide_words: List[Tuple[str, str]]      # per page: (first last-name, last last-name)


def plan_households(households: List[Household]) -> HouseholdsPlan:
    ordered = sorted(households, key=lambda h: h.sort_key)
    pages: List[List[List[Household]]] = []
    page_of: Dict[str, int] = {}
    guide_words: List[Tuple[str, str]] = []

    page_rows: List[List[Household]] = []
    cy = TILE_TOP

    def flush_page():
        nonlocal page_rows, cy
        if page_rows:
            pages.append(page_rows)
            firsts = page_rows[0][0].last_name[:2] or "—"
            lasts = page_rows[-1][-1].last_name[:2] or "—"
            guide_words.append((firsts.capitalize(), lasts.capitalize()))
        page_rows = []
        cy = TILE_TOP

    i = 0
    while i < len(ordered):
        row = ordered[i:i + TILE_COLS]
        row_h = max(tile_height(h) for h in row)
        if cy + row_h > PAGE_H - CONTENT_BOTTOM and page_rows:
            flush_page()
        page_rows.append(row)
        for hh in row:
            page_of[hh.household_id] = len(pages) + 1
        cy += row_h + ROW_GAP
        i += TILE_COLS
    flush_page()

    if not pages:
        pages = [[]]
        guide_words = [("", "")]

    return HouseholdsPlan(pages=pages, page_of=page_of, guide_words=guide_words)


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
        for m in hh.members:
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
            if m.serving_group not in by_group or not m.active:
                continue
            by_group[m.serving_group].append(
                (_order_key(m.serving_order), m.last_name.lower(), m.first_name.lower(),
                 StaffPerson(name=m.full_name, role=m.serving_label,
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


def staff_pages_needed(groups: List[StaffGroup]) -> int:
    avail_h = PAGE_H - CONTENT_BOTTOM - 100 - STAFF_TOP  # leave room for office box on last page
    y = 0.0
    pages = 1
    for g in groups:
        rows = (len(g.people) + STAFF_COLS - 1) // STAFF_COLS
        gh = STAFF_GROUP_LABEL_H + rows * (STAFF_PERSON_H + STAFF_ROW_GAP)
        if y + gh > avail_h and y > 0:
            pages += 1
            y = 0.0
        y += gh + STAFF_GROUP_GAP
    return pages
