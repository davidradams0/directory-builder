"""
faces.py — Face locations for photo framing, via Apple's Vision framework.

Every photo slot in the directory is a different shape from the 3:4 source
photos, so each one is a crop. Knowing where the faces are lets the crop zoom
in on a headshot and keep a whole family in a household photo, with no
per-photo tuning. photo_crops.yaml still overrides any photo by hand.

Detection runs tools/detect_faces.swift (compiled once into .cache/). Results
are cached in .cache/faces.json keyed by path + size + mtime, so only new or
changed photos are scanned. Off macOS, or without the Swift toolchain, every
lookup returns [] and callers fall back to fixed framing.
"""
from __future__ import annotations
import json
import os
import subprocess
from typing import Dict, Iterable, List, Optional, Tuple

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SWIFT_SRC = os.path.join(BASE, "tools", "detect_faces.swift")
CACHE_DIR = os.path.join(BASE, ".cache")
BINARY = os.path.join(CACHE_DIR, "detect_faces")
CACHE_FILE = os.path.join(CACHE_DIR, "faces.json")

MIN_CONFIDENCE = 0.5
# Faces much smaller than the biggest one in the photo are people in the
# background, not the subject.
MIN_RELATIVE_SIZE = 0.4

Face = Tuple[float, float, float, float]      # x, y, w, h as fractions, origin top-left


class FaceIndex:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self._cache: Dict[str, dict] = {}
        self._dirty = False
        self._warned = False
        if enabled and os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE) as f:
                    self._cache = json.load(f)
            except Exception:
                self._cache = {}

    @staticmethod
    def _stamp(path: str) -> List[float]:
        st = os.stat(path)
        return [st.st_size, round(st.st_mtime, 3)]

    def _fresh(self, path: str) -> bool:
        entry = self._cache.get(os.path.abspath(path))
        return bool(entry) and entry.get("stamp") == self._stamp(path)

    def _ensure_binary(self) -> bool:
        if os.path.exists(BINARY) and os.path.getmtime(BINARY) >= os.path.getmtime(SWIFT_SRC):
            return True
        os.makedirs(CACHE_DIR, exist_ok=True)
        try:
            subprocess.run(["swiftc", "-O", "-o", BINARY, SWIFT_SRC], check=True,
                           capture_output=True, timeout=300)
            return True
        except Exception as e:
            if not self._warned:
                print(f"  ⚠️   Face detection unavailable ({e.__class__.__name__}) — "
                      "photos use default framing")
                self._warned = True
            return False

    def scan(self, paths: Iterable[str]) -> None:
        """Detect faces in any of `paths` not already cached."""
        if not self.enabled:
            return
        todo = [p for p in dict.fromkeys(paths) if p and os.path.exists(p) and not self._fresh(p)]
        if not todo or not self._ensure_binary():
            return
        print(f"  🙂  Finding faces in {len(todo)} photo(s)...")
        for i in range(0, len(todo), 40):
            chunk = todo[i:i + 40]
            try:
                out = subprocess.run([BINARY, *chunk], check=True, capture_output=True,
                                     timeout=600).stdout
                found = json.loads(out)
            except Exception as e:
                print(f"  ⚠️   Face detection failed on a batch ({e.__class__.__name__}) — "
                      "those photos use default framing")
                continue
            for p in chunk:
                self._cache[os.path.abspath(p)] = {"stamp": self._stamp(p),
                                                   "faces": found.get(p) or []}
            self._dirty = True
        self.save()

    def save(self) -> None:
        if self._dirty:
            os.makedirs(CACHE_DIR, exist_ok=True)
            with open(CACHE_FILE, "w") as f:
                json.dump(self._cache, f)
            self._dirty = False

    def faces(self, path: Optional[str]) -> List[Face]:
        """Subject faces in `path`, largest first. [] when unknown."""
        if not self.enabled or not path:
            return []
        entry = self._cache.get(os.path.abspath(path))
        if not entry or entry.get("stamp") != self._stamp(path):
            self.scan([path])
            entry = self._cache.get(os.path.abspath(path))
        raw = [f for f in (entry or {}).get("faces", []) if f[4] >= MIN_CONFIDENCE]
        if not raw:
            return []
        biggest = max(f[3] for f in raw)
        keep = [tuple(f[:4]) for f in raw if f[3] >= biggest * MIN_RELATIVE_SIZE]
        return sorted(keep, key=lambda f: -f[2] * f[3])
