# video_generator.py
import os
from config import OUTPUT_DIR
from models import Book
from moviepy_generator import build_video
from video_params import resolve_video_params


def split_into_word_sets(excerpt: str, words_per_set: int = 5) -> list[list[str]]:
    """Split an excerpt into consecutive sets of `words_per_set` words."""
    words = excerpt.split()
    return [words[i:i + words_per_set] for i in range(0, len(words), words_per_set)]


def generate_video(book: Book) -> str:
    """
    Generate video for a Book using dynamically resolved parameters.

    Returns:
        relative path to tiktok_text.mp4 (e.g., 'N9IPZBJU/tiktok_text.mp4')
    """
    excerpt = book.extract_excerpt()
    words = excerpt.split()
    if len(words) > 25:
        words = words[:25]
        words[-1] = words[-1].rstrip(",") + "..."
    excerpt = " ".join(words)
    word_sets = split_into_word_sets(excerpt, 5)

    book_folder = os.path.join(OUTPUT_DIR, book.zotero_key)
    os.makedirs(book_folder, exist_ok=True)

    output_path = os.path.join(book_folder, "tiktok_text.mp4")
    params = resolve_video_params(book)
    build_video(word_sets, output_path, **params)
    return os.path.relpath(output_path, OUTPUT_DIR)