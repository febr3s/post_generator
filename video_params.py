#!/usr/bin/env python3
"""
video_params.py
Dynamically resolves per-book parameters for moviepy_generator.build_video().
Run directly (`python video_params.py`) to preview resolved values for the CSV.
"""

import os
import random
import re
import unicodedata
from typing import Any, Dict, List, Optional, Tuple

from config import (
    CITIES_DIR,
    CITY_FALLBACK_CLIP,
    DEFAULT_MUSIC_PATH,
    DEFAULT_OVERLAY_PATH,
    MUSIC_DIR,
    TINT_PALETTE,
)
from models import Book

IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff")

# Exact mirror of the CSS `color-mix(in srgb, ...)` table
LETTER_MIX_TABLE: Dict[str, Tuple[str, float, str, float]] = {
    "a": ("color_1", 0.90, "color_2", 0.10),
    "b": ("color_1", 0.80, "color_2", 0.20),
    "c": ("color_1", 0.70, "color_2", 0.30),
    "d": ("color_1", 0.60, "color_2", 0.40),
    "e": ("color_1", 0.50, "color_2", 0.50),
    "f": ("color_1", 0.40, "color_2", 0.60),
    "g": ("color_1", 0.30, "color_2", 0.70),
    "h": ("color_1", 0.20, "color_2", 0.80),
    "i": ("color_1", 0.10, "color_2", 0.90),
    "j": ("color_2", 0.90, "color_3", 0.10),
    "k": ("color_2", 0.80, "color_3", 0.20),
    "l": ("color_2", 0.70, "color_3", 0.30),
    "m": ("color_2", 0.60, "color_3", 0.40),
    "n": ("color_2", 0.50, "color_3", 0.50),
    "o": ("color_2", 0.40, "color_3", 0.60),
    "p": ("color_2", 0.30, "color_3", 0.70),
    "q": ("color_2", 0.20, "color_3", 0.80),
    "r": ("color_2", 0.10, "color_3", 0.90),
    "s": ("color_3", 0.90, "color_1", 0.10),
    "t": ("color_3", 0.80, "color_1", 0.20),
    "u": ("color_3", 0.70, "color_1", 0.30),
    "v": ("color_3", 0.60, "color_1", 0.40),
    "w": ("color_3", 0.50, "color_1", 0.50),
    "x": ("color_3", 0.40, "color_1", 0.60),
    "y": ("color_3", 0.30, "color_1", 0.70),
    "z": ("color_3", 0.20, "color_1", 0.80),
}


def strip_accents(text: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", text) if not unicodedata.combining(c)
    )


def slugify_city(place: str) -> str:
    cleaned = strip_accents(place).lower().strip()
    # Keep only the first city if Zotero has e.g. "Caracas; Madrid" or "Caracas, Venezuela"
    cleaned = re.split(r"[;,/]", cleaned)[0].strip()
    return re.sub(r"[^a-z0-9]+", "_", cleaned).strip("_")


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = hex_color.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def parse_authors(raw_author: Optional[str]) -> List[str]:
    """Convert Zotero 'Last, First; Last2, First2' into ['First Last', 'First2 Last2']."""
    if not raw_author:
        return []
    authors: List[str] = []
    for entry in raw_author.split(";"):
        entry = entry.strip()
        if not entry:
            continue
        if "," in entry:
            last, first = [p.strip() for p in entry.split(",", 1)]
            authors.append(f"{first} {last}".strip())
        else:
            authors.append(entry)
    return authors


def format_authors_es(raw_author: Optional[str]) -> str:
    authors = parse_authors(raw_author)
    if not authors:
        return ""
    if len(authors) == 1:
        return authors[0]
    last_norm = strip_accents(authors[-1]).lower()
    conj = " e " if last_norm.startswith(("i", "hi")) else " y "
    return ", ".join(authors[:-1]) + conj + authors[-1]


def build_middle_text(raw_author: Optional[str]) -> str:
    formatted = format_authors_es(raw_author)
    return f"POR {formatted.upper()}" if formatted else "AUTOR DESCONOCIDO"


def build_publisher_text(publisher: Optional[str]) -> str:
    pub = (publisher or "").strip()
    return f"PUBLICADO POR {pub.upper()}" if pub else "EDITORIAL DESCONOCIDA"


def compute_bg_tint_color(
    raw_author: Optional[str],
    palette: Dict[str, str] = TINT_PALETTE,
) -> Tuple[int, int, int]:
    """
    Replicates CSS `color-mix(in srgb, var(--color-X) P1%, var(--color-Y) P2%)`
    using the first letter of the first author's first name.
    """
    authors = parse_authors(raw_author)
    letter = ""
    if authors:
        first_token = strip_accents(authors[0].split()[0]).lower()
        for ch in first_token:
            if "a" <= ch <= "z":
                letter = ch
                break

    if letter not in LETTER_MIX_TABLE:
        return hex_to_rgb(palette["color_1"])

    k1, w1, k2, w2 = LETTER_MIX_TABLE[letter]
    c1 = hex_to_rgb(palette[k1])
    c2 = hex_to_rgb(palette[k2])
    return (
        int(round(c1[0] * w1 + c2[0] * w2)),
        int(round(c1[1] * w1 + c2[1] * w2)),
        int(round(c1[2] * w1 + c2[2] * w2)),
    )


def resolve_city_clip(place: Optional[str]) -> Optional[str]:
    if place:
        slug = slugify_city(place)
        candidate = os.path.join(CITIES_DIR, f"{slug}.mp4")
        if os.path.isfile(candidate):
            return candidate

    if CITY_FALLBACK_CLIP and os.path.isfile(CITY_FALLBACK_CLIP):
        return CITY_FALLBACK_CLIP
    return None


def pick_random_music(music_dir: str = MUSIC_DIR) -> str:
    if os.path.isdir(music_dir):
        tracks = [
            os.path.join(music_dir, f)
            for f in os.listdir(music_dir)
            if f.lower().endswith(".mp3") and os.path.isfile(os.path.join(music_dir, f))
        ]
        if tracks:
            return random.choice(tracks)
    return DEFAULT_MUSIC_PATH


def resolve_overlay_path(file_attachments: Optional[str]) -> str:
    """
    Pick the first existing image attachment from Zotero's `File Attachments`
    (semicolon-separated paths). Falls back to DEFAULT_OVERLAY_PATH.
    """
    if file_attachments:
        paths = [p.strip().strip('"') for p in file_attachments.split(";") if p.strip()]
        # Prefer image files that actually exist on disk
        for p in paths:
            if p.lower().endswith(IMAGE_EXTENSIONS) and os.path.isfile(p):
                return p
        # Secondary pass: return first image path even if relative/unresolved
        for p in paths:
            if p.lower().endswith(IMAGE_EXTENSIONS):
                return p
    return DEFAULT_OVERLAY_PATH


def resolve_video_params(book: Book) -> Dict[str, Any]:
    return {
        "CIUDADES": resolve_city_clip(book.place),
        "MUSIC_PATH": pick_random_music(),
        "OVERLAY_PATH": resolve_overlay_path(book.file_attachments),
        "PUBLISHER_TEXT": build_publisher_text(book.publisher),
        "MIDDLE_TEXT": build_middle_text(book.author),
        "BG_TINT_COLOR": compute_bg_tint_color(book.author),
    }


if __name__ == "__main__":
    from data_loader import load_books

    for b in load_books():
        params = resolve_video_params(b)
        print(f"=== {b.zotero_key} | {b.title} ===")
        for k, v in params.items():
            print(f"  {k}: {v}")