"""
geo.py — ZIP code centroid lookup + k-means geographic zone clustering
Runs fully offline using a bundled ZIP centroid database.
"""
from __future__ import annotations
import os
import math
from typing import List, Dict, Tuple, Optional

import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from .models import Household

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ZIP_DB = os.path.join(BASE, "assets", "zip_centroids.csv")

# Cardinal direction labels by cluster centroid bearing from group center
CARDINAL_LABELS = ["North", "Northeast", "East", "Southeast",
                   "South", "Southwest", "West", "Northwest", "Central"]


def _load_zip_db() -> Dict[str, Tuple[float, float]]:
    """Load the bundled ZIP centroid database → {zip: (lat, lon)}"""
    if not os.path.exists(ZIP_DB):
        raise FileNotFoundError(
            f"ZIP centroid database not found at {ZIP_DB}.\n"
            "Run: python3 build_directory.py --download-zip-db"
        )
    df = pd.read_csv(ZIP_DB, dtype={"zip": str})
    # Normalize ZIP to 5 digits zero-padded
    df["zip"] = df["zip"].str.zfill(5)
    return dict(zip(df["zip"], zip(df["lat"], df["lng"])))


def _bearing_label(center_lat: float, center_lon: float,
                   cluster_lat: float, cluster_lon: float) -> str:
    """Return a cardinal direction label for a cluster relative to the overall center."""
    dlat = cluster_lat - center_lat
    dlon = cluster_lon - center_lon
    dist = math.sqrt(dlat**2 + dlon**2)

    # If cluster is very close to center, call it Central
    if dist < 0.05:
        return "Central"

    angle = math.degrees(math.atan2(dlon, dlat)) % 360
    sectors = [
        (22.5, "North"), (67.5, "Northeast"), (112.5, "East"),
        (157.5, "Southeast"), (202.5, "South"), (247.5, "Southwest"),
        (292.5, "West"), (337.5, "Northwest"), (360.0, "North"),
    ]
    for threshold, label in sectors:
        if angle <= threshold:
            return label
    return "North"


def assign_zones(households: List[Household], n_zones: int = 4,
                 label_style: str = "cardinal") -> List[Household]:
    """
    Assign geographic zones to households using k-means on ZIP centroids.
    Mutates and returns the household list.
    """
    print(f"  🗺️   Running geographic clustering ({n_zones} zones)...")

    try:
        zip_db = _load_zip_db()
    except FileNotFoundError as e:
        print(f"  ⚠️   {e}")
        print("  ⚠️   Skipping geo clustering — all households assigned to 'Unassigned'")
        for hh in households:
            hh.zone = "Unassigned"
        return households

    # Build coordinate list
    coords = []
    indexed = []
    for hh in households:
        z = hh.zip_code.zfill(5) if hh.zip_code else ""
        if z in zip_db:
            lat, lon = zip_db[z]
            coords.append([lat, lon])
            indexed.append(hh)
        else:
            hh.zone = "Other"

    if len(indexed) < n_zones:
        # Not enough data points to cluster — fall back to city grouping
        print("  ⚠️   Too few geo-coded households for clustering — grouping by city")
        for hh in indexed:
            hh.zone = hh.city or "Unknown"
        return households

    # K-means clustering
    X = StandardScaler().fit_transform(coords)
    km = KMeans(n_clusters=min(n_zones, len(indexed)), random_state=42, n_init=10)
    labels = km.fit_predict(X)

    # Compute overall center of membership
    center_lat = sum(c[0] for c in coords) / len(coords)
    center_lon = sum(c[1] for c in coords) / len(coords)

    # Build zone name for each cluster
    cluster_centers_raw = km.cluster_centers_
    scaler = StandardScaler().fit(coords)
    cluster_centers_geo = scaler.inverse_transform(cluster_centers_raw)

    zone_names: Dict[int, str] = {}
    used_labels = set()
    for cluster_id, (clat, clon) in enumerate(cluster_centers_geo):
        if label_style == "cardinal":
            label = _bearing_label(center_lat, center_lon, clat, clon)
            # Avoid duplicate labels
            if label in used_labels:
                label = f"{label} {cluster_id + 1}"
            used_labels.add(label)
            zone_names[cluster_id] = label
        else:
            zone_names[cluster_id] = f"Zone {cluster_id + 1}"

    # Assign zones
    for hh, cluster_id in zip(indexed, labels):
        hh.zone = zone_names[int(cluster_id)]

    zone_counts = {}
    for hh in indexed:
        zone_counts[hh.zone] = zone_counts.get(hh.zone, 0) + 1
    for zone, count in sorted(zone_counts.items()):
        print(f"       {zone}: {count} household(s)")

    return households


def download_zip_db() -> None:
    """Download the free SimpleMaps ZIP centroid database and save locally."""
    import urllib.request
    import zipfile
    import io

    url = "https://simplemaps.com/static/data/us-zips/1.90/basic/simplemaps_uszips_basicv1.90.zip"
    print(f"  ⬇️   Downloading ZIP centroid database...")
    try:
        with urllib.request.urlopen(url, timeout=30) as resp:
            data = resp.read()
        with zipfile.ZipFile(io.BytesIO(data)) as zf:
            csv_name = next(n for n in zf.namelist() if n.endswith(".csv"))
            with zf.open(csv_name) as f:
                df = pd.read_csv(f, dtype={"zip": str})
                # Keep only what we need
                df = df[["zip", "lat", "lng"]].dropna()
                os.makedirs(os.path.dirname(ZIP_DB), exist_ok=True)
                df.to_csv(ZIP_DB, index=False)
        print(f"  ✅  Saved {len(df):,} ZIP codes → {ZIP_DB}")
    except Exception as e:
        print(f"  ❌  Download failed: {e}")
        print("  ℹ️   You can manually place a CSV with columns [zip, lat, lng]")
        print(f"       at: {ZIP_DB}")
