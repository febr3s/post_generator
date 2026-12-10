# config.py
import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
load_dotenv()


# Paths - adjust these as needed
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ZOTERO_CSV_PATH = os.path.join(BASE_DIR, 'database_sample.csv')  # Path to the Zotero export CSV
POSTS_DB_PATH = os.path.join(BASE_DIR, 'posts.csv')
OUTPUT_DIR = os.path.join(BASE_DIR, 'video_output')  # Will create subfolders by Zotero key
AI_ASSISTANT = "https://chat.deepseek.com/a/chat/s/91306d73-001b-4487-a5fc-af07f2ff6d16"

# Dynamic video asset folders & fallbacks
CITIES_DIR = os.path.join(BASE_DIR, 'cities')
CITY_FALLBACK_CLIP = os.path.join(CITIES_DIR, 'default.mp4')  # replace with your fallback filename

MUSIC_DIR = os.path.join(BASE_DIR, 'music')
DEFAULT_MUSIC_PATH = os.path.join(BASE_DIR, 'Teresa Carreño - La cesta de flores.mp3')

DEFAULT_OVERLAY_PATH = os.path.join(BASE_DIR, 'content.png')

# Equivalent to CSS --color-1, --color-2, --color-3 (hex strings, easy to swap)
TINT_PALETTE = {
    'color_1': '#3C281E',  # placeholder for --color-1
    'color_2': '#2E4A3E',  # placeholder for --color-2
    'color_3': '#4A2E3B',  # placeholder for --color-3
}

# Date range for posting schedule (91 days)
START_DATE = datetime(2026, 12, 3)  # First Monday of the cycle (year, month, day)
END_DATE = START_DATE + timedelta(days=91)

# Posting schedule
POSTING_DAYS = [0, 2, 5]  # Monday=0, Wednesday=2, Saturday=5
POSTING_HOUR = 11
POSTING_MINUTE = 0

# Video generation settings
VIDEO_SETTINGS = {
    'image_size': '1080x1080',
    'background_color': '#C6C8C4',
    'text_color': '#2a3425',
    'font': 'AvantGarde-Book',
    'font_size': 115,
    'line_width': 70,  # characters per line for fold
    'fragment_duration': 3,  # seconds per fragment
    'transition_duration': 1,  # seconds for fade
    'fps': 30
}

# Telegram settings
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')  # Set to None to disable notifications
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

def validate_config():
    """Check if required directories exist and create them if needed"""
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    # Check if Zotero CSV exists
    if not os.path.exists(ZOTERO_CSV_PATH):
        print(f"Warning: Zotero CSV not found at {ZOTERO_CSV_PATH}")
    
    # Check if posts DB exists
    if not os.path.exists(POSTS_DB_PATH):
        print(f"Info: Posts database will be created at {POSTS_DB_PATH}")
    
    # Check if Jekyll posts folder exists
    if not os.path.exists(JEKYLL_POSTS_PATH):
        print(f"Warning: Jekyll posts folder not found at {JEKYLL_POSTS_PATH}")