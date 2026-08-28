#!/usr/bin/env python3
"""
build_directory.py — Member Directory PDF Builder
Usage:
    python3 build_directory.py                        # uses settings.yaml
    python3 build_directory.py --data data/my.csv     # explicit file
    python3 build_directory.py --download-zip-db      # one-time geo setup
    python3 build_directory.py --open                 # open PDF when done
"""
import os
import sys
import argparse
import subprocess
from datetime import date

import yaml

from src.parser import find_data_file, parse
from src.geo import assign_zones, download_zip_db
from src.renderer import render

BASE = os.path.dirname(os.path.abspath(__file__))
SETTINGS_FILE = os.path.join(BASE, "settings.yaml")


def load_settings() -> dict:
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE) as f:
            return yaml.safe_load(f) or {}
    return {}


def build_output_path(cfg: dict) -> str:
    out_dir = os.path.join(BASE, cfg.get("output_dir", "output"))
    os.makedirs(out_dir, exist_ok=True)

    template = cfg.get("output_filename", "directory_{year}_{date}.pdf")
    today    = date.today()
    filename = template.format(
        year=cfg.get("directory_year", str(today.year)),
        date=today.strftime("%Y-%m-%d"),
    )
    return os.path.join(out_dir, filename)


def main():
    parser = argparse.ArgumentParser(description="Member Directory PDF Builder")
    parser.add_argument("--data",   help="Path to CSV or Excel data file")
    parser.add_argument("--output", help="Output PDF path (overrides settings.yaml)")
    parser.add_argument("--photos", help="Photos directory (overrides settings.yaml)")
    parser.add_argument("--open",   action="store_true", help="Open the PDF when done (macOS)")
    parser.add_argument("--booklet", action="store_true", help="Generate a B&W Half-Letter booklet")
    parser.add_argument("--download-zip-db", action="store_true", help="Download the ZIP centroid database")
    args = parser.parse_args()

    # ── One-time setup commands ───────────────────────────────────────────────
    if args.download_zip_db:
        download_zip_db()
        sys.exit(0)

    # ── Load config ───────────────────────────────────────────────────────────
    cfg = load_settings()
    print(f"\n📖  Directory Builder")
    print(f"    Org: {cfg.get('org_name', '(set org_name in settings.yaml)')}")
    print(f"    Year: {cfg.get('directory_year', date.today().year)}\n")

    # ── Find data file ────────────────────────────────────────────────────────
    data_dir = os.path.join(BASE, cfg.get("data_dir", "data"))
    if args.data:
        data_file = args.data
        print(f"  📂  Using data file: {data_file}")
    else:
        data_file = find_data_file(
            data_dir,
            mode=cfg.get("data_mode", "auto"),
            fixed_name=cfg.get("data_file", "members.csv"),
        )

    # ── Parse ─────────────────────────────────────────────────────────────────
    households = parse(data_file, cfg)

    if not households:
        print("  ❌  No households found. Check your data file.")
        sys.exit(1)

    # ── Geographic Grouping ───────────────────────────────────────────────────
    for hh in households:
        city = hh.city.strip().title() if hh.city else "Unknown City"
        zip_c = hh.zip_code.strip() if hh.zip_code else ""
        hh.zone = f"{city} ({zip_c})" if zip_c else city
    
    print(f"  🗺️   Organized into {len(set(h.zone for h in households))} City/ZIP groups")

    # ── Render PDF ────────────────────────────────────────────────────────────
    photos_dir = args.photos or os.path.join(BASE, cfg.get("photos_dir", "photos"))
    output_path = args.output or build_output_path(cfg)
    
    # Add _booklet suffix if needed
    if args.booklet and not args.output:
        output_path = output_path.replace(".pdf", "_booklet.pdf")

    render(households, photos_dir, output_path, cfg, booklet_mode=args.booklet)

    print(f"\n✨  Done!  →  {output_path}\n")

    if args.open:
        subprocess.run(["open", output_path])


if __name__ == "__main__":
    main()
