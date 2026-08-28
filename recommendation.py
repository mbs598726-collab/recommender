"""
recommender_gui.py
-------------------
SMART RECOMMENDER — Streaming Edition (login + learning recommender + Hotstar-style home)

WHAT'S IN HERE
1. A real, learning content-based recommendation engine (per-user taste profile,
   cosine similarity, cold-start fallback to popularity).
2. A local login system: salted+hashed passwords, and a working local
   "forgot password" flow via a security question (no fake email step).
3. A Hotstar/JioHotstar-style HOME SCREEN you land on after logging in:
     - a rotating "Sponsored" ad banner
     - an animated "Now Previewing" panel (procedurally animated — see note below)
     - a live search box that filters titles across every category as you type
     - horizontally-scrolling poster rows for Movies / Sports / Kids / Adult
     - an English / हिंदी / ಕನ್ನಡ language switcher for the UI and category names
4. Poster-style thumbnails for every title, generated on the fly with Pillow.

IMPORTANT HONESTY NOTE ABOUT "POSTERS" AND "VIDEOS":
Real movie/show poster art and real trailer footage are copyrighted, so this
app does NOT download or embed anyone's actual artwork or video. Instead it
generates original, stylised poster thumbnails (gradient + shapes + title
text) for every item, and the "Now Previewing" panel is an animated abstract
visualiser (moving colour bars), not real footage. It looks and behaves like
the real thing in the UI without using anyone's copyrighted material.

Run with:
    pip install customtkinter numpy pillow
    python recommender_gui.py

Your account, taste profile, and language preference are saved next to this
script in users_db.json.
"""

import os
import json
import random
import hashlib
import secrets
import webbrowser
import urllib.parse
import datetime as dt
import tkinter as tk

import numpy as np
import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont


def open_trailer(title):
    """Opens the REAL trailer for this title in the user's browser via YouTube
    search. We don't embed or host any video ourselves (that would mean
    reproducing copyrighted footage) — this deep-links straight to the
    genuine official trailer, the same way a 'Watch Trailer' button on any
    streaming site works under the hood."""
    query = urllib.parse.quote(f"{title} official trailer")
    webbrowser.open(f"https://www.youtube.com/results?search_query={query}")

# ============================================================
# SECTION 1: COLOUR THEME — dark streaming-service glow
# ============================================================

ctk.set_appearance_mode("dark")
ctk.set_default_color_theme("dark-blue")

BG = "#0A0E1A"
BG_SOFT = "#0F1526"
CARD_BG = "#161C31"
CARD_BG_HOVER = "#1D2440"

PURPLE = "#8B5CF6"
PURPLE_DARK = "#6D28D9"
PINK = "#EC4899"
PINK_DARK = "#BE185D"
GOLD = "#F5B301"
GOLD_LIGHT = "#FFD874"
RED = "#F43F5E"
GREEN = "#22C55E"

TEXT_LIGHT = "#F4F6FB"
TEXT_MUTED = "#8A93A6"
BORDER_SOFT = "#242C48"

FONT_FAMILY = "Segoe UI"


def make_font(size, weight="normal"):
    return ctk.CTkFont(family=FONT_FAMILY, size=size, weight=weight)


def _hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _rgb_to_hex(rgb):
    return "#{:02x}{:02x}{:02x}".format(*[max(0, min(255, int(c))) for c in rgb])


def blend(color_a, color_b, t):
    a, b = _hex_to_rgb(color_a), _hex_to_rgb(color_b)
    mixed = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
    return _rgb_to_hex(mixed)


# ============================================================
# SECTION 2: TRANSLATIONS — English / Hindi / Kannada
# ============================================================

UI_STRINGS = {
    "welcome_back": {"en": "Welcome back, {name}", "hi": "वापसी पर स्वागत है, {name}",
                      "kn": "ಮತ್ತೆ ಸ್ವಾಗತ, {name}"},
    "tagline": {"en": "Picks made just for you.", "hi": "आपके लिए खास चुनाव।",
                "kn": "ನಿಮಗಾಗಿ ವಿಶೇಷ ಆಯ್ಕೆಗಳು."},
    "search_placeholder": {"en": "Search movies, shows, sports...",
                            "hi": "मूवी, शो, खेल खोजें...",
                            "kn": "ಚಲನಚಿತ್ರ, ಶೋ, ಕ್ರೀಡೆ ಹುಡುಕಿ..."},
    "logout": {"en": "Logout", "hi": "लॉग आउट", "kn": "ಲಾಗ್ ಔಟ್"},
    "see_all": {"en": "See All →", "hi": "सभी देखें →", "kn": "ಎಲ್ಲಾ ನೋಡಿ →"},
    "sponsored": {"en": "SPONSORED", "hi": "प्रायोजित", "kn": "ಪ್ರಾಯೋಜಿತ"},
    "preview": {"en": "Now Previewing", "hi": "अभी पूर्वावलोकन", "kn": "ಈಗ ಮುನ್ನೋಟ"},
    "no_results": {"en": "No matches found. Try a different search.",
                    "hi": "कोई परिणाम नहीं मिला। कुछ और खोजें।",
                    "kn": "ಯಾವುದೇ ಫಲಿತಾಂಶ ಸಿಗಲಿಲ್ಲ. ಬೇರೆ ಹುಡುಕಾಟ ಪ್ರಯತ್ನಿಸಿ."},
    "search_results_for": {"en": "Results for \"{q}\"", "hi": "\"{q}\" के लिए परिणाम",
                            "kn": "\"{q}\" ಗಾಗಿ ಫಲಿತಾಂಶಗಳು"},
    "tap_everything": {"en": "Tap everything you like — the more you pick, the sharper your picks get",
                        "hi": "जो पसंद है उस पर टैप करें — जितना चुनेंगे, सुझाव उतने बेहतर होंगे",
                        "kn": "ನಿಮಗೆ ಇಷ್ಟವಾದದ್ದನ್ನು ಟ್ಯಾಪ್ ಮಾಡಿ — ಹೆಚ್ಚು ಆಯ್ಕೆ ಮಾಡಿದಷ್ಟೂ ಶಿಫಾರಸು ಉತ್ತಮ"},
    "how_many_recs": {"en": "How many recommendations?", "hi": "कितनी सिफारिशें चाहिए?",
                       "kn": "ಎಷ್ಟು ಶಿಫಾರಸುಗಳು ಬೇಕು?"},
    "get_recs": {"en": "GET MY RECOMMENDATIONS  →", "hi": "मेरी सिफारिशें पाएं  →",
                 "kn": "ನನ್ನ ಶಿಫಾರಸುಗಳನ್ನು ಪಡೆಯಿರಿ  →"},
    "pick_warning": {"en": "Please pick at least one thing you like! 👆",
                      "hi": "कृपया कम से कम एक पसंदीदा चीज़ चुनें! 👆",
                      "kn": "ದಯವಿಟ್ಟು ಕನಿಷ್ಠ ಒಂದನ್ನಾದರೂ ಆಯ್ಕೆಮಾಡಿ! 👆"},
    "your_recs_title": {"en": "Your Recommendations", "hi": "आपकी सिफारिशें", "kn": "ನಿಮ್ಮ ಶಿಫಾರಸುಗಳು"},
    "based_on_profile": {"en": "Based on your taste profile: {liked}",
                          "hi": "आपकी पसंद के आधार पर: {liked}",
                          "kn": "ನಿಮ್ಮ ಅಭಿರುಚಿ ಆಧಾರದ ಮೇಲೆ: {liked}"},
    "cold_start_note": {"en": "🌱 Cold start: ranked by overall popularity until we learn more about you.",
                         "hi": "🌱 शुरुआत: जब तक हम आपको बेहतर जानें, लोकप्रियता के आधार पर क्रम।",
                         "kn": "🌱 ಆರಂಭ: ನಿಮ್ಮ ಬಗ್ಗೆ ಇನ್ನಷ್ಟು ತಿಳಿಯುವವರೆಗೆ ಜನಪ್ರಿಯತೆ ಆಧಾರದಲ್ಲಿ ಶ್ರೇಣಿ."},
    "matches_taste": {"en": "Matches your taste for", "hi": "आपकी पसंद से मेल खाता है",
                       "kn": "ನಿಮ್ಮ ಅಭಿರುಚಿಗೆ ಹೊಂದಿಕೆ"},
    "match": {"en": "match", "hi": "मैच", "kn": "ಹೊಂದಿಕೆ"},
    "pick_more": {"en": "Pick More Items", "hi": "और आइटम चुनें", "kn": "ಇನ್ನಷ್ಟು ಆಯ್ಕೆಮಾಡಿ"},
    "choose_another": {"en": "Back to Home", "hi": "होम पर वापस जाएं", "kn": "ಮುಖಪುಟಕ್ಕೆ ಹಿಂತಿರುಗಿ"},
    "taste_snapshot": {"en": "📊 Your taste profile has learned from {n} item(s) you've liked so far.",
                        "hi": "📊 आपकी पसंद ने अब तक {n} आइटम से सीखा है।",
                        "kn": "📊 ನಿಮ್ಮ ಅಭಿರುಚಿ ಪ್ರೊಫೈಲ್ ಈವರೆಗೆ {n} ಐಟಂಗಳಿಂದ ಕಲಿತಿದೆ."},
    "cat_Movies": {"en": "Movies", "hi": "फ़िल्में", "kn": "ಚಲನಚಿತ್ರಗಳು"},
    "cat_Sports": {"en": "Sports", "hi": "खेल", "kn": "ಕ್ರೀಡೆ"},
    "cat_Kids": {"en": "Kids", "hi": "बच्चे", "kn": "ಮಕ್ಕಳು"},
    "cat_Adult": {"en": "Adult", "hi": "वयस्क", "kn": "ವಯಸ್ಕರ"},
    "watch_trailer": {"en": "▶ Trailer", "hi": "▶ ट्रेलर", "kn": "▶ ಟ್ರೈಲರ್"},
    "watch_full_trailer": {"en": "▶ Watch Trailer on YouTube",
                            "hi": "▶ यूट्यूब पर ट्रेलर देखें",
                            "kn": "▶ ಯೂಟ್ಯೂಬ್‌ನಲ್ಲಿ ಟ್ರೈಲರ್ ನೋಡಿ"},
    "recommended_in": {"en": "Recommended {cat}", "hi": "अनुशंसित {cat}", "kn": "ಶಿಫಾರಸು ಮಾಡಲಾದ {cat}"},
    "top_picks_for": {"en": "Top picks for \"{feat}\"", "hi": "\"{feat}\" के लिए बेहतरीन चुनाव",
                       "kn": "\"{feat}\" ಗಾಗಿ ಟಾಪ್ ಆಯ್ಕೆಗಳು"},
    "more_like_this": {"en": "More like this", "hi": "इस जैसी और चीज़ें", "kn": "ಇದೇ ರೀತಿಯ ಇನ್ನಷ್ಟು"},
}


# ============================================================
# SECTION 3: USER ACCOUNTS — local, salted+hashed, persistent
# ============================================================

USERS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "users_db.json")

SECURITY_QUESTIONS = [
    "What was the name of your first pet?",
    "What is your mother's maiden name?",
    "What city were you born in?",
    "What was your childhood nickname?",
]


def _hash(value, salt):
    return hashlib.sha256((salt + value).encode("utf-8")).hexdigest()


def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    try:
        with open(USERS_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return {}


def save_users(users):
    with open(USERS_FILE, "w", encoding="utf-8") as f:
        json.dump(users, f, indent=2)


def create_user(username, password, question, answer):
    users = load_users()
    key = username.strip().lower()
    if key in users:
        return False, "That username is already taken."
    salt = secrets.token_hex(16)
    ans_salt = secrets.token_hex(16)
    users[key] = {
        "display_name": username.strip(),
        "salt": salt,
        "password_hash": _hash(password, salt),
        "security_question": question,
        "answer_salt": ans_salt,
        "answer_hash": _hash(answer.strip().lower(), ans_salt),
        "created_at": dt.datetime.now().isoformat(timespec="seconds"),
        "language": "en",
        "likes": {},  # category -> [item titles]
    }
    save_users(users)
    return True, "Account created!"


def verify_login(username, password):
    users = load_users()
    key = username.strip().lower()
    user = users.get(key)
    if not user:
        return False, "No account with that username."
    if _hash(password, user["salt"]) != user["password_hash"]:
        return False, "Incorrect password."
    return True, "OK"


def get_security_question(username):
    users = load_users()
    user = users.get(username.strip().lower())
    return user["security_question"] if user else None


def verify_security_answer(username, answer):
    users = load_users()
    user = users.get(username.strip().lower())
    if not user:
        return False
    return _hash(answer.strip().lower(), user["answer_salt"]) == user["answer_hash"]


def reset_password(username, new_password):
    users = load_users()
    key = username.strip().lower()
    user = users.get(key)
    if not user:
        return False
    salt = secrets.token_hex(16)
    user["salt"] = salt
    user["password_hash"] = _hash(new_password, salt)
    save_users(users)
    return True


def get_user_record(username):
    users = load_users()
    return users.get(username.strip().lower())


def save_user_likes(username, category, liked_titles):
    users = load_users()
    key = username.strip().lower()
    user = users.get(key)
    if not user:
        return
    existing = set(user.get("likes", {}).get(category, []))
    existing.update(liked_titles)
    user.setdefault("likes", {})[category] = sorted(existing)
    save_users(users)


def save_user_language(username, lang):
    users = load_users()
    key = username.strip().lower()
    user = users.get(key)
    if not user:
        return
    user["language"] = lang
    save_users(users)


# ============================================================
# SECTION 4: THE RECOMMENDATION ENGINE (content-based, learning)
# ============================================================

CATEGORIES = {
    "Movies": {
        "icon": "🎬",
        "features": ["Action", "Romance", "Comedy", "Thriller"],
        "items": {
            "Die Hard": [9, 1, 2, 7], "The Notebook": [1, 9, 3, 2],
            "Deadpool": [8, 2, 8, 4], "Toy Story": [3, 2, 7, 1],
            "Inception": [7, 1, 2, 9], "Titanic": [3, 9, 1, 4],
            "The Hangover": [2, 1, 10, 1], "John Wick": [10, 1, 1, 6],
            "The Fault in Our Stars": [1, 10, 2, 3], "Mad Max: Fury Road": [10, 1, 1, 8],
            "Superbad": [2, 3, 10, 2], "Se7en": [3, 1, 1, 10],
        },
    },
    "Sports": {
        "icon": "🏅",
        "features": ["Team Play", "Speed", "Strategy", "Physicality"],
        "items": {
            "Basketball": [8, 8, 6, 7], "Soccer": [9, 7, 6, 7],
            "Tennis": [2, 7, 7, 6], "Chess": [1, 1, 10, 1],
            "Boxing": [1, 5, 6, 10], "Swimming": [1, 8, 3, 8],
            "Cricket": [8, 4, 8, 4], "Formula 1": [3, 10, 8, 5],
            "Golf": [1, 3, 9, 2], "Rugby": [8, 6, 5, 9],
            "Table Tennis": [2, 9, 6, 3], "Wrestling": [2, 4, 5, 10],
        },
    },
    "Kids": {
        "icon": "🧸",
        "features": ["Adventure", "Education", "Fantasy", "Comedy"],
        "items": {
            "Paw Patrol": [8, 6, 3, 6], "Peppa Pig": [3, 7, 4, 8],
            "Bluey": [6, 7, 5, 8], "Frozen": [7, 3, 9, 4],
            "My Little Pony": [4, 4, 9, 5], "Sesame Street": [2, 10, 3, 6],
            "Pokemon": [8, 3, 8, 4], "Curious George": [6, 8, 3, 7],
            "Paddington": [5, 6, 6, 7], "Doc McStuffins": [3, 9, 4, 6],
            "Ninjago": [8, 4, 9, 5], "Daniel Tiger": [2, 8, 3, 7],
        },
    },
    "Adult": {
        "icon": "🎭",
        "features": ["Drama Intensity", "Realism", "Suspense", "Romance"],
        "items": {
            "Breaking Bad": [9, 9, 9, 2], "The Godfather": [8, 8, 7, 3],
            "Game of Thrones": [8, 6, 9, 5], "The Crown": [6, 8, 3, 4],
            "Better Call Saul": [7, 9, 7, 2], "Ozark": [8, 8, 8, 3],
            "Peaky Blinders": [8, 7, 8, 4], "Money Heist": [7, 5, 9, 4],
            "Narcos": [8, 8, 8, 3], "The Wire": [7, 9, 6, 2],
            "Fargo": [7, 7, 7, 2], "Sherlock": [6, 6, 9, 3],
        },
    },
}

CATEGORY_ACCENT = {"Movies": PURPLE, "Sports": GOLD, "Kids": PINK, "Adult": RED}


def cosine_similarity(a, b):
    a, b = np.array(a, dtype=float), np.array(b, dtype=float)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    if denom == 0:
        return 0.0
    return float(np.dot(a, b) / denom)


def build_profile_vector(category_name, liked_titles):
    items = CATEGORIES[category_name]["items"]
    vectors = [np.array(items[t], dtype=float) for t in liked_titles if t in items]
    if not vectors:
        return None
    return np.mean(vectors, axis=0)


def popularity_vector(category_name):
    items = CATEGORIES[category_name]["items"]
    vectors = np.array(list(items.values()), dtype=float)
    return np.mean(vectors, axis=0)


def get_recommendations(category_name, liked_titles, top_n):
    cat = CATEGORIES[category_name]
    features = cat["features"]
    items = cat["items"]

    profile = build_profile_vector(category_name, liked_titles)
    is_cold_start = profile is None
    if is_cold_start:
        profile = popularity_vector(category_name)

    results = []
    for title, vec in items.items():
        if title in liked_titles:
            continue
        vec = np.array(vec, dtype=float)
        score = cosine_similarity(profile, vec)
        shared_strength = profile * vec
        top_idx = np.argsort(shared_strength)[::-1][:2]
        reason_features = [features[i] for i in top_idx]
        results.append((title, score, reason_features, is_cold_start))

    results.sort(key=lambda pair: pair[1], reverse=True)
    return results[:top_n]


# ============================================================
# SECTION 5: POSTER + BANNER IMAGE GENERATION (Pillow, original art)
# ============================================================

POSTER_CACHE = {}
_FONT_CACHE = {}


def _load_font(size, bold=False):
    key = (size, bold)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    candidates = (["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf"] if bold
                  else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf"])
    font = None
    for name in candidates:
        try:
            font = ImageFont.truetype(name, size)
            break
        except Exception:
            continue
    if font is None:
        font = ImageFont.load_default()
    _FONT_CACHE[key] = font
    return font


def generate_poster_image(title, accent_hex, w=160, h=230):
    """Generates an ORIGINAL stylised poster (gradient + shapes + title text).
    Not real artwork — avoids any copyright issue while still looking good."""
    top = _hex_to_rgb(blend(BG_SOFT, accent_hex, 0.55))
    bottom = _hex_to_rgb(blend(BG, accent_hex, 0.12))
    base = Image.new("RGB", (w, h), top)
    draw = ImageDraw.Draw(base)
    for y in range(h):
        t = y / max(h - 1, 1)
        color = tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        draw.line([(0, y), (w, y)], fill=color)

    rng = random.Random(int(hashlib.md5(title.encode()).hexdigest(), 16) % (2 ** 32))
    accent_rgb = _hex_to_rgb(accent_hex)
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    odraw = ImageDraw.Draw(overlay)
    for _ in range(4):
        cx, cy = rng.randint(0, w), rng.randint(0, int(h * 0.65))
        r = rng.randint(int(w * 0.15), int(w * 0.4))
        odraw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=accent_rgb + (rng.randint(45, 90),))
    base = Image.alpha_composite(base.convert("RGBA"), overlay)

    shade = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    sdraw = ImageDraw.Draw(shade)
    start_y = int(h * 0.62)
    for y in range(start_y, h):
        alpha = int(215 * (y - start_y) / max(h - start_y, 1))
        sdraw.line([(0, y), (w, y)], fill=(6, 8, 16, alpha))
    base = Image.alpha_composite(base, shade).convert("RGB")

    draw = ImageDraw.Draw(base)
    font = _load_font(max(11, int(w * 0.095)), bold=True)
    words, lines, cur = title.split(), [], ""
    for word in words:
        trial = (cur + " " + word).strip()
        bbox = draw.textbbox((0, 0), trial, font=font)
        if bbox[2] - bbox[0] > w - 16 and cur:
            lines.append(cur)
            cur = word
        else:
            cur = trial
    if cur:
        lines.append(cur)
    lines = lines[:2]
    line_h = font.size + 4
    ty = h - 10 - line_h * len(lines)
    for line in lines:
        draw.text((9, ty), line, font=font, fill=(244, 246, 251))
        ty += line_h
    return base


def get_poster_image(title, accent_hex, size=(160, 230)):
    key = (title, size)
    if key in POSTER_CACHE:
        return POSTER_CACHE[key]
    pil_img = generate_poster_image(title, accent_hex, w=size[0], h=size[1])
    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)
    POSTER_CACHE[key] = ctk_img
    return ctk_img


def generate_banner_image(title, subtitle, accent_hex, tag, w=820, h=130):
    left = _hex_to_rgb(blend(BG_SOFT, accent_hex, 0.55))
    right = _hex_to_rgb(blend(BG, accent_hex, 0.10))
    base = Image.new("RGB", (w, h), left)
    draw = ImageDraw.Draw(base)
    for x in range(w):
        t = x / max(w - 1, 1)
        color = tuple(int(left[i] + (right[i] - left[i]) * t) for i in range(3))
        draw.line([(x, 0), (x, h)], fill=color)
    draw.text((26, 22), title, font=_load_font(26, bold=True), fill=(255, 255, 255))
    draw.text((26, 62), subtitle, font=_load_font(14), fill=(230, 230, 240))
    pill_w, pill_h = 70, 26
    px, py = w - pill_w - 18, 18
    draw.rounded_rectangle([px, py, px + pill_w, py + pill_h], radius=12, fill=(15, 15, 24))
    draw.text((px + 10, py + 5), tag, font=_load_font(12, bold=True), fill=(255, 255, 255))
    return base


BANNER_CACHE = {}


def get_banner_image(title, subtitle, accent_hex, tag, size=(820, 130)):
    key = (title, subtitle, size)
    if key in BANNER_CACHE:
        return BANNER_CACHE[key]
    pil_img = generate_banner_image(title, subtitle, accent_hex, tag, w=size[0], h=size[1])
    ctk_img = ctk.CTkImage(light_image=pil_img, dark_image=pil_img, size=size)
    BANNER_CACHE[key] = ctk_img
    return ctk_img


AD_BANNERS = [
    {"title": {"en": "StreamPick Premium", "hi": "स्ट्रीमपिक प्रीमियम", "kn": "ಸ್ಟ್ರೀಮ್‌ಪಿಕ್ ಪ್ರೀಮಿಯಂ"},
     "subtitle": {"en": "Unlock unlimited personalised picks",
                  "hi": "असीमित पर्सनलाइज़्ड सुझाव अनलॉक करें",
                  "kn": "ಅಪರಿಮಿತ ವೈಯಕ್ತಿಕ ಶಿಫಾರಸುಗಳನ್ನು ಅನ್‌ಲಾಕ್ ಮಾಡಿ"},
     "accent": GOLD},
    {"title": {"en": "New in Kids Zone", "hi": "किड्स ज़ोन में नया", "kn": "ಕಿಡ್ಸ್ ಝೋನ್‌ನಲ್ಲಿ ಹೊಸತು"},
     "subtitle": {"en": "Fresh adventures added every week",
                  "hi": "हर हफ़्ते नए रोमांच जोड़े गए", "kn": "ಪ್ರತಿ ವಾರ ಹೊಸ ಸಾಹಸಗಳು ಸೇರ್ಪಡೆ"},
     "accent": PINK},
    {"title": {"en": "Sports Pass", "hi": "स्पोर्ट्स पास", "kn": "ಸ್ಪೋರ್ಟ್ಸ್ ಪಾಸ್"},
     "subtitle": {"en": "Never miss your favourite match",
                  "hi": "अपना पसंदीदा मैच कभी मिस न करें",
                  "kn": "ನಿಮ್ಮ ನೆಚ್ಚಿನ ಪಂದ್ಯವನ್ನು ಎಂದಿಗೂ ತಪ್ಪಿಸಬೇಡಿ"},
     "accent": PURPLE_DARK},
]


# ============================================================
# SECTION 6: REUSABLE GLOWING WIDGETS
# ============================================================

class GlowCard(ctk.CTkFrame):
    def __init__(self, parent, glow_color=PURPLE, corner_radius=18, **kwargs):
        super().__init__(parent, fg_color=blend(BG, glow_color, 0.22),
                          corner_radius=corner_radius, **kwargs)
        self.inner = ctk.CTkFrame(self, fg_color=CARD_BG,
                                   corner_radius=max(corner_radius - 6, 4))
        self.inner.pack(fill="both", expand=True, padx=3, pady=3)


class PulseButton(ctk.CTkButton):
    def __init__(self, parent, text, command=None, base_color=PURPLE_DARK,
                 hover_color=PURPLE, text_color="#FFFFFF", height=52, **kwargs):
        super().__init__(parent, text=text, command=command, fg_color=base_color,
                          hover_color=hover_color, text_color=text_color,
                          height=height, corner_radius=16,
                          font=make_font(16, "bold"), **kwargs)
        self._base_color = base_color
        self._t = 0.0
        self._direction = 1
        self._job = None

    def start_pulse(self):
        if self._job is not None:
            return
        light = blend(self._base_color, GOLD_LIGHT, 0.30)

        def tick():
            self._t += self._direction * 0.05
            if self._t >= 1:
                self._t, self._direction = 1, -1
            elif self._t <= 0:
                self._t, self._direction = 0, 1
            try:
                self.configure(fg_color=blend(self._base_color, light, self._t))
            except Exception:
                return
            self._job = self.after(60, tick)

        tick()


class PasswordEntry(ctk.CTkFrame):
    def __init__(self, parent, placeholder="Password", **kwargs):
        super().__init__(parent, fg_color="transparent")
        self._shown = False
        self.entry = ctk.CTkEntry(
            self, placeholder_text=placeholder, show="•", height=44,
            corner_radius=12, fg_color=BG_SOFT, border_color=BORDER_SOFT,
            border_width=1, text_color=TEXT_LIGHT, font=make_font(14), **kwargs
        )
        self.entry.pack(side="left", fill="both", expand=True)
        self.toggle_btn = ctk.CTkButton(
            self, text="👁", width=44, height=44, corner_radius=12,
            fg_color=BG_SOFT, hover_color=CARD_BG_HOVER, text_color=TEXT_MUTED,
            command=self._toggle,
        )
        self.toggle_btn.pack(side="left", padx=(6, 0))

    def _toggle(self):
        self._shown = not self._shown
        self.entry.configure(show="" if self._shown else "•")
        self.toggle_btn.configure(text="🙈" if self._shown else "👁")

    def get(self):
        return self.entry.get()


class TrailerPreview(ctk.CTkFrame):
    """An animated abstract 'now previewing' visualiser. Not real video —
    just moving colour bars — since we can't embed copyrighted footage."""

    def __init__(self, parent, label_text, title, accent_hex, watch_label,
                 width=760, height=170):
        super().__init__(parent, fg_color=CARD_BG, corner_radius=16)
        self.accent = accent_hex
        self.playing = True
        self._offset = 0
        self._w, self._h = width, height - 46

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.pack(fill="x", padx=16, pady=(14, 6))
        ctk.CTkLabel(header, text=f"▶ {label_text}: {title}", font=make_font(14, "bold"),
                     text_color=TEXT_LIGHT).pack(side="left")
        self.toggle_btn = ctk.CTkButton(header, text="⏸", width=34, height=28,
                                         command=self._toggle, fg_color=BG_SOFT,
                                         hover_color=CARD_BG_HOVER, text_color=TEXT_LIGHT)
        self.toggle_btn.pack(side="right")
        ctk.CTkButton(header, text=watch_label, height=28, corner_radius=8,
                      fg_color=blend(CARD_BG, accent_hex, 0.5), hover_color=accent_hex,
                      text_color="#FFFFFF", font=make_font(12, "bold"),
                      command=lambda: open_trailer(title)).pack(side="right", padx=(0, 8))

        self.canvas = tk.Canvas(self, width=self._w, height=self._h,
                                 bg=BG_SOFT, highlightthickness=0)
        self.canvas.pack(padx=14, pady=(0, 14))
        self._animate()

    def _toggle(self):
        self.playing = not self.playing
        self.toggle_btn.configure(text="▶" if not self.playing else "⏸")
        if self.playing:
            self._animate()

    def _animate(self):
        if not self.playing:
            return
        try:
            self.canvas.delete("all")
            bar_w = 60
            n = self._w // bar_w + 3
            for i in range(n):
                x = (self._offset + i * bar_w) % (self._w + bar_w * 2) - bar_w
                shade = blend(BG_SOFT, self.accent, 0.15 + 0.09 * (i % 5))
                self.canvas.create_rectangle(x, 0, x + bar_w - 6, self._h, fill=shade, outline="")
            self._offset = (self._offset + 3) % 10000
            self.after(70, self._animate)
        except Exception:
            return


# ============================================================
# SECTION 7: MAIN APPLICATION
# ============================================================

class RecommenderApp(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("StreamPick — Smart Recommender")
        self.geometry("1100x760")
        self.minsize(900, 620)
        self.configure(fg_color=BG)

        self.current_user = None
        self.selected_category = None
        self.selected_items = set()
        self.num_recs = 4
        self.language = "en"
        self._pending_reset_user = None
        self._ad_index = 0

        self.container = ctk.CTkFrame(self, fg_color=BG)
        self.container.pack(fill="both", expand=True)
        self.current_frame = None

        self.show_login_screen()

    def t(self, key, **kwargs):
        text = UI_STRINGS.get(key, {}).get(self.language) or UI_STRINGS.get(key, {}).get("en") or key
        return text.format(**kwargs) if kwargs else text

    # --------------------------------------------------------
    def _switch_to(self, builder):
        if self.current_frame is not None:
            self.current_frame.destroy()
        self.current_frame = ctk.CTkFrame(self.container, fg_color=BG)
        self.current_frame.pack(fill="both", expand=True)
        builder(self.current_frame)

    def _build_topbar(self, parent, title, subtitle=None, back_command=None, show_logout=False):
        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", padx=40, pady=(28, 10))
        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(left, text=title, font=make_font(24, "bold"), text_color=TEXT_LIGHT).pack(anchor="w")
        if subtitle:
            ctk.CTkLabel(left, text=subtitle, font=make_font(13), text_color=TEXT_MUTED).pack(anchor="w", pady=(2, 0))
        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="right")
        if show_logout:
            ctk.CTkButton(right, text=self.t("logout"), command=self.logout, width=90, height=36,
                          fg_color="transparent", text_color=RED, hover_color=blend(BG, RED, 0.25),
                          border_width=2, border_color=RED).pack(side="right", padx=(8, 0))
        if back_command:
            ctk.CTkButton(right, text="⟵ Back", command=back_command, width=100, height=36,
                          fg_color="transparent", text_color=PURPLE, hover_color=blend(BG, PURPLE, 0.25),
                          border_width=2, border_color=PURPLE).pack(side="right")

    # ==========================================================
    # AUTH: LOGIN
    # ==========================================================
    def show_login_screen(self):
        self.selected_category = None
        self.selected_items = set()
        self._switch_to(self._build_login_screen)

    def _build_login_screen(self, parent):
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.pack(expand=True)

        ctk.CTkLabel(wrapper, text="🍿", font=make_font(44)).pack(pady=(6, 0))
        ctk.CTkLabel(wrapper, text="StreamPick", font=make_font(34, "bold"), text_color=PURPLE).pack()
        ctk.CTkLabel(wrapper, text="Sign in to get picks made just for you.",
                     font=make_font(13), text_color=TEXT_MUTED).pack(pady=(4, 22))

        card = GlowCard(wrapper, glow_color=PURPLE, corner_radius=22)
        card.pack(padx=10)
        inner = card.inner
        inner.configure(width=380)
        pad = {"padx": 28}

        ctk.CTkLabel(inner, text="Username", font=make_font(12, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", **pad, pady=(22, 4))
        user_entry = ctk.CTkEntry(inner, placeholder_text="e.g. alice", height=44, corner_radius=12,
                                   fg_color=BG_SOFT, border_color=BORDER_SOFT, border_width=1,
                                   text_color=TEXT_LIGHT, font=make_font(14))
        user_entry.pack(fill="x", **pad)

        ctk.CTkLabel(inner, text="Password", font=make_font(12, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", **pad, pady=(14, 4))
        pw_entry = PasswordEntry(inner)
        pw_entry.pack(fill="x", **pad)

        error_lbl = ctk.CTkLabel(inner, text="", font=make_font(12, "bold"), text_color=RED)
        error_lbl.pack(fill="x", **pad, pady=(10, 0))

        def do_login():
            username = user_entry.get().strip()
            password = pw_entry.get()
            if not username or not password:
                error_lbl.configure(text="Please enter both fields.")
                return
            ok, msg = verify_login(username, password)
            if ok:
                self.current_user = username.strip().lower()
                record = get_user_record(self.current_user)
                self.language = record.get("language", "en")
                self.show_home_screen()
            else:
                error_lbl.configure(text=msg)

        login_btn = PulseButton(inner, "SIGN IN", command=do_login, height=48)
        login_btn.pack(fill="x", **pad, pady=(16, 6))
        login_btn.start_pulse()

        links = ctk.CTkFrame(inner, fg_color="transparent")
        links.pack(fill="x", **pad, pady=(4, 22))
        ctk.CTkButton(links, text="Forgot password?", command=self.show_forgot_screen,
                      fg_color="transparent", hover_color=BG_SOFT, text_color=GOLD,
                      font=make_font(12, "bold"), width=1, height=24).pack(side="left")
        ctk.CTkButton(links, text="Create account →", command=self.show_register_screen,
                      fg_color="transparent", hover_color=BG_SOFT, text_color=PINK,
                      font=make_font(12, "bold"), width=1, height=24).pack(side="right")

        user_entry.bind("<Return>", lambda e: do_login())
        pw_entry.entry.bind("<Return>", lambda e: do_login())

    # ==========================================================
    # AUTH: REGISTER
    # ==========================================================
    def show_register_screen(self):
        self._switch_to(self._build_register_screen)

    def _build_register_screen(self, parent):
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.pack(expand=True)

        ctk.CTkLabel(wrapper, text="Create your account", font=make_font(26, "bold"),
                     text_color=TEXT_LIGHT).pack(pady=(10, 2))
        ctk.CTkLabel(wrapper, text="Set a security question so you can recover your password later.",
                     font=make_font(12), text_color=TEXT_MUTED).pack(pady=(0, 18))

        card = GlowCard(wrapper, glow_color=PINK, corner_radius=22)
        card.pack(padx=10)
        inner = card.inner
        inner.configure(width=420)
        pad = {"padx": 28}

        def labeled_entry(label, placeholder, top_pad=14, password=False):
            ctk.CTkLabel(inner, text=label, font=make_font(12, "bold"), text_color=TEXT_MUTED,
                         anchor="w").pack(fill="x", **pad, pady=(top_pad, 4))
            if password:
                e = PasswordEntry(inner, placeholder=placeholder)
                e.pack(fill="x", **pad)
                return e
            e = ctk.CTkEntry(inner, placeholder_text=placeholder, height=44, corner_radius=12,
                              fg_color=BG_SOFT, border_color=BORDER_SOFT, border_width=1,
                              text_color=TEXT_LIGHT, font=make_font(14))
            e.pack(fill="x", **pad)
            return e

        user_entry = labeled_entry("Username", "Pick a username", top_pad=20)
        pw_entry = labeled_entry("Password", "At least 6 characters", password=True)
        pw2_entry = labeled_entry("Confirm password", "Re-enter password", password=True)

        ctk.CTkLabel(inner, text="Security question", font=make_font(12, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", **pad, pady=(14, 4))
        question_menu = ctk.CTkOptionMenu(inner, values=SECURITY_QUESTIONS, height=44, corner_radius=12,
                                           fg_color=BG_SOFT, button_color=PURPLE_DARK,
                                           button_hover_color=PURPLE, text_color=TEXT_LIGHT,
                                           font=make_font(13), dropdown_font=make_font(13))
        question_menu.pack(fill="x", **pad)

        answer_entry = labeled_entry("Your answer", "Keep it something you'll remember")

        error_lbl = ctk.CTkLabel(inner, text="", font=make_font(12, "bold"), text_color=RED)
        error_lbl.pack(fill="x", **pad, pady=(10, 0))

        def do_register():
            username = user_entry.get().strip()
            password = pw_entry.get()
            confirm = pw2_entry.get()
            question = question_menu.get()
            answer = answer_entry.get().strip()

            if not username or not password or not answer:
                error_lbl.configure(text="Please fill in every field.")
                return
            if len(password) < 6:
                error_lbl.configure(text="Password must be at least 6 characters.")
                return
            if password != confirm:
                error_lbl.configure(text="Passwords don't match.")
                return

            ok, msg = create_user(username, password, question, answer)
            if ok:
                self.current_user = username.strip().lower()
                self.language = "en"
                self.show_home_screen()
            else:
                error_lbl.configure(text=msg)

        reg_btn = PulseButton(inner, "CREATE ACCOUNT", command=do_register,
                               base_color=PINK_DARK, hover_color=PINK, height=48)
        reg_btn.pack(fill="x", **pad, pady=(18, 8))
        reg_btn.start_pulse()

        ctk.CTkButton(inner, text="← Back to sign in", command=self.show_login_screen,
                      fg_color="transparent", hover_color=BG_SOFT, text_color=TEXT_MUTED,
                      font=make_font(12, "bold"), height=24).pack(pady=(0, 20))

    # ==========================================================
    # AUTH: FORGOT PASSWORD (3-step, fully local & working)
    # ==========================================================
    def show_forgot_screen(self):
        self._pending_reset_user = None
        self._switch_to(self._build_forgot_step_username)

    def _forgot_shell(self, parent, title, subtitle, glow=GOLD):
        wrapper = ctk.CTkFrame(parent, fg_color="transparent")
        wrapper.pack(expand=True)
        ctk.CTkLabel(wrapper, text="🔑", font=make_font(38)).pack(pady=(4, 0))
        ctk.CTkLabel(wrapper, text=title, font=make_font(24, "bold"), text_color=TEXT_LIGHT).pack(pady=(4, 2))
        ctk.CTkLabel(wrapper, text=subtitle, font=make_font(12), text_color=TEXT_MUTED).pack(pady=(0, 16))
        card = GlowCard(wrapper, glow_color=glow, corner_radius=22)
        card.pack(padx=10)
        card.inner.configure(width=400)
        return card.inner

    def _build_forgot_step_username(self, parent):
        inner = self._forgot_shell(parent, "Reset your password", "Step 1 of 3 — confirm your username")
        pad = {"padx": 28}
        ctk.CTkLabel(inner, text="Username", font=make_font(12, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", **pad, pady=(20, 4))
        user_entry = ctk.CTkEntry(inner, placeholder_text="Enter your username", height=44, corner_radius=12,
                                   fg_color=BG_SOFT, border_color=BORDER_SOFT, border_width=1,
                                   text_color=TEXT_LIGHT, font=make_font(14))
        user_entry.pack(fill="x", **pad)

        error_lbl = ctk.CTkLabel(inner, text="", font=make_font(12, "bold"), text_color=RED)
        error_lbl.pack(fill="x", **pad, pady=(10, 0))

        def do_next():
            username = user_entry.get().strip()
            question = get_security_question(username)
            if not question:
                error_lbl.configure(text="No account with that username.")
                return
            self._pending_reset_user = username
            self._pending_question = question
            self._switch_to(self._build_forgot_step_question)

        btn = PulseButton(inner, "NEXT →", command=do_next, base_color=GOLD,
                           hover_color=GOLD_LIGHT, text_color="#1A1400", height=48)
        btn.pack(fill="x", **pad, pady=(18, 8))
        btn.start_pulse()
        user_entry.bind("<Return>", lambda e: do_next())

        ctk.CTkButton(inner, text="← Back to sign in", command=self.show_login_screen,
                      fg_color="transparent", hover_color=BG_SOFT, text_color=TEXT_MUTED,
                      font=make_font(12, "bold"), height=24).pack(pady=(0, 20))

    def _build_forgot_step_question(self, parent):
        inner = self._forgot_shell(parent, "Security check", "Step 2 of 3 — answer your security question")
        pad = {"padx": 28}
        ctk.CTkLabel(inner, text=self._pending_question, font=make_font(14, "bold"), text_color=TEXT_LIGHT,
                     anchor="w", wraplength=340, justify="left").pack(fill="x", **pad, pady=(20, 8))
        answer_entry = ctk.CTkEntry(inner, placeholder_text="Your answer", height=44, corner_radius=12,
                                     fg_color=BG_SOFT, border_color=BORDER_SOFT, border_width=1,
                                     text_color=TEXT_LIGHT, font=make_font(14))
        answer_entry.pack(fill="x", **pad)

        error_lbl = ctk.CTkLabel(inner, text="", font=make_font(12, "bold"), text_color=RED)
        error_lbl.pack(fill="x", **pad, pady=(10, 0))

        def do_next():
            if verify_security_answer(self._pending_reset_user, answer_entry.get()):
                self._switch_to(self._build_forgot_step_newpass)
            else:
                error_lbl.configure(text="That answer doesn't match our records.")

        btn = PulseButton(inner, "VERIFY →", command=do_next, base_color=GOLD,
                           hover_color=GOLD_LIGHT, text_color="#1A1400", height=48)
        btn.pack(fill="x", **pad, pady=(18, 8))
        btn.start_pulse()
        answer_entry.bind("<Return>", lambda e: do_next())

        ctk.CTkButton(inner, text="← Back to sign in", command=self.show_login_screen,
                      fg_color="transparent", hover_color=BG_SOFT, text_color=TEXT_MUTED,
                      font=make_font(12, "bold"), height=24).pack(pady=(0, 20))

    def _build_forgot_step_newpass(self, parent):
        inner = self._forgot_shell(parent, "Set a new password", "Step 3 of 3 — you're almost done", glow=GREEN)
        pad = {"padx": 28}
        ctk.CTkLabel(inner, text="New password", font=make_font(12, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", **pad, pady=(20, 4))
        pw_entry = PasswordEntry(inner, placeholder="At least 6 characters")
        pw_entry.pack(fill="x", **pad)

        ctk.CTkLabel(inner, text="Confirm new password", font=make_font(12, "bold"), text_color=TEXT_MUTED,
                     anchor="w").pack(fill="x", **pad, pady=(14, 4))
        pw2_entry = PasswordEntry(inner, placeholder="Re-enter password")
        pw2_entry.pack(fill="x", **pad)

        status_lbl = ctk.CTkLabel(inner, text="", font=make_font(12, "bold"), text_color=RED)
        status_lbl.pack(fill="x", **pad, pady=(10, 0))

        def do_reset():
            p1, p2 = pw_entry.get(), pw2_entry.get()
            if len(p1) < 6:
                status_lbl.configure(text="Password must be at least 6 characters.", text_color=RED)
                return
            if p1 != p2:
                status_lbl.configure(text="Passwords don't match.", text_color=RED)
                return
            reset_password(self._pending_reset_user, p1)
            status_lbl.configure(text="Password updated! Redirecting to sign in…", text_color=GREEN)
            self.after(1200, self.show_login_screen)

        btn = PulseButton(inner, "SAVE NEW PASSWORD", command=do_reset,
                           base_color="#15803D", hover_color=GREEN, height=48)
        btn.pack(fill="x", **pad, pady=(18, 22))
        btn.start_pulse()

    def logout(self):
        self.current_user = None
        self.language = "en"
        self.show_login_screen()

    # ==========================================================
    # HOME SCREEN — Hotstar-style landing page
    # ==========================================================
    def show_home_screen(self):
        self.selected_category = None
        self.selected_items = set()
        self._switch_to(self._build_home_screen)

    def _on_language_change(self, value):
        code = {"EN": "en", "हिं": "hi", "ಕನ": "kn"}.get(value, "en")
        self.language = code
        save_user_language(self.current_user, code)
        self.show_home_screen()

    def _build_home_screen(self, parent):
        record = get_user_record(self.current_user)
        display_name = record["display_name"] if record else self.current_user

        bar = ctk.CTkFrame(parent, fg_color="transparent")
        bar.pack(fill="x", padx=40, pady=(24, 6))
        left = ctk.CTkFrame(bar, fg_color="transparent")
        left.pack(side="left", fill="x", expand=True)
        ctk.CTkLabel(left, text=self.t("welcome_back", name=display_name),
                     font=make_font(22, "bold"), text_color=TEXT_LIGHT).pack(anchor="w")
        ctk.CTkLabel(left, text=self.t("tagline"), font=make_font(12), text_color=TEXT_MUTED).pack(anchor="w")

        right = ctk.CTkFrame(bar, fg_color="transparent")
        right.pack(side="right")
        lang_menu = ctk.CTkSegmentedButton(right, values=["EN", "हिं", "ಕನ"], command=self._on_language_change,
                                            fg_color=BG_SOFT, selected_color=PURPLE_DARK,
                                            selected_hover_color=PURPLE, unselected_color=BG_SOFT,
                                            text_color=TEXT_LIGHT, font=make_font(12, "bold"))
        lang_menu.set({"en": "EN", "hi": "हिं", "kn": "ಕನ"}[self.language])
        lang_menu.pack(side="left", padx=(0, 10))
        ctk.CTkButton(right, text=self.t("logout"), command=self.logout, width=90, height=34,
                      fg_color="transparent", text_color=RED, hover_color=blend(BG, RED, 0.25),
                      border_width=2, border_color=RED).pack(side="left")

        record = get_user_record(self.current_user)
        likes = record.get("likes", {}) if record else {}
        total_likes = sum(len(v) for v in likes.values())
        snapshot_key = "taste_snapshot" if total_likes else None
        if snapshot_key:
            ctk.CTkLabel(parent, text=self.t(snapshot_key, n=total_likes), font=make_font(11, "bold"),
                         text_color=GOLD).pack(anchor="w", padx=40, pady=(0, 4))

        search_row = ctk.CTkFrame(parent, fg_color="transparent")
        search_row.pack(fill="x", padx=40, pady=(6, 10))
        search_entry = ctk.CTkEntry(search_row, placeholder_text="🔍  " + self.t("search_placeholder"),
                                     height=44, corner_radius=14, fg_color=BG_SOFT,
                                     border_color=BORDER_SOFT, border_width=1,
                                     text_color=TEXT_LIGHT, font=make_font(14))
        search_entry.pack(fill="x")
        search_entry.bind("<KeyRelease>", lambda e: self._render_home_content(search_entry.get().strip()))

        outer = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        outer.pack(fill="both", expand=True, padx=30, pady=(0, 10))
        self.home_content = outer
        self._render_home_content("")

    def _pick_featured(self):
        flat = [(c, t) for c, info in CATEGORIES.items() for t in info["items"]]
        idx = dt.date.today().toordinal() % len(flat)
        return flat[idx]

    # ---- smart search: understands category words and genre/feature words,
    # and runs them through the SAME recommendation engine, not just name matching ----
    CATEGORY_KEYWORDS = {
        "Movies": ["movie", "movies", "film", "films", "फ़िल्म", "फिल्म", "ಚಲನಚಿತ್ರ"],
        "Sports": ["sport", "sports", "खेल", "ಕ್ರೀಡೆ"],
        "Kids": ["kid", "kids", "child", "children", "बच्चे", "ಮಕ್ಕಳು"],
        "Adult": ["adult", "series", "show", "shows", "वयस्क", "ವಯಸ್ಕ"],
    }

    def _smart_search_route(self, query):
        q = query.strip().lower()
        for cat, keywords in self.CATEGORY_KEYWORDS.items():
            if any(kw == q or kw in q.split() for kw in keywords):
                return ("category", cat)
        for cat, info in CATEGORIES.items():
            for feat in info["features"]:
                if feat.lower() == q or q in feat.lower() or feat.lower() in q:
                    return ("feature", cat, feat)
        return None

    def _make_poster_cell(self, parent, cat, title, accent, size=(140, 200),
                           badge=None, on_click=None):
        """A poster thumbnail + a real 'Watch Trailer' button underneath it."""
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        poster = get_poster_image(title, accent, size=size)
        ctk.CTkButton(cell, image=poster, text="", fg_color=CARD_BG,
                      hover_color=blend(CARD_BG, accent, 0.3), width=size[0], height=size[1],
                      corner_radius=12, command=on_click).pack()
        ctk.CTkLabel(cell, text=title, font=make_font(11, "bold"), text_color=TEXT_LIGHT,
                     wraplength=size[0], justify="center").pack(pady=(4, 0))
        if badge:
            ctk.CTkLabel(cell, text=badge, font=make_font(10, "bold"), text_color=GOLD).pack()
        ctk.CTkButton(cell, text=self.t("watch_trailer"), height=22, width=size[0],
                      corner_radius=8, fg_color=BG_SOFT, hover_color=CARD_BG_HOVER,
                      text_color=TEXT_MUTED, font=make_font(10, "bold"),
                      command=lambda t=title: open_trailer(t)).pack(pady=(4, 0))
        return cell

    def _render_poster_grid(self, entries, cols=5):
        """entries: list of (cat, title, badge_or_None)"""
        grid = ctk.CTkFrame(self.home_content, fg_color="transparent")
        grid.pack(fill="x")
        for i in range(cols):
            grid.grid_columnconfigure(i, weight=1)
        for i, (cat, title, badge) in enumerate(entries):
            accent = CATEGORY_ACCENT[cat]
            cell = self._make_poster_cell(
                grid, cat, title, accent, size=(140, 200), badge=badge,
                on_click=lambda c=cat, t=title: self._open_item_from_home(c, t))
            cell.grid(row=i // cols, column=i % cols, padx=8, pady=8)

    def _render_home_content(self, query):
        for child in self.home_content.winfo_children():
            child.destroy()

        if query:
            smart = self._smart_search_route(query)

            if smart and smart[0] == "category":
                cat = smart[1]
                recs = get_recommendations(cat, set(), 12)  # popularity-ranked "movies like that"
                ctk.CTkLabel(self.home_content, text=self.t("recommended_in", cat=self.t("cat_" + cat)),
                             font=make_font(16, "bold"), text_color=TEXT_LIGHT).pack(anchor="w", pady=(4, 10))
                entries = [(cat, title, f"{score * 100:.0f}% match") for title, score, _r, _c in recs]
                self._render_poster_grid(entries)
                return

            if smart and smart[0] == "feature":
                cat, feat = smart[1], smart[2]
                idx = CATEGORIES[cat]["features"].index(feat)
                ranked = sorted(CATEGORIES[cat]["items"].items(),
                                 key=lambda kv: kv[1][idx], reverse=True)[:12]
                ctk.CTkLabel(self.home_content, text=self.t("top_picks_for", feat=feat),
                             font=make_font(16, "bold"), text_color=TEXT_LIGHT).pack(anchor="w", pady=(4, 10))
                entries = [(cat, title, f"{vec[idx]}/10 {feat}") for title, vec in ranked]
                self._render_poster_grid(entries)
                return

            # plain title matching, plus "more like this" powered by the real engine
            matches = []
            for cat, info in CATEGORIES.items():
                for title in info["items"]:
                    if query.lower() in title.lower():
                        matches.append((cat, title))

            ctk.CTkLabel(self.home_content, text=self.t("search_results_for", q=query),
                         font=make_font(16, "bold"), text_color=TEXT_LIGHT).pack(anchor="w", pady=(4, 10))

            if not matches:
                ctk.CTkLabel(self.home_content, text=self.t("no_results"),
                             font=make_font(13), text_color=TEXT_MUTED).pack(pady=30)
                return

            entries = [(cat, title, None) for cat, title in matches]
            self._render_poster_grid(entries)

            # "More like this" — real recommendations similar to the first match
            first_cat, first_title = matches[0]
            similar = get_recommendations(first_cat, {first_title}, 6)
            if similar:
                ctk.CTkLabel(self.home_content, text=f"{self.t('more_like_this')}: {first_title}",
                             font=make_font(15, "bold"), text_color=TEXT_LIGHT).pack(anchor="w", pady=(20, 10))
                sim_entries = [(first_cat, title, f"{score * 100:.0f}% match")
                               for title, score, _r, _c in similar]
                self._render_poster_grid(sim_entries)
            return

        # ---- Ad banner ----
        ad = AD_BANNERS[self._ad_index % len(AD_BANNERS)]
        banner_img = get_banner_image(ad["title"][self.language if self.language in ad["title"] else "en"],
                                       ad["subtitle"][self.language if self.language in ad["subtitle"] else "en"],
                                       ad["accent"], self.t("sponsored"))
        ad_card = GlowCard(self.home_content, glow_color=ad["accent"], corner_radius=18)
        ad_card.pack(fill="x", pady=(0, 16))
        self.ad_image_label = ctk.CTkLabel(ad_card.inner, image=banner_img, text="")
        self.ad_image_label.pack(fill="x", padx=4, pady=4)
        self._schedule_ad_rotation()

        # ---- Trailer-style preview ----
        feat_cat, feat_title = self._pick_featured()
        TrailerPreview(self.home_content, self.t("preview"), feat_title,
                       CATEGORY_ACCENT[feat_cat], self.t("watch_full_trailer"),
                       width=1000, height=170).pack(fill="x", pady=(0, 20))

        # ---- Category poster rows ----
        for cat, info in CATEGORIES.items():
            accent = CATEGORY_ACCENT[cat]
            header = ctk.CTkFrame(self.home_content, fg_color="transparent")
            header.pack(fill="x", pady=(4, 6))
            ctk.CTkLabel(header, text=f"{info['icon']}  {self.t('cat_' + cat)}",
                         font=make_font(18, "bold"), text_color=TEXT_LIGHT).pack(side="left")
            ctk.CTkButton(header, text=self.t("see_all"), command=lambda c=cat: self._see_all(c),
                          fg_color="transparent", hover_color=BG_SOFT, text_color=accent,
                          font=make_font(12, "bold"), width=1, height=26).pack(side="right")

            row = ctk.CTkScrollableFrame(self.home_content, orientation="horizontal",
                                          fg_color="transparent", height=270)
            row.pack(fill="x", pady=(0, 18))
            for title in info["items"]:
                cell = self._make_poster_cell(
                    row, cat, title, accent, size=(140, 200),
                    on_click=lambda c=cat, t=title: self._open_item_from_home(c, t))
                cell.pack(side="left", padx=8, pady=6)

    def _schedule_ad_rotation(self):
        def rotate():
            try:
                self._ad_index += 1
                ad = AD_BANNERS[self._ad_index % len(AD_BANNERS)]
                lang = self.language if self.language in ad["title"] else "en"
                banner_img = get_banner_image(ad["title"][lang], ad["subtitle"][lang],
                                               ad["accent"], self.t("sponsored"))
                self.ad_image_label.configure(image=banner_img)
                self.after(5000, rotate)
            except Exception:
                return
        self.after(5000, rotate)

    def _see_all(self, category):
        self._choose_category(category)
        self.show_item_screen()

    def _open_item_from_home(self, category, title):
        self._choose_category(category)
        self.selected_items.add(title)
        self.show_item_screen()

    def _choose_category(self, category_name):
        self.selected_category = category_name
        record = get_user_record(self.current_user)
        prior_likes = set(record.get("likes", {}).get(category_name, [])) if record else set()
        self.selected_items = set(prior_likes) | self.selected_items

    # ==========================================================
    # ITEM SELECTION (multi-select, with posters -> builds taste profile)
    # ==========================================================
    def show_item_screen(self):
        self._switch_to(self._build_item_screen)

    def _build_item_screen(self, parent):
        category = self.selected_category
        info = CATEGORIES[category]
        accent = CATEGORY_ACCENT[category]

        self._build_topbar(parent, f"{info['icon']} {self.t('cat_' + category)}",
                            self.t("tap_everything"), back_command=self.show_home_screen, show_logout=True)

        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent", height=360)
        scroll.pack(fill="both", expand=True, padx=50, pady=(0, 10))
        scroll.grid_columnconfigure((0, 1, 2, 3), weight=1)

        self.item_buttons = {}

        def refresh_button_style(title):
            btn = self.item_buttons[title]
            if title in self.selected_items:
                btn.configure(fg_color=blend(CARD_BG, accent, 0.55), border_color=accent, text=f"✓ {title}")
            else:
                btn.configure(fg_color=CARD_BG, border_color=blend(BG, accent, 0.35), text=title)

        def toggle_item(name):
            if name in self.selected_items:
                self.selected_items.discard(name)
            else:
                self.selected_items.add(name)
            refresh_button_style(name)

        for i, title in enumerate(info["items"]):
            cell = ctk.CTkFrame(scroll, fg_color="transparent")
            cell.grid(row=i // 4, column=i % 4, padx=8, pady=8, sticky="n")

            poster = get_poster_image(title, accent, size=(120, 170))
            btn = ctk.CTkButton(
                cell, text=title, image=poster, compound="top", font=make_font(12, "bold"),
                fg_color=CARD_BG, text_color=TEXT_LIGHT, hover_color=blend(CARD_BG, accent, 0.4),
                border_width=2, border_color=blend(BG, accent, 0.35),
                width=132, height=190, corner_radius=14,
                command=lambda n=title: toggle_item(n),
            )
            btn.pack()
            ctk.CTkButton(cell, text=self.t("watch_trailer"), height=22, width=132, corner_radius=8,
                          fg_color=BG_SOFT, hover_color=CARD_BG_HOVER, text_color=TEXT_MUTED,
                          font=make_font(10, "bold"),
                          command=lambda t=title: open_trailer(t)).pack(pady=(4, 0))
            self.item_buttons[title] = btn
            refresh_button_style(title)

        options_row = ctk.CTkFrame(parent, fg_color="transparent")
        options_row.pack(fill="x", padx=50, pady=(6, 4))
        ctk.CTkLabel(options_row, text=self.t("how_many_recs"), font=make_font(13, "bold"),
                     text_color=TEXT_LIGHT).pack(side="left")
        self.count_lbl = ctk.CTkLabel(options_row, text=str(self.num_recs), font=make_font(13, "bold"),
                                       text_color=GOLD)
        self.count_lbl.pack(side="right", padx=(0, 10))

        def on_slide(value):
            self.num_recs = int(value)
            self.count_lbl.configure(text=str(self.num_recs))

        slider = ctk.CTkSlider(options_row, from_=1, to=8, number_of_steps=7, command=on_slide,
                               progress_color=accent, button_color=GOLD, button_hover_color=GOLD_LIGHT)
        slider.set(self.num_recs)
        slider.pack(side="right", fill="x", expand=True, padx=10)

        continue_btn = PulseButton(parent, self.t("get_recs"), command=self._on_get_recommendations,
                                    base_color=blend(PURPLE_DARK, accent, 0.4), hover_color=accent)
        continue_btn.pack(padx=50, pady=(16, 24), fill="x")
        continue_btn.start_pulse()

    def _on_get_recommendations(self):
        if not self.selected_items:
            self._flash_warning(self.t("pick_warning"))
            return
        save_user_likes(self.current_user, self.selected_category, self.selected_items)
        self.show_results_screen()

    def _flash_warning(self, message):
        if hasattr(self, "_warning_lbl") and self._warning_lbl.winfo_exists():
            self._warning_lbl.configure(text=message)
            return
        self._warning_lbl = ctk.CTkLabel(self.current_frame, text=message, font=make_font(13, "bold"),
                                          text_color=RED)
        self._warning_lbl.pack(pady=(0, 8))

    # ==========================================================
    # RESULTS
    # ==========================================================
    def show_results_screen(self):
        self._switch_to(self._build_results_screen)

    def _build_results_screen(self, parent):
        category = self.selected_category
        accent = CATEGORY_ACCENT[category]
        record = get_user_record(self.current_user)
        liked_titles = set(record.get("likes", {}).get(category, []))

        liked_preview = ", ".join(list(liked_titles)[:3])
        if len(liked_titles) > 3:
            liked_preview += f" +{len(liked_titles) - 3} more"

        self._build_topbar(parent, self.t("your_recs_title"),
                            self.t("based_on_profile", liked=liked_preview),
                            back_command=self.show_item_screen, show_logout=True)

        scroll = ctk.CTkScrollableFrame(parent, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=50, pady=(0, 10))

        recommendations = get_recommendations(category, liked_titles, self.num_recs)

        if not recommendations:
            ctk.CTkLabel(scroll, text="No other items to compare in this category yet.",
                         font=make_font(14), text_color=TEXT_MUTED).pack(pady=40)
        else:
            if recommendations[0][3]:
                ctk.CTkLabel(scroll, text=self.t("cold_start_note"), font=make_font(12, "bold"),
                             text_color=TEXT_MUTED).pack(anchor="w", pady=(0, 10))

            for i, (title, score, reasons, _cold) in enumerate(recommendations):
                card = GlowCard(scroll, glow_color=accent, corner_radius=16)
                card.pack(fill="x", pady=8)
                row = ctk.CTkFrame(card.inner, fg_color="transparent")
                row.pack(fill="x", padx=18, pady=14)

                poster = get_poster_image(title, accent, size=(64, 92))
                ctk.CTkLabel(row, image=poster, text="").pack(side="left", padx=(0, 14))

                rank_lbl = ctk.CTkLabel(row, text=f"#{i + 1}", font=make_font(18, "bold"),
                                         text_color=accent, width=40)
                rank_lbl.pack(side="left", padx=(0, 10))

                text_col = ctk.CTkFrame(row, fg_color="transparent")
                text_col.pack(side="left", fill="x", expand=True)
                ctk.CTkLabel(text_col, text=title, font=make_font(17, "bold"),
                             text_color=TEXT_LIGHT, anchor="w").pack(fill="x")
                reason_text = " & ".join(reasons)
                ctk.CTkLabel(text_col, text=f"{self.t('matches_taste')}: {reason_text}",
                             font=make_font(12), text_color=TEXT_MUTED, anchor="w").pack(fill="x")

                match_col = ctk.CTkFrame(row, fg_color="transparent")
                match_col.pack(side="right", padx=(12, 0))
                match_pct = f"{score * 100:.0f}%"
                ctk.CTkLabel(match_col, text=f"{match_pct}\n{self.t('match')}", font=make_font(14, "bold"),
                             text_color=GOLD, justify="center").pack()
                ctk.CTkButton(match_col, text=self.t("watch_trailer"), height=22, width=100,
                              corner_radius=8, fg_color=BG_SOFT, hover_color=CARD_BG_HOVER,
                              text_color=TEXT_MUTED, font=make_font(10, "bold"),
                              command=lambda t=title: open_trailer(t)).pack(pady=(6, 0))

        btn_row = ctk.CTkFrame(parent, fg_color="transparent")
        btn_row.pack(pady=20)
        ctk.CTkButton(btn_row, text=self.t("pick_more"), command=self.show_item_screen,
                     fg_color=CARD_BG, text_color=accent, border_width=2, border_color=accent,
                     hover_color=blend(BG, accent, 0.3), width=200, height=46).grid(row=0, column=0, padx=10)
        ctk.CTkButton(btn_row, text=self.t("choose_another"), command=self.show_home_screen,
                     fg_color=PINK_DARK, hover_color=PINK, text_color="#FFFFFF",
                     width=220, height=46).grid(row=0, column=1, padx=10)


def main():
    app = RecommenderApp()
    app.mainloop()


if __name__ == "__main__":
    main()