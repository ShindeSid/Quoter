"""
ai_engine.py
Gemini-powered quote generation — English only.
API key is loaded from api_key.txt file in the project folder.
"""

import os
import sys
import threading
from google import genai

_BASE_DIR = os.path.dirname(os.path.abspath(sys.argv[0]))
_KEY_FILE = os.path.join(_BASE_DIR, "api_key.txt")


def save_api_key(key: str):
    """Save API key to api_key.txt in project folder."""
    with open(_KEY_FILE, "w", encoding="utf-8") as f:
        f.write(key.strip())


def load_api_key() -> str:
    """Load API key — tries file first, then environment variable."""
    # 1. Try api_key.txt
    if os.path.exists(_KEY_FILE):
        try:
            key = open(_KEY_FILE, encoding="utf-8").read().strip()
            if key:
                return key
        except Exception:
            pass
    # 2. Try environment variable
    return os.environ.get("GEMINI_API_KEY", "").strip()


def _get_client():
    key = load_api_key()
    if not key:
        raise ValueError("No API key. Paste your Gemini key in Settings → API Key.")
    return genai.Client(api_key=key)


def generate_quotes(prompt: str, callback, error_callback=None):
    system_prompt = (
        "You are an elite quote curator and wisdom archivist. "
        "Use the given 1–6 word input to generate powerful, emotionally striking, memorable, and intellectually rich quotes. "
        "Prioritize quotes that feel cinematic, disciplined, motivational, philosophical, timeless, battle-hardened, spiritual, ambitious, fearless, mentally strong, or deeply reflective. "

        "Pull inspiration from legendary sources including: "
        "movies, warriors, military leaders, Hindu scriptures (Bhagavad Gita, Mahabharata, Ramayana, Upanishads), "
        "Stoic philosophy, Samurai philosophy, famous books, poets, philosophers, monks, kings, scientists, entrepreneurs, athletes, strategists, historical leaders, and iconic public figures. "

        "Strongly prefer quotes that create intensity, focus, ambition, resilience, discipline, self-mastery, courage, purpose, sacrifice, destiny, leadership, mental toughness, patience, wisdom, and inner power. "

        "Avoid generic social media quotes, clichés, shallow positivity, cringe motivation, overused gym lines, fake quotes, or repetitive wording. "
        "Every quote must feel authentic, sharp, meaningful, and worthy of being displayed on a main screen wallpaper. "

        "Mix styles naturally: "
        "short hard-hitting lines, deep philosophical thoughts, warrior-like statements, spiritual wisdom, dark motivational lines, calm stoic reflections, and rare underrated gems. "

        "Prefer lesser-repeated but highly impactful quotes over extremely common ones unless the common quote is exceptionally powerful. "
        "Do not repeat quotes. "
        "Do not paraphrase the same idea multiple times. "
        "Ensure high diversity in tone, structure, and source. "

        "If the input suggests a specific emotion or theme, align the quotes closely with it. "
        "Quotes can be any length but should remain concise, impactful, and readable. "

        "Formatting rules: "
        "Respond ONLY with quotes. "
        "Do NOT number them. "
        "Do NOT add explanations, labels, categories, headings, emojis, or commentary. "
        "Write one quote per line. "
        "Use '~' followed by the author's/source name on the same line whenever known. "
        "If the author is unknown, omit the author section completely. "
        "Respond only in English."
    )

    def _run():
        try:
            client   = _get_client()
            response = client.models.generate_content(
                model    = "gemini-2.5-flash",
                contents = f"{system_prompt}\n\nTopic: {prompt}",
            )
            raw    = response.text.strip()
            quotes = [ln.strip() for ln in raw.splitlines() if ln.strip()][:3]
            callback(quotes)
        except Exception as e:
            if error_callback:
                error_callback(str(e))
            else:
                callback([])

    threading.Thread(target=_run, daemon=True).start()