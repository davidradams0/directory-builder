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
    # optional
    "birthdate": "birthdate", "dob": "birthdate", "birthday": "birthdate",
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


def _build_member(row: pd.Series, cfg: dict) -> Member:
    is_child = _to_bool(row.get("is_child"), default=False)
    show_photo_default = (not is_child) or cfg.get("show_children_photos", False)

    return Member(
        member_id=str(row.get("member_id", "")).strip(),
        first_name=str(row.get("first_name", "")).strip(),
        last_name=str(row.get("last_name", "")).strip(),
        role=str(row.get("role", "Adult")).strip().title(),
        cell=str(row.get("cell", "")).strip() if not pd.isna(row.get("cell", "")) else "",
        email=str(row.get("email", "")).strip() if not pd.isna(row.get("email", "")) else "",
        birthdate=str(row.get("birthdate", "")).strip() if not pd.isna(row.get("birthdate", "")) else "",
        is_child=is_child,
        show_photo=_to_bool(row.get("show_photo"), default=show_photo_default),
        active=_to_bool(row.get("active"), default=True),
        include_in_directory=_to_bool(row.get("include_in_directory"), default=True),
    )


def _build_household(hh_id: str, rows: pd.DataFrame, cfg: dict) -> Household:
    first = rows.iloc[0]
    hh = Household(
        household_id=hh_id,
        address=str(first.get("address", "")).strip() if not pd.isna(first.get("address", "")) else "",
        city=str(first.get("city", "")).strip() if not pd.isna(first.get("city", "")) else "",
        state=str(first.get("state", "")).strip() if not pd.isna(first.get("state", "")) else "",
        zip_code=str(first.get("zip_code", "")).strip() if not pd.isna(first.get("zip_code", "")) else "",
    )
    for _, row in rows.iterrows():
        member = _build_member(row, cfg)
        if member.active and member.include_in_directory:
            hh.members.append(member)
    return hh


def parse(filepath: str, cfg: dict) -> List[Household]:
    """Full parse pipeline: file → validated DataFrame → List[Household]."""
    print(f"  📋  Parsing data file...")
    df = load_data(filepath)

    # Filter inactive / excluded rows early
    if "active" in df.columns:
        df = df[df["active"].apply(lambda v: _to_bool(v, True))]
    if "include_in_directory" in df.columns:
        df = df[df["include_in_directory"].apply(lambda v: _to_bool(v, True))]

    households: List[Household] = []
    for hh_id, group in df.groupby("household_id", sort=False):
        hh = _build_household(str(hh_id), group, cfg)
        if hh.members:
            households.append(hh)

    print(f"  ✅  Loaded {len(households)} households, "
          f"{sum(len(h.members) for h in households)} members")
    return households
