"""
layered_tiktok_text.py
Sets of 5 words, each reveals then swipes left. After the last set, the text
slides right while a video background slides in from the left. The bg video
freezes at OVERLAY_IN_AT seconds; content.png animates over the frozen frame,
holds, then exits top-left. logo.png appears during the hold, moves to frame
center. Seven frames after the logo settles, org.png appears in a reserved
gap to its right. From OVERLAY_IN_AT onward the background is the initial
static background (BG_PATH), not the frozen video frame.
Layering: bg -> content.png -> logo.png -> org.png -> text blocks -> texture.
"""

import os
import numpy as np
from PIL import Image as _PIL_Image
if not hasattr(_PIL_Image, "ANTIALIAS"):
    _PIL_Image.ANTIALIAS = _PIL_Image.LANCZOS

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from moviepy.editor import VideoClip, VideoFileClip, concatenate_videoclips
from moviepy.audio.io.AudioFileClip import AudioFileClip
from moviepy.audio.AudioClip import CompositeAudioClip
from moviepy.audio.fx.all import volumex
from moviepy.video.fx.all import speedx

# ---------- CONFIG ----------
SETS = [
    ["Every", "great", "idea", "starts", "as"],
    ["Five",  "more",  "words", "right", "here"],
    ["Third", "set",   "of",    "five",  "words"],
    ["Fourth","set",   "in",    "the",   "sequence"],
    ["Final", "set",   "of",    "the",   "video"],
]

FONT_PATH = "/usr/local/share/fonts/Merriweather-VariableFont_opsz,wdth,wght.ttf"

BG_PATH         = "background.jpg"
TEXTURE_PATH    = "texture.png"
TEXTURE_ALPHA   = 1.0
TEXTURE_ON_TEXT = 0.25
SFX_PATH        = "stamp.mp3"
PAGE_SFX_PATH   = "turn-page.mp3"   # ← add this
PAGE_SFX_VOL_DB = -3.0              # ← optional; -3 dB is a good starting point
LOGO_SFX_PATH   = "bling.mp3"
LOGO_SFX_VOL_DB = -3.0

VIDEO_BG_PATH   = "bg-video.mp4"
CIUDADES = "cities/caracas.mp4"   # set to None to skip the intro
MIDDLE_TEXT     = "BY AUTHOR NAME + LAST NAME AND SECOND AUTHOR + AND MAYBE A THIRD ONE"
PUBLISHER_TEXT  = "PUBLISHED BY PUBLISHER NAME HERE"

AUTHOR_OUT_AT   = 3.0
PUBLISHER_IN_AT = 3.0

MUSIC_PATH     = "Teresa Carreño - La cesta de flores.mp3"
MUSIC_VOL_DB   = -18.0   # background level; SFX sit at -3, so this is ~15 dB under
MUSIC_FADE_OUT = 3.0     # seconds of fade-out at the end of the video

# --- content image overlay ---
OVERLAY_PATH      = "content.png"
OVERLAY_POS       = (639, 519)
OVERLAY_IN_AT     = 5.0
OVERLAY_SCALE     = 0.40
OVERLAY_ROTATE    = 48
OVERLAY_END_W     = None
OVERLAY_ANIM_TIME = 2.0
OVERLAY_HOLD      = 5.0

# --- logo overlay ---
LOGO_PATH     = "logo.png"
LOGO_POS      = (320, 1600)
LOGO_IN_DELAY = 2.0
LOGO_SCALE    = 0.5

# --- org overlay (tail image to the right of the logo) ---
ORG_PATH            = "org.png"
ORG_SCALE           = 1.0
ORG_POS = (610, 900)   # (x, y) top-left in pixels
ORG_IN_DELAY_FRAMES = 7      # frames after the logo stops moving

# --- exit / move timing, in frames ---
CONTENT_EXIT_LEAD_FRAMES = 2
CONTENT_EXIT_FRAMES      = 5
LOGO_MOVE_START_FRAMES   = 3
LOGO_MOVE_FRAMES         = 10

MID_MAX_FONT    = 380
MID_LINE_PITCH  = 1.1
MID_MAX_HEIGHT  = 0.75

MID_BG_COLOR    = (245, 245, 240)
MID_BG_ALPHA    = 0.60
MID_BG_PAD      = 0.25

VIDEO_SIZE  = (1080, 1920)
FPS         = 24
BG_COLOR    = (20, 20, 30)
TEXT_COLOR  = (7, 10, 11)
BG_TINT_COLOR   = (60, 40, 30)
BG_TINT_ALPHA   = 0.60

MARGIN_X    = 110
MARGIN_Y    = 180
MAX_FONT    = 220

WORD_GAP        = 0.55
ANIM_TIME       = 0.28
SET_HOLD        = 1.0
SWIPE_TIME      = 0.4
TRANSITION_TIME = 0.6

INK = 10

OUTPUT = "tiktok_text.mp4"

if not os.path.exists(FONT_PATH):
    raise FileNotFoundError(f"FONT_PATH '{FONT_PATH}' not found.")
if not os.path.exists(VIDEO_BG_PATH):
    raise FileNotFoundError(f"VIDEO_BG_PATH '{VIDEO_BG_PATH}' not found.")
if not os.path.exists(SFX_PATH):
    raise FileNotFoundError(f"SFX_PATH '{SFX_PATH}' not found.")
if not os.path.exists(SFX_PATH):
    raise FileNotFoundError(f"SFX_PATH '{SFX_PATH}' not found.")
if not os.path.exists(PAGE_SFX_PATH):                          # ← add
    raise FileNotFoundError(f"PAGE_SFX_PATH '{PAGE_SFX_PATH}' not found.")  # ←
if not os.path.exists(LOGO_SFX_PATH):
    raise FileNotFoundError(f"LOGO_SFX_PATH '{LOGO_SFX_PATH}' not found.")  

# ---------- STATIC LAYERS ----------
def load_cover(path, size):
    img = Image.open(path).convert("RGB")
    tw, th = size
    iw, ih = img.size
    scale = max(tw / iw, th / ih)
    img = img.resize((int(iw * scale), int(ih * scale)), Image.LANCZOS)
    l = (img.width - tw) // 2
    t = (img.height - th) // 2
    img = img.crop((l, t, l + tw, t + th))
    return np.asarray(img, dtype=np.float32) / 255.0

def load_rgba(path):
    return Image.open(path).convert("RGBA")

def generate_paper_texture(path="texture.png", size=VIDEO_SIZE, seed=1):
    rng = np.random.default_rng(seed)
    noise = rng.normal(128, 55, (size[1], size[0])).clip(0, 255).astype(np.uint8)
    img = Image.fromarray(noise, mode="L").filter(ImageFilter.GaussianBlur(0.6))
    img.convert("RGB").save(path)
    print(f"Generated texture -> {path}")

def generate_placeholder_overlay(path="content.png", size=(400, 400)):
    img = Image.new("RGBA", size, (255, 0, 255, 110))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, size[0] - 1, size[1] - 1], outline=(255, 0, 255, 255), width=6)
    d.line([(0, 0), (size[0] - 1, size[1] - 1)], fill=(255, 0, 255, 255), width=6)
    d.line([(size[0] - 1, 0), (0, size[1] - 1)], fill=(255, 0, 255, 255), width=6)
    img.save(path)
    print(f"Generated placeholder overlay -> {path} ({size[0]}x{size[1]})")

def generate_placeholder_logo(path="logo.png", size=(200, 200)):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse([10, 10, size[0] - 10, size[1] - 10],
              outline=(0, 200, 255, 255), width=8)
    d.text((size[0] // 2 - 20, size[1] // 2 - 10), "LOGO", fill=(0, 200, 255, 255))
    img.save(path)
    print(f"Generated placeholder logo -> {path} ({size[0]}x{size[1]})")

def generate_placeholder_org(path="org.png", size=(120, 120)):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, size[0] - 1, size[1] - 1], fill=(255, 180, 0, 200))
    d.text((size[0] // 2 - 18, size[1] // 2 - 10), "ORG", fill=(20, 20, 20, 255))
    img.save(path)
    print(f"Generated placeholder org -> {path} ({size[0]}x{size[1]})")

if BG_PATH and os.path.exists(BG_PATH):
    BG_RAW = load_cover(BG_PATH, VIDEO_SIZE)
else:
    BG_RAW = np.broadcast_to(
        np.array(BG_COLOR, dtype=np.float32) / 255.0,
        (VIDEO_SIZE[1], VIDEO_SIZE[0], 3),
    ).copy()

if TEXTURE_PATH and os.path.exists(TEXTURE_PATH):
    TEX_FRAME = load_cover(TEXTURE_PATH, VIDEO_SIZE)
else:
    generate_paper_texture()
    TEX_FRAME = load_cover("texture.png", VIDEO_SIZE)

if LOGO_PATH and os.path.exists(LOGO_PATH):
    LOGO_SRC = load_rgba(LOGO_PATH)
else:
    generate_placeholder_logo(LOGO_PATH)
    LOGO_SRC = load_rgba(LOGO_PATH)

if ORG_PATH and os.path.exists(ORG_PATH):
    ORG_SRC = load_rgba(ORG_PATH)
else:
    generate_placeholder_org(ORG_PATH)
    ORG_SRC = load_rgba(ORG_PATH)

LOGO_W = max(1, int(round(LOGO_SRC.width  * LOGO_SCALE)))
LOGO_H = max(1, int(round(LOGO_SRC.height * LOGO_SCALE)))
LOGO_X, LOGO_Y = LOGO_POS
LOGO_END_X = (VIDEO_SIZE[0] - LOGO_W) // 2
LOGO_END_Y = (VIDEO_SIZE[1] - LOGO_H) // 2
LOGO_ARR = np.asarray(
    LOGO_SRC.resize((LOGO_W, LOGO_H), Image.LANCZOS),
    dtype=np.float32) / 255.0

# org.png is anchored in the gap to the right of the logo's final position
ORG_W = max(1, int(round(ORG_SRC.width  * ORG_SCALE)))
ORG_H = max(1, int(round(ORG_SRC.height * ORG_SCALE)))
ORG_X, ORG_Y = ORG_POS
ORG_ARR = np.asarray(
    ORG_SRC.resize((ORG_W, ORG_H), Image.LANCZOS),
    dtype=np.float32) / 255.0

if ORG_X + ORG_W > VIDEO_SIZE[0]:
    print(f"NOTE: org.png ends at x={ORG_X + ORG_W}px, past the frame's "
          f"{VIDEO_SIZE[0]}px width; it will be cropped on the right. "
          f"Reduce ORG_SCALE or move LOGO_POS left.")

# ---------- VIDEO BACKGROUND ----------
VIDEO_BG = VideoFileClip(VIDEO_BG_PATH)
vw, vh = VIDEO_BG.size
scale  = max(VIDEO_SIZE[0] / vw, VIDEO_SIZE[1] / vh)
nw, nh = int(vw * scale), int(vh * scale)
VIDEO_BG = VIDEO_BG.resize((nw, nh)).crop(
    x_center=nw / 2, y_center=nh / 2,
    width=VIDEO_SIZE[0], height=VIDEO_SIZE[1],
)
print(f"Video BG: {VIDEO_BG.duration:.2f}s, {VIDEO_BG.fps}fps")

if VIDEO_BG.duration <= OVERLAY_IN_AT:
    print(f"WARNING: bg video is {VIDEO_BG.duration:.2f}s, shorter than "
          f"OVERLAY_IN_AT ({OVERLAY_IN_AT}s). Cannot freeze at that moment.")

# ---------- FONT ----------
def build_video(
    SETS,
    OUTPUT="tiktok_text.mp4",
    CIUDADES=CIUDADES,
    MUSIC_PATH=MUSIC_PATH,
    OVERLAY_PATH=OVERLAY_PATH,
    PUBLISHER_TEXT=PUBLISHER_TEXT,
    MIDDLE_TEXT=MIDDLE_TEXT,
    BG_TINT_COLOR=BG_TINT_COLOR,
):
    if CIUDADES and not os.path.exists(CIUDADES):
        raise FileNotFoundError(f"CIUDADES '{CIUDADES}' not found.")
    if not os.path.exists(MUSIC_PATH):
        raise FileNotFoundError(f"MUSIC_PATH '{MUSIC_PATH}' not found.")

    bg_tint_arr = np.array(BG_TINT_COLOR, dtype=np.float32) / 255.0

    def tint_bg(img):
        return img * (1.0 - BG_TINT_ALPHA) + bg_tint_arr * BG_TINT_ALPHA

    BG_FRAME = tint_bg(BG_RAW)

    if OVERLAY_PATH and os.path.exists(OVERLAY_PATH):
        OVERLAY_SRC = load_rgba(OVERLAY_PATH)
    else:
        fallback_overlay = OVERLAY_PATH or "content.png"
        generate_placeholder_overlay(fallback_overlay)
        OVERLAY_SRC = load_rgba(fallback_overlay)

    SRC_W, SRC_H = OVERLAY_SRC.size
    overlay_end_w = VIDEO_SIZE[0] if OVERLAY_END_W is None else OVERLAY_END_W

    ROT_RW, ROT_RH = OVERLAY_SRC.rotate(
        -OVERLAY_ROTATE, resample=Image.BICUBIC, expand=True).size
    W0 = max(1, int(round(ROT_RW * OVERLAY_SCALE)))
    H0 = max(1, int(round(ROT_RH * OVERLAY_SCALE)))

    W_START  = ROT_RW * OVERLAY_SCALE
    FINAL_W  = max(1, int(round(overlay_end_w)))
    W_END    = float(FINAL_W)
    CX0      = OVERLAY_POS[0] + W0 / 2.0
    CY0      = OVERLAY_POS[1] + H0 / 2.0
    FRAME_CX = VIDEO_SIZE[0] / 2.0
    FRAME_CY = VIDEO_SIZE[1] / 2.0

    FINAL_H   = max(1, int(round(FINAL_W * SRC_H / SRC_W)))
    FINAL_X   = int(round((VIDEO_SIZE[0] - FINAL_W) / 2.0))
    FINAL_Y   = int(round((VIDEO_SIZE[1] - FINAL_H) / 2.0))
    FINAL_ARR = np.asarray(
        OVERLAY_SRC.resize((FINAL_W, FINAL_H), Image.LANCZOS),
        dtype=np.float32) / 255.0

    CONTENT_EXIT_X = -FINAL_W
    CONTENT_EXIT_Y = -FINAL_H
    N        = len(SETS[0])
    USABLE_W = VIDEO_SIZE[0] - 2 * MARGIN_X
    USABLE_H = VIDEO_SIZE[1] - 2 * MARGIN_Y
    ROW_H    = USABLE_H / N

    def pick_font(words, max_size, max_w):
        size = max_size
        dummy = Image.new("RGBA", (1, 1))
        draw = ImageDraw.Draw(dummy)
        while size > 20:
            font = ImageFont.truetype(FONT_PATH, size)
            widest = max(draw.textbbox((0, 0), w, font=font)[2] for w in words)
            if widest <= max_w:
                return font
            size -= 4
        return ImageFont.truetype(FONT_PATH, size)

    def pick_mid_font(words, max_size, max_w, max_h, pitch_ratio):
        size = max_size
        dummy = Image.new("RGBA", (1, 1))
        draw = ImageDraw.Draw(dummy)
        while size > 20:
            font = ImageFont.truetype(FONT_PATH, size)
            widest  = 0
            tallest = 0
            for w in words:
                bb = draw.textbbox((0, 0), w, font=font)
                widest  = max(widest,  bb[2] - bb[0])
                tallest = max(tallest, bb[3] - bb[1])
            line_pitch = int(size * pitch_ratio)
            total_h    = (len(words) - 1) * line_pitch + tallest
            if widest <= max_w and total_h <= max_h:
                return font
            size -= 4
        return ImageFont.truetype(FONT_PATH, size)

    SET_WORDS = [w for s in SETS for w in s]
    FONT      = pick_font(SET_WORDS, min(MAX_FONT, int(ROW_H * 0.75)), USABLE_W)

    # ---------- RENDER ----------
    def render_word(word, font):
        dummy = Image.new("RGBA", (1, 1))
        bbox = ImageDraw.Draw(dummy).textbbox((0, 0), word, font=font)
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        img = Image.new("RGBA", (w + 2 * INK, h + 2 * INK), (0, 0, 0, 0))
        ImageDraw.Draw(img).text((INK - bbox[0], INK - bbox[1]), word,
                                font=font, fill=TEXT_COLOR + (255,))
        arr = np.asarray(img, dtype=np.float32) / 255.0
        return arr[..., :3], arr[..., 3]

    # ---------- TIMING ----------
    FRAME_D = 1.0 / FPS

    REVEAL_TIME  = N * WORD_GAP
    SET_DURATION = REVEAL_TIME + SET_HOLD + SWIPE_TIME

    last_set_start = (len(SETS) - 1) * SET_DURATION
    last_hold_end  = last_set_start + REVEAL_TIME + SET_HOLD
    video_start    = last_hold_end + TRANSITION_TIME

    OVERLAY_T_IN  = video_start + OVERLAY_IN_AT
    OVERLAY_T_END = OVERLAY_T_IN + OVERLAY_ANIM_TIME

    CONTENT_EXIT_T_IN  = OVERLAY_T_END + 2.0 - CONTENT_EXIT_LEAD_FRAMES * FRAME_D
    CONTENT_EXIT_T_OUT = CONTENT_EXIT_T_IN + CONTENT_EXIT_FRAMES * FRAME_D

    LOGO_T_IN       = OVERLAY_T_END + LOGO_IN_DELAY
    LOGO_MOVE_T_IN  = CONTENT_EXIT_T_IN + LOGO_MOVE_START_FRAMES * FRAME_D
    LOGO_MOVE_T_OUT = LOGO_MOVE_T_IN + LOGO_MOVE_FRAMES * FRAME_D

    ORG_T_IN = LOGO_MOVE_T_OUT + ORG_IN_DELAY_FRAMES * FRAME_D

    TOTAL = video_start + OVERLAY_IN_AT + OVERLAY_ANIM_TIME + OVERLAY_HOLD
    TOTAL = max(TOTAL, LOGO_MOVE_T_OUT + 1.0, ORG_T_IN + 1.0)

    print(f"OVERLAY_T_END   = {OVERLAY_T_END:.3f}s")
    print(f"CONTENT exit    = {CONTENT_EXIT_T_IN:.3f}s -> {CONTENT_EXIT_T_OUT:.3f}s "
        f"({CONTENT_EXIT_FRAMES} frames)")
    print(f"LOGO appears    = {LOGO_T_IN:.3f}s")
    print(f"LOGO move       = {LOGO_MOVE_T_IN:.3f}s -> {LOGO_MOVE_T_OUT:.3f}s "
        f"({LOGO_MOVE_FRAMES} frames)")
    print(f"ORG appears     = {ORG_T_IN:.3f}s "
        f"({ORG_IN_DELAY_FRAMES} frames after logo settles)")
    print(f"TOTAL           = {TOTAL:.3f}s")

    # ---------- WORD LAYERS ----------
    WORD_LAYERS = []
    for s, words in enumerate(SETS):
        set_start = s * SET_DURATION
        is_last   = (s == len(SETS) - 1)
        for i, word in enumerate(words):
            rgb, alpha = render_word(word, FONT)
            h, w = rgb.shape[:2]
            y_center = MARGIN_Y + (i + 0.5) * ROW_H

            swipe_start = set_start + REVEAL_TIME + SET_HOLD
            if is_last:
                swipe_time = TRANSITION_TIME
                swipe_dir  = +1
                set_end    = swipe_start + TRANSITION_TIME
            else:
                swipe_time = SWIPE_TIME
                swipe_dir  = -1
                set_end    = set_start + SET_DURATION

            WORD_LAYERS.append({
                "rgb":         rgb,
                "alpha":       alpha[..., None],
                "w": w, "h": h,
                "x":           MARGIN_X,
                "y_final":     int(y_center - h / 2),
                "start":       set_start + i * WORD_GAP,
                "set_start":   set_start,
                "swipe_start": swipe_start,
                "swipe_time":  swipe_time,
                "swipe_dir":   swipe_dir,
                "set_end":     set_end,
            })

    # ---------- MIDDLE BLOCKS ----------
    def build_mid_block(text):
        words = text.split()
        max_h = int(VIDEO_SIZE[1] * MID_MAX_HEIGHT)
        font  = pick_mid_font(words, MID_MAX_FONT, USABLE_W, max_h, MID_LINE_PITCH)
        pitch = int(font.size * MID_LINE_PITCH)

        rendered = []
        tallest  = 0
        for w in words:
            rgb, alpha = render_word(w, font)
            h, w_px = rgb.shape[:2]
            rendered.append((rgb, alpha[..., None], h, w_px))
            tallest = max(tallest, h)

        total_h   = (len(words) - 1) * pitch + tallest
        block_top = (VIDEO_SIZE[1] - total_h) // 2

        layers = []
        y = block_top
        for rgb, alpha3, h, w_px in rendered:
            layers.append({
                "rgb": rgb, "alpha": alpha3,
                "x": MARGIN_X, "y": y,
                "h": h, "w": w_px,
            })
            y += pitch

        return {
            "layers": layers,
            "bg_h":   pitch,
            "pad_px": int(font.size * MID_BG_PAD),
        }

    MID_BG_RGB   = np.array(MID_BG_COLOR, dtype=np.float32) / 255.0
    AUTHOR_BLOCK = build_mid_block(MIDDLE_TEXT)
    PUB_BLOCK    = build_mid_block(PUBLISHER_TEXT)

    AUTHOR_T_OUT = video_start + AUTHOR_OUT_AT
    PUB_T_IN     = video_start + PUBLISHER_IN_AT
    PUB_T_OUT    = OVERLAY_T_IN

    # ---------- BLEND ----------
    def overlay_blend(base, top):
        return np.where(base < 0.5,
                        2.0 * base * top,
                        1.0 - 2.0 * (1.0 - base) * (1.0 - top))

    # ---------- FRAME ----------
    def make_frame(t):
        frame = BG_FRAME.copy()

        # video is only used from the transition through OVERLAY_IN_AT.
        # from OVERLAY_T_IN onward the background is the initial static image.
        if last_hold_end <= t < OVERLAY_T_IN:
            local_t = max(0.0, t - video_start)
            local_t = min(local_t, OVERLAY_IN_AT)
            vframe  = VIDEO_BG.get_frame(local_t).astype(np.float32) / 255.0
            vframe  = tint_bg(vframe)          # ← new

            if t < video_start:
                prog    = (t - last_hold_end) / TRANSITION_TIME
                video_x = int(-VIDEO_SIZE[0] * (1 - prog))
            else:
                video_x = 0

            x0 = max(video_x, 0)
            x1 = min(video_x + VIDEO_SIZE[0], VIDEO_SIZE[0])
            if x0 < x1:
                sx0 = x0 - video_x
                sx1 = sx0 + (x1 - x0)
                frame[:, x0:x1] = vframe[:, sx0:sx1]

        # --- content.png ---
        if OVERLAY_T_IN <= t < CONTENT_EXIT_T_OUT:
            if t < OVERLAY_T_END:
                p     = (t - OVERLAY_T_IN) / OVERLAY_ANIM_TIME
                eased = p * p * (3.0 - 2.0 * p)

                angle = OVERLAY_ROTATE * (1.0 - eased)
                tw    = W_START + (W_END - W_START) * eased
                cx    = CX0 + (FRAME_CX - CX0) * eased
                cy    = CY0 + (FRAME_CY - CY0) * eased

                img = OVERLAY_SRC
                if angle:
                    img = img.rotate(-angle, resample=Image.BICUBIC, expand=True)
                w = max(1, int(round(tw)))
                h = max(1, int(round(w * img.height / img.width)))
                img = img.resize((w, h), Image.LANCZOS)
                arr = np.asarray(img, dtype=np.float32) / 255.0

                x = int(round(cx - w / 2.0))
                y = int(round(cy - h / 2.0))
            elif t < CONTENT_EXIT_T_IN:
                x, y, w, h, arr = FINAL_X, FINAL_Y, FINAL_W, FINAL_H, FINAL_ARR
            else:
                p = (t - CONTENT_EXIT_T_IN) / (CONTENT_EXIT_T_OUT - CONTENT_EXIT_T_IN)
                x = int(round(FINAL_X + (CONTENT_EXIT_X - FINAL_X) * p))
                y = int(round(FINAL_Y + (CONTENT_EXIT_Y - FINAL_Y) * p))
                w, h, arr = FINAL_W, FINAL_H, FINAL_ARR

            x0 = max(x, 0); y0 = max(y, 0)
            x1 = min(x + w, VIDEO_SIZE[0]); y1 = min(y + h, VIDEO_SIZE[1])
            if x0 < x1 and y0 < y1:
                sx0, sy0 = x0 - x, y0 - y
                sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

                sub      = arr[sy0:sy1, sx0:sx1]
                ov_rgb   = sub[..., :3]
                ov_alpha = sub[..., 3:4]

                region = frame[y0:y1, x0:x1]
                frame[y0:y1, x0:x1] = region * (1 - ov_alpha) + ov_rgb * ov_alpha

        # --- logo.png ---
        if t >= LOGO_T_IN:
            if t < LOGO_MOVE_T_IN:
                lx, ly = LOGO_X, LOGO_Y
            elif t < LOGO_MOVE_T_OUT:
                p = (t - LOGO_MOVE_T_IN) / (LOGO_MOVE_T_OUT - LOGO_MOVE_T_IN)
                lx = int(round(LOGO_X + (LOGO_END_X - LOGO_X) * p))
                ly = int(round(LOGO_Y + (LOGO_END_Y - LOGO_Y) * p))
            else:
                lx, ly = LOGO_END_X, LOGO_END_Y

            x0 = max(lx, 0); y0 = max(ly, 0)
            x1 = min(lx + LOGO_W, VIDEO_SIZE[0])
            y1 = min(ly + LOGO_H, VIDEO_SIZE[1])
            if x0 < x1 and y0 < y1:
                sx0, sy0 = x0 - lx, y0 - ly
                sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

                sub      = LOGO_ARR[sy0:sy1, sx0:sx1]
                lg_rgb   = sub[..., :3]
                lg_alpha = sub[..., 3:4]

                region = frame[y0:y1, x0:x1]
                frame[y0:y1, x0:x1] = region * (1 - lg_alpha) + lg_rgb * lg_alpha

        # --- org.png: seven frames after the logo settles, in the reserved gap ---
        if t >= ORG_T_IN:
            x0 = max(ORG_X, 0); y0 = max(ORG_Y, 0)
            x1 = min(ORG_X + ORG_W, VIDEO_SIZE[0])
            y1 = min(ORG_Y + ORG_H, VIDEO_SIZE[1])
            if x0 < x1 and y0 < y1:
                sx0, sy0 = x0 - ORG_X, y0 - ORG_Y
                sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

                sub      = ORG_ARR[sy0:sy1, sx0:sx1]
                og_rgb   = sub[..., :3]
                og_alpha = sub[..., 3:4]

                region = frame[y0:y1, x0:x1]
                frame[y0:y1, x0:x1] = region * (1 - og_alpha) + og_rgb * og_alpha

        # --- word layers ---
        for L in WORD_LAYERS:
            if t < L["set_start"] or t >= L["set_end"]:
                continue
            if t < L["start"]:
                continue

            local    = t - L["start"]
            progress = min(local / ANIM_TIME, 1.0)
            eased    = 1 - (1 - progress) ** 3
            y_offset = int((1 - eased) * 220)

            swipe_x = 0
            if t >= L["swipe_start"]:
                sp = min((t - L["swipe_start"]) / L["swipe_time"], 1.0)
                swipe_x = int(L["swipe_dir"] * sp * VIDEO_SIZE[0])

            x = L["x"] + swipe_x
            y = L["y_final"] + y_offset
            h, w = L["h"], L["w"]

            x0 = max(x, 0); y0 = max(y, 0)
            x1 = min(x + w, VIDEO_SIZE[0]); y1 = min(y + h, VIDEO_SIZE[1])
            if x0 >= x1 or y0 >= y1:
                continue

            sx0, sy0 = x0 - x, y0 - y
            sx1, sy1 = sx0 + (x1 - x0), sy0 + (y1 - y0)

            word_rgb   = L["rgb"][sy0:sy1, sx0:sx1]
            word_alpha = L["alpha"][sy0:sy1, sx0:sx1]
            word_tex   = TEX_FRAME[y0:y1, x0:x1]
            textured   = 1.0 - (1.0 - word_rgb) * (1.0 - word_tex * TEXTURE_ON_TEXT)

            region = frame[y0:y1, x0:x1]
            frame[y0:y1, x0:x1] = region * (1 - word_alpha) + textured * word_alpha

        # --- middle blocks ---
        for block, t_in, t_out in (
            (AUTHOR_BLOCK, video_start, AUTHOR_T_OUT),
            (PUB_BLOCK,    PUB_T_IN,    PUB_T_OUT),
        ):
            if t < t_in or t >= t_out:
                continue

            bg_h, pad_px = block["bg_h"], block["pad_px"]

            for ML in block["layers"]:
                ink_left  = ML["x"] + INK
                ink_right = ML["x"] + ML["w"] - INK

                bx0 = ink_left  - pad_px
                bx1 = ink_right + pad_px
                by0 = ML["y"]
                by1 = ML["y"] + bg_h

                bx0c = max(bx0, 0); by0c = max(by0, 0)
                bx1c = min(bx1, VIDEO_SIZE[0]); by1c = min(by1, VIDEO_SIZE[1])
                if bx0c >= bx1c or by0c >= by1c:
                    continue

                region = frame[by0c:by1c, bx0c:bx1c]
                frame[by0c:by1c, bx0c:bx1c] = (
                    region * (1 - MID_BG_ALPHA) + MID_BG_RGB * MID_BG_ALPHA
                )

            for ML in block["layers"]:
                x0, y0 = ML["x"], ML["y"]
                h, w   = ML["h"], ML["w"]
                x1, y1 = x0 + w, y0 + h

                x0c = max(x0, 0); y0c = max(y0, 0)
                x1c = min(x1, VIDEO_SIZE[0]); y1c = min(y1, VIDEO_SIZE[1])
                if x0c >= x1c or y0c >= y1c:
                    continue

                sx0, sy0 = x0c - x0, y0c - y0
                sx1, sy1 = sx0 + (x1c - x0c), sy0 + (y1c - y0c)

                word_rgb   = ML["rgb"][sy0:sy1, sx0:sx1]
                word_alpha = ML["alpha"][sy0:sy1, sx0:sx1]
                word_tex   = TEX_FRAME[y0c:y1c, x0c:x1c]
                textured   = 1.0 - (1.0 - word_rgb) * (1.0 - word_tex * TEXTURE_ON_TEXT)

                region = frame[y0c:y1c, x0c:x1c]
                frame[y0c:y1c, x0c:x1c] = region * (1 - word_alpha) + textured * word_alpha

        if TEX_FRAME is not None and TEXTURE_ALPHA > 0:
            blended = overlay_blend(frame, TEX_FRAME)
            frame = frame * (1 - TEXTURE_ALPHA) + blended * TEXTURE_ALPHA

        return (np.clip(frame, 0, 1) * 255).astype(np.uint8)

    video = VideoClip(make_frame, duration=TOTAL).set_fps(FPS)

    # ---------- AUDIO ----------
    rng = np.random.default_rng(42)
    sfx_master = AudioFileClip(SFX_PATH)
    sfx_layers = []
    for L in WORD_LAYERS:
        pitch = 1.0 + rng.uniform(-0.06, 0.06)
        vol   = 10 ** (rng.uniform(-4, -1) / 20)
        hit = (sfx_master.fx(speedx, pitch)
                        .fx(volumex, vol)
                        .set_start(L["start"]))
        sfx_layers.append(hit)

    # load turn-page once; reuse for both page events
    page_audio = AudioFileClip(PAGE_SFX_PATH)

    # bg-slide-in page sound (delete these 3 lines if you don't want it)
    page_sfx = page_audio.fx(volumex, 10 ** (PAGE_SFX_VOL_DB / 20)).set_start(last_hold_end)
    sfx_layers.append(page_sfx)

    # author block appears → stamp
    author_sfx = sfx_master.fx(volumex, 10 ** (PAGE_SFX_VOL_DB / 20)).set_start(video_start)
    sfx_layers.append(author_sfx)

    # pub block appears → page-turn
    pub_sfx = sfx_master.fx(volumex, 10 ** (PAGE_SFX_VOL_DB / 20)).set_start(PUB_T_IN)
    sfx_layers.append(pub_sfx)

    # content.png appears → page-turn
    overlay_sfx = page_audio.fx(volumex, 10 ** (PAGE_SFX_VOL_DB / 20)).set_start(OVERLAY_T_IN)
    sfx_layers.append(overlay_sfx)

    # logo.png appears → bling
    logo_sfx = (AudioFileClip(LOGO_SFX_PATH)
                .fx(volumex, 10 ** (LOGO_SFX_VOL_DB / 20))
                .set_start(LOGO_T_IN))
    sfx_layers.append(logo_sfx)

    video = video.set_audio(CompositeAudioClip(sfx_layers))

    print(f"SFX layers ({len(sfx_layers)}):")
    for i, s in enumerate(sfx_layers):
        print(f"  [{i}] start={s.start:.2f}s dur={s.duration:.2f}s")

    # ---------- INTRO (optional) ----------
    # ---------- BACKGROUND MUSIC ----------
    music = (AudioFileClip(MUSIC_PATH)
            .subclip(0, video.duration)
            .fx(volumex, 10 ** (MUSIC_VOL_DB / 20))
            .audio_fadeout(MUSIC_FADE_OUT))

    if video.audio is not None:
        video = video.set_audio(CompositeAudioClip([video.audio, music]))
    else:
        video = video.set_audio(music)

    print(f"Music: {MUSIC_PATH}")
    print(f"  trimmed to {video.duration:.2f}s, fade-out {MUSIC_FADE_OUT:.1f}s, "
        f"vol {MUSIC_VOL_DB:+.1f} dB")

    if CIUDADES:
        intro = VideoFileClip(CIUDADES).set_fps(FPS)
        tw, th = VIDEO_SIZE
        iw, ih = intro.size
        s = max(tw / iw, th / ih)
        nw, nh = int(iw * s), int(ih * s)
        intro = intro.resize((nw, nh)).crop(
            x_center=nw / 2, y_center=nh / 2,
            width=tw, height=th,
        )
        print(f"Intro {CIUDADES}: {intro.duration:.2f}s | "
            f"Main: {TOTAL:.2f}s | Total: {intro.duration + TOTAL:.2f}s")
        video = concatenate_videoclips([intro, video])

    # ---------- RENDER ----------
    video.write_videofile(
        OUTPUT, fps=FPS, codec="libx264",
        audio_codec="aac", preset="fast", threads=4,
    )
    print(f"Done -> {OUTPUT}")
    return OUTPUT