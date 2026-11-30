"""
parser.py — Reads CSV or Excel, validates columns, returns List[Household]
"""
from __future__ import annotations
import os
import glob
from typing import List, Dict, Optional

import pandas as pd

from .models import Member, Household


# ── Column name aliases ────────────────────────────────────────────────────────
# Maps common variations to canonical names
ALIASES: Dict[str, str] = {
    # household_id
    "household_id": "household_id", "hhid": "household_id", "hh_id": "household_id",
    "family_id": "household_id",
    # serving on the elders & staff page
    "serving_group": "serving_group", "serving": "serving_group",
    "staff_elder": "serving_group", "elder_staff": "serving_group",
    "serving_title": "serving_title", "serving_role": "serving_title",
    "title": "serving_title", "position": "serving_title",
    "serving_order": "serving_order",
    # member_id
    "member_id": "member_id", "id": "member_id", "member id": "member_id",
    # name
    "first_name": "first_name", "first": "first_name", "firstname": "first_name",
    "last_name": "last_name", "last": "last_name", "lastname": "last_name",
    "surname": "last_name",
    # role
    "role": "role", "type": "role", "member_type": "role",
    # contact
    "cell": "cell", "cell_phone": "cell", "mobile": "cell", "phone": "cell",
    "email": "email", "email_address": "email",
    # address
    "address": "address", "street": "address", "street_address": "address",
    "city": "city", "state": "state", "zip": "zip_code", "zip_code": "zip_code",
    "postal_code": "zip_code",
    # flags
    "active": "active", "is_active": "active",
    "is_child": "is_child", "child": "is_child",
    "show_photo": "show_photo", "include_photo": "show_photo",
    "include_in_directory": "include_in_directory", "include": "include_in_directory",
    "show_address": "show_address", "include_address": "show_address",
    # optional
    "birthdate": "birthdate", "dob": "birthdate", "birthday": "birthdate",
    "gender": "gender", "sex": "gender",
}

REQUIRED = {"household_id", "member_id", "first_name", "last_name", "role"}


def _normalize_col(name: str) -> str:
    return ALIASES.get(name.strip().lower().replace(" ", "_"), name.strip().lower())


def _to_bool(val, default: bool = True) -> bool:
    if pd.isna(val):
        return default
    if isinstance(val, bool):
        return val
    return str(val).strip().lower() in ("true", "yes", "1", "y")


def find_data_file(data_dir: str, mode: str = "auto", fixed_name: str = "members.csv") -> str:
    """Locate the CSV/Excel data file."""
    if mode == "fixed":
        path = os.path.join(data_dir, fixed_name)
        if not os.path.exists(path):
            raise FileNotFoundError(f"Data file not found: {path}")
        return path

    # auto: pick newest CSV or Excel in data_dir
    patterns = [
        os.path.join(data_dir, "*.csv"),
        os.path.join(data_dir, "*.xlsx"),
        os.path.join(data_dir, "*.xls"),
    ]
    candidates = []
    for pat in patterns:
        candidates.extend(glob.glob(pat))

    if not candidates:
        raise FileNotFoundError(
            f"No CSV or Excel files found in '{data_dir}/'. "
            "Drop your members file there and try again."
        )

    newest = max(candidates, key=os.path.getmtime)
    print(f"  📂  Using data file: {newest}")
    return newest


def load_data(filepath: str) -> pd.DataFrame:
    """Load CSV or Excel into a DataFrame and normalize column names."""
    ext = os.path.splitext(filepath)[1].lower()
    if ext in (".xlsx", ".xls"):
        df = pd.read_excel(filepath, dtype=str)
    else:
        df = pd.read_csv(filepath, dtype=str)

    # Normalize column names
    df.columns = [_normalize_col(c) for c in df.columns]

    # Check required columns
    missing = REQUIRED - set(df.columns)
    if missing:
        raise ValueError(
            f"Missing required columns: {missing}\n"
            f"Found columns: {list(df.columns)}"
        )

    return df


# Accepted spellings for the serving_group column, normalised to elder/staff.
_SERVING_ALIASES = {
    "elder": "elder", "elders": "elder", "e": "elder",
    "staff": "staff", "s": "staff",
    # pastors have no section of their own — they list under staff with a title
    "pastor": "staff", "pastors": "staff",
}


def _s(val, default: str = "") -> str:
    """String cell -> stripped str. pandas turns blank cells into NaN, which
    str() would render as the literal 'nan'."""
    if val is None or (isinstance(val, float) and pd.isna(val)):
        return default
    out = str(val).strip()
    return default if out.lower() == "nan" else out


def _serving_groups(val) -> List[str]:
    """
    Normalise a serving_group cell to a list drawn from ['elder', 'staff'].

    Someone in both groups lists both, separated by a comma, semicolon, slash,
    '&' or 'and': "elder, staff". Unknown words are warned about and ignored.
    """
    text = _s(val).lower()
    if not text:
        return []
    for sep in (";", "/", "&", "+", " and "):
        text = text.replace(sep, ",")
    groups: List[str] = []
    for word in (w.strip() for w in text.split(",")):
        if not word:
            continue
        g = _SERVING_ALIASES.get(word)
        if g is None:
            print(f"  ⚠️   Unknown serving_group '{word}' — expected elder or staff; ignored")
        elif g not in groups:
            groups.append(g)
    # Section order on the page, regardless of how the cell was typed.
    return [g for g in ("elder", "staff") if g in groups]


_GENDER_ALIASES = {"m": "M", "male": "M", "man": "M", "f": "F", "female": "F", "woman": "F"}


def _gender(val) -> str:
    return _GENDER_ALIASES.get(_s(val).lower(), "")


def _to_int(val, default: int = 0) -> int:
    try:
        if val is None or (isinstance(val, float) and pd.isna(val)) or str(val).strip() == "":
            return default
        return int(float(val))
    except (TypeError, ValueError):
        return default


def _build_member(row: pd.Series, cfg: dict) -> Member:
    is_child = _to_bool(row.get("is_child"), default=False)
    show_photo_default = (not is_child) or cfg.get("show_children_photos", False)

    return Member(
        member_id=_s(row.get("member_id")),
        first_name=_s(row.get("first_name")),
        last_name=_s(row.get("last_name")),
        role=_s(row.get("role"), "Adult").title(),
        cell=_s(row.get("cell")),
        email=_s(row.get("email")),
        birthdate=_s(row.get("birthdate")),
        is_child=is_child,
        gender=_gender(row.get("gender")),
        show_photo=_to_bool(row.get("show_photo"), default=show_photo_default),
        active=_to_bool(row.get("active"), default=True),
        include_in_directory=_to_bool(row.get("include_in_directory"), default=True),
        serving_groups=_serving_groups(row.get("serving_group")),
        serving_title=_s(row.get("serving_title")),
        serving_order=_to_int(row.get("serving_order"), default=0),
    )


def _build_household(hh_id: str, rows: pd.DataFrame, cfg: dict) -> Household:
    first = rows.iloc[0]
    # Address opt-out is per household: FALSE on any member's row hides it.
    # The fields are blanked here, so the address cannot leak onto any page.
    hidden = any(not _to_bool(v, default=True) for v in rows.get("show_address", []))
    hh = Household(
        household_id=hh_id,
        address="" if hidden else _s(first.get("address")),
        city="" if hidden else _s(first.get("city")),
        state="" if hidden else _s(first.get("state")),
        zip_code="" if hidden else _s(first.get("zip_code")),
        address_hidden=hidden,
    )
    for _, row in rows.iterrows():
        member = _build_member(row, cfg)
        if member.active and member.include_in_directory:
            hh.members.append(member)
    return hh


def _who(r) -> str:
    name = f"{_s(r.get('first_name'))} {_s(r.get('last_name'))}".strip() or "(no name)"
    hh = _s(r.get("household_id"))
    return f"{name} ({hh})" if hh else name


def validate(df: pd.DataFrame) -> List[str]:
    """
    Data problems worth fixing in the spreadsheet, as printable lines. Run on
    the rows that will print (after the active / include filters), except the
    duplicate-ID check, which the caller runs on every row.
    """
    issues: List[str] = []
    for _, r in df.iterrows():
        if not _s(r.get("household_id")):
            issues.append(f"{_who(r)}: no household_id — left out of the directory")
        if not _s(r.get("member_id")):
            issues.append(f"{_who(r)}: no member_id — their photo can't be matched")
        if not _s(r.get("first_name")) and not _s(r.get("last_name")):
            issues.append(f"member_id {_s(r.get('member_id')) or '?'}: no name")
        if "is_child" in df.columns and not _s(r.get("is_child")):
            issues.append(f"{_who(r)}: is_child is blank — treated as an adult")
        g = _s(r.get("gender"))
        if g and not _gender(g):
            issues.append(f"{_who(r)}: gender '{g}' not recognised — use M or F")

    # Without a gender, a couple's names print in spreadsheet order, which may
    # not put the man first.
    if "gender" in df.columns and "household_id" in df.columns:
        adults = df[~df.get("is_child", pd.Series(index=df.index, dtype=object))
                    .apply(lambda v: _to_bool(v, default=False))]
        for hh_id, rows in adults.groupby(adults["household_id"].apply(_s), sort=False):
            if hh_id and len(rows) > 1 and not any(_gender(g) == "M" for g in rows["gender"]):
                names = " & ".join(_s(r.get("first_name")) for _, r in rows.iterrows())
                issues.append(f"{names} ({hh_id}): no adult marked gender M — "
                              "names print in spreadsheet order")
    elif "household_id" in df.columns:
        issues.append("no gender column — couples print in spreadsheet order. Add a "
                      "gender column (M/F) so the man's name comes first")
    return issues


def duplicate_ids(df: pd.DataFrame) -> List[str]:
    ids = df["member_id"].apply(_s)
    dup = df[(ids != "") & ids.duplicated(keep=False)]
    out = []
    for mid, rows in dup.groupby(dup["member_id"].apply(_s), sort=False):
        names = ", ".join(_who(r) for _, r in rows.iterrows())
        out.append(f"member_id {mid} is used more than once: {names}")
    return out


def unused_ids(df: pd.DataFrame) -> str:
    """
    Numeric member IDs between the lowest and highest in use that no row holds,
    as compact ranges ("12, 40–42"). Run on every row, so an inactive member's
    ID still counts as taken. Non-numeric IDs are ignored.
    """
    used = set()
    for v in df["member_id"].apply(_s):
        try:
            f = float(v)
        except ValueError:
            continue
        if f.is_integer():
            used.add(int(f))
    if len(used) < 2:
        return ""
    lo, hi = min(used), max(used)
    gaps = [n for n in range(lo, hi + 1) if n not in used]
    if not gaps:
        return f"none — every member ID from {lo} to {hi} is taken"
    ranges, start = [], gaps[0]
    for prev, cur in zip(gaps, gaps[1:] + [None]):
        if cur != prev + 1:
            ranges.append(str(start) if start == prev else f"{start}–{prev}")
            start = cur
    return f"{len(gaps)} free between {lo} and {hi}: " + ", ".join(ranges)


def print_issues(issues: List[str]) -> None:
    if not issues:
        return
    print(f"  ⚠️   {len(issues)} data issue(s) to fix in the spreadsheet:")
    for line in issues:
        print(f"        • {line}")


def parse(filepath: str, cfg: dict) -> List[Household]:
    """Full parse pipeline: file → validated DataFrame → List[Household]."""
    print(f"  📋  Parsing data file...")
    df = load_data(filepath)
    issues = duplicate_ids(df)     # IDs must be unique across every row, printed or not
    free = unused_ids(df)
    if free:
        print(f"  🔢  Unused member IDs: {free}")

    # Filter inactive / excluded rows early
    if "active" in df.columns:
        df = df[df["active"].apply(lambda v: _to_bool(v, True))]
    if "include_in_directory" in df.columns:
        keep = df["include_in_directory"].apply(lambda v: _to_bool(v, True))
        # An elder or staff member who opted out of the directory would otherwise
        # disappear from the leadership page with no explanation. Respect the
        # opt-out, but never silently.
        if "serving_group" in df.columns:
            dropped = df[~keep & df["serving_group"].apply(lambda v: bool(_s(v)))]
            for _, r in dropped.iterrows():
                print(f"  ⚠️   {r.get('first_name','?')} {r.get('last_name','?')} is tagged "
                      f"serving_group={_s(r.get('serving_group'))} but has "
                      f"include_in_directory=FALSE — omitted from the elders & staff page")
        df = df[keep]

    print_issues(issues + validate(df))

    households: List[Household] = []
    for hh_id, group in df.groupby("household_id", sort=False):
        hh = _build_household(str(hh_id), group, cfg)
        if hh.members:
            households.append(hh)

    print(f"  ✅  Loaded {len(households)} households, "
          f"{sum(len(h.adults) for h in households)} members "
          f"(+ {sum(len(h.children) for h in households)} kids)")
    return households
