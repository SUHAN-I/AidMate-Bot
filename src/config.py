import os
from pathlib import Path
import streamlit as st

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "data.json"
CSS_FILE = BASE_DIR / "assets" / "styles.css"


def get_secret(key: str, default: str | None = None) -> str | None:
    """Safely read from Streamlit Secrets or env vars without crashing if secrets.toml is missing."""
    try:
        if key in st.secrets:
            val = st.secrets[key]
            if val is not None and str(val).strip():
                return str(val).strip()
    except Exception:
        pass
    env_val = os.environ.get(key)
    if env_val is not None and env_val.strip():
        return env_val.strip()
    return default


def get_api_key() -> str | None:
    return get_secret("api_key") or get_secret("GROQ_API_KEY")


def get_model_chain() -> list[str]:
    primary = get_secret("groq_model", "openai/gpt-oss-120b") or "openai/gpt-oss-120b"
    models = [primary]
    if "openai/gpt-oss-20b" not in models:
        models.append("openai/gpt-oss-20b")
    return models


VOICES = {
    "urdu": {
        "Uzma (Female • Pakistani)": "ur-PK-UzmaNeural",
        "Asad (Male • Pakistani)": "ur-PK-AsadNeural",
    },
    "english": {
        "Aria (Female • Warm)": "en-US-AriaNeural",
        "Guy (Male • Calm)": "en-US-GuyNeural",
    },
}

STOPWORDS = {
    "what", "to", "do", "if", "i", "get", "a", "an", "the", "is", "are",
    "how", "can", "you", "treat", "cure", "for", "of", "in", "on", "my",
    "me", "have", "got", "with", "which", "medicine", "apply", "take",
    "someone", "person", "mild", "help", "steps", "treatment", "due",
}
