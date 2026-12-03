# video_generator.py
import json
import os
import subprocess
from config import OUTPUT_DIR

def split_into_word_sets(excerpt: str, words_per_set: int = 5) -> list[list[str]]:
    """Split an excerpt into consecutive sets of `words_per_set` words."""
    words = excerpt.split()
    return [words[i:i + words_per_set] for i in range(0, len(words), words_per_set)]

def generate_video(excerpt: str, zotero_key: str) -> str:
    """
    Generate video using the exact commands from the spec.

    Args:
        excerpt: text to convert (must produce at least 5 lines when folded)
        zotero_key: Zotero ID for folder naming

    Returns:
        relative path to output.mp4 (e.g., 'N9IPZBJU/output.mp4')

    Raises:
        subprocess.CalledProcessError if a command fails.
    """
    # Create book folder
 # Split into 5-word sets and re-join one set per line, e.g.:
    #   ["Every", "great", "idea", "starts", "as"]
    #   ["Five",  "more",  "words", "right", "here"]
    words = excerpt.split()
    if len(words) > 25:
        words = words[:25]
        words[-1] = words[-1].rstrip(",") + "..."
    excerpt = " ".join(words)
    word_sets = split_into_word_sets(excerpt, 5)
    excerpt = "\n".join(" ".join(word_set) for word_set in word_sets)

    book_folder = os.path.join(OUTPUT_DIR, zotero_key)
    os.makedirs(book_folder, exist_ok=True)

    # Escape double quotes inside excerpt to avoid breaking the shell command
    # excerpt_escaped = excerpt.replace('"', '\\"')

     # Write the 5-word sets to a text file in the book folder
    words_txt_path = os.path.join(book_folder, "word_sets.txt")
    with open(words_txt_path, "w", encoding="utf-8") as f:
        for word_set in word_sets:
            f.write(json.dumps(word_set, ensure_ascii=False) + ",\n")
  