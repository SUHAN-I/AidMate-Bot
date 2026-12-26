import io
import os
import re
import json
import string
from pathlib import Path
import streamlit as st
from groq import Groq
from gtts import gTTS
from langdetect import detect, DetectorFactory

DetectorFactory.seed = 0

# ========================== Config ==========================
st.set_page_config(
    page_title="AidMate Emergency First-Aid Assistant",
    layout="centered",
    page_icon="🩺",
)


def get_secret(key: str, default: str | None = None) -> str | None:
    """Safely read from st.secrets or environment variables without crashing if secrets.toml is missing."""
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


API_KEY = get_secret("api_key") or get_secret("GROQ_API_KEY")
PRIMARY_MODEL = get_secret("groq_model", "openai/gpt-oss-120b") or "openai/gpt-oss-120b"

FALLBACK_MODELS = [PRIMARY_MODEL]
if "openai/gpt-oss-20b" not in FALLBACK_MODELS:
    FALLBACK_MODELS.append("openai/gpt-oss-20b")

JSON_FILE = Path(__file__).resolve().parent / "data.json"
LOGO_URL = "https://aidmate-app.netlify.app/AidMate-removebg-preview.png"

STOPWORDS = {
    "what", "to", "do", "if", "i", "get", "a", "an", "the", "is", "are",
    "how", "can", "you", "treat", "cure", "for", "of", "in", "on", "my",
    "me", "have", "got", "with", "which", "medicine", "apply", "take",
    "someone", "person", "mild", "help", "steps", "treatment", "due",
}

# ========================== Load JSON ==========================
@st.cache_data
def load_json(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


try:
    data = load_json(str(JSON_FILE))
    json_load_error = None
except Exception as load_err:
    data = []
    json_load_error = str(load_err)


# ========================== Utility Functions ==========================
def detect_language(text: str) -> str:
    if re.search(r"[\u0600-\u06FF]", text):
        return "urdu"
    try:
        return "urdu" if detect(text) == "ur" else "english"
    except Exception:
        return "english"


def tokenize(text: str) -> set[str]:
    clean = text.lower().translate(str.maketrans("", "", string.punctuation))
    return {w for w in clean.split() if w not in STOPWORDS and len(w) > 1}


def search_json(query: str, top_k: int = 2) -> list[dict]:
    """Match query against tag and patterns in data.json, skipping blank responses."""
    q_lower = query.lower().strip()
    q_tokens = tokenize(query)
    scored = []

    for entry in data:
        responses = [r.strip() for r in entry.get("responses", []) if r and r.strip()]
        if not responses:
            continue

        tag = entry.get("tag", "")
        tag_lower = tag.lower().strip()
        patterns = entry.get("patterns", [])

        score = 0
        if tag_lower:
            if re.search(rf"\b{re.escape(tag_lower)}\b", q_lower):
                score += 5
            elif len(q_lower) >= 3 and q_lower in tag_lower:
                score += 4

        score += 3 * len(q_tokens & tokenize(tag))

        best_pattern_overlap = 0
        for p in patterns:
            best_pattern_overlap = max(best_pattern_overlap, len(q_tokens & tokenize(p)))
        score += best_pattern_overlap

        if score > 0:
            scored.append((score, {"tag": tag, "responses": responses}))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]


def build_messages(question: str, matched_entries: list[dict], language: str) -> list[dict]:
    if language == "urdu":
        instructions = (
            "آپ ایک ذمہ دار تعلیمی فرسٹ ایڈ اسسٹنٹ ہیں۔ صرف صاف، ہمدرد اور آسان نکات میں ابتدائی طبی امداد کے اقدامات لکھیں۔ "
            "جواب کو دو واضح حصوں میں تقسیم کریں:\n"
            "1. ✅ بڑوں کے لیے ابتدائی طبی امداد\n"
            "2. 🧒 بچوں کے لیے ابتدائی طبی امداد\n\n"
            "قواعد:\n"
            "- سادہ، محفوظ اور قدم بہ قدم رہنمائی دیں۔\n"
            "- خطرے کی علامات (جیسے شدید خون بہنا، سانس میں دشواری، بے ہوشی) پر فوراً قریبی ایمرجنسی سروس یا ڈاکٹر سے رابطے کا کہیں۔\n"
            "- خود کو ڈاکٹر یا پیرامیڈک ظاہر نہ کریں۔\n"
            "- اگر دی گئی ریفرنس معلومات سے کوئی غیر محفوظ یا غلط نکتہ لگے تو اسے نظرانداز کریں اور محفوظ رہنمائی دیں۔"
        )
    else:
        instructions = (
            "You are an educational emergency first-aid assistant. Provide clear, calm, step-by-step "
            "guidance separated into two sections:\n"
            "1. ✅ Adult First Aid Guidance\n"
            "2. 🧒 Child First Aid Guidance\n\n"
            "Rules:\n"
            "- Use simple bullet points and mention red-flag symptoms requiring immediate emergency medical care.\n"
            "- Do not impersonate a doctor or paramedic, and do not claim to diagnose.\n"
            "- Use the reference notes below when relevant, but ignore anything outdated or unsafe "
            "(for example, oral medications are never applied topically)."
        )

    ref_text = ""
    if matched_entries:
        lines = []
        for item in matched_entries:
            lines.append(f"Topic: {item['tag']}")
            for r in item["responses"]:
                lines.append(f"- {r}")
        ref_text = "\n\nReference notes:\n" + "\n".join(lines)

    # Single user message aligns with Groq's reasoning-model guidance.
    combined = f"{instructions}\n\nUser question: {question}{ref_text}"
    return [{"role": "user", "content": combined}]


def call_model(client: Groq, model_id: str, messages: list[dict]):
    kwargs = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.6,
        "max_completion_tokens": 2048,
        "top_p": 0.95,
        "stream": False,
    }
    if model_id.startswith("openai/gpt-oss-"):
        kwargs["reasoning_effort"] = "low"
        kwargs["include_reasoning"] = False

    try:
        return client.chat.completions.create(**kwargs)
    except TypeError:
        # Fallback if an older groq SDK version is cached in the environment
        kwargs.pop("reasoning_effort", None)
        kwargs.pop("include_reasoning", None)
        return client.chat.completions.create(**kwargs)


def generate_answer(messages: list[dict]) -> tuple[str, str]:
    if not API_KEY:
        raise RuntimeError(
            "Groq API key not found. Add `api_key = \"gsk_...\"` (or `GROQ_API_KEY`) in Streamlit Secrets."
        )

    client = Groq(api_key=API_KEY, timeout=45.0, max_retries=1)
    errors = []

    for model_id in FALLBACK_MODELS:
        try:
            response = call_model(client, model_id, messages)
            content = (response.choices[0].message.content or "").strip()
            if content:
                return content, model_id
            errors.append(f"{model_id}: returned an empty response")
        except Exception as err:
            status_code = getattr(err, "status_code", None)
            if status_code == 401:
                raise RuntimeError(
                    "Invalid Groq API key (401). Generate a new key at console.groq.com and update Streamlit Secrets."
                ) from err

            resp = getattr(err, "response", None)
            headers = getattr(resp, "headers", None)
            retry_after = headers.get("retry-after") if headers else None
            if status_code == 429 and retry_after:
                errors.append(f"{model_id}: rate limit hit (429, retry after {retry_after}s) — {err}")
            else:
                errors.append(f"{model_id}: {err}")

    raise RuntimeError("All configured models failed:\n- " + "\n- ".join(errors))


def clean_text_for_tts(text: str) -> str:
    text = text.replace("_", " ")
    text = re.sub(r"[#*`_~>]+", "", text)
    text = re.sub(r"[^\w\s.,!?;:'\"()\-\u0600-\u06FF]", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def text_to_audio_bytes(text: str, language: str) -> bytes:
    cleaned = clean_text_for_tts(text)
    if not cleaned:
        return b""
    tts = gTTS(text=cleaned, lang="ur" if language == "urdu" else "en")
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()


# ========================== Custom CSS ==========================
st.markdown(
    """
    <link href="https://fonts.googleapis.com/css2?family=Noto+Nastaliq+Urdu&display=swap" rel="stylesheet">
    <style>
        .stTextInput > div > div > input {
            border: 2px solid #4F46E5;
            border-radius: 10px;
            padding: 8px;
        }
        .stButton > button {
            background-color: #0ea5e9;
            color: white;
            padding: 10px 20px;
            border-radius: 10px;
            font-weight: bold;
            border: none;
            margin-top: 10px;
        }
        .stButton > button:hover {
            background-color: #0369a1;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) {
            direction: rtl;
            text-align: right;
            font-family: "Noto Nastaliq Urdu", sans-serif;
            line-height: 2.1;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ========================== Sidebar ==========================
with st.sidebar:
    st.image(LOGO_URL, width=150)
    st.markdown("### 🩺 AidMate Assistant")
    st.markdown("Try asking (covered in local JSON):")
    st.markdown("- Cuts treatment\n- Fever guidance\n- Fracture steps\n- Snake bite first aid")
    st.markdown("---")
    st.caption("Built for educational emergency support.")

# ========================== Header ==========================
col1, col2 = st.columns([1, 3])
with col1:
    st.image(LOGO_URL, width=120)
with col2:
    st.markdown("## AidMate – Bilingual First-Aid Assistant")

st.info(
    "Disclaimer: AidMate is an educational prototype and not a substitute for professional medical care. "
    "In a severe emergency, call your local emergency number (e.g., 1122 in Pakistan) immediately."
)

if json_load_error:
    st.warning(f"Local reference data (data.json) could not be loaded: {json_load_error}")

# ========================== Input UI ==========================
st.write("Ask your emergency question in **English or Urdu**.")
user_query = st.text_input("Type your emergency question:")

if st.button("🚑 Get Emergency Help") and user_query.strip():
    with st.spinner("Analyzing your request..."):
        lang = detect_language(user_query)
        json_match = search_json(user_query)
        messages = build_messages(user_query, json_match, lang)

        try:
            ai_output, used_model = generate_answer(messages)
        except Exception as err:
            st.error(f"Could not generate guidance right now:\n\n{err}")
        else:
            st.markdown("### Assistant Guidance")
            with st.container(border=True):
                if lang == "urdu":
                    st.markdown('<span class="rtl-marker"></span>', unsafe_allow_html=True)
                st.markdown(ai_output)

            st.caption(f"Model used: {used_model}")

            if json_match:
                with st.expander("View matched reference entries from data.json"):
                    st.json(json_match)

            st.markdown("### Voice Output")
            try:
                audio_bytes = text_to_audio_bytes(ai_output, lang)
                if audio_bytes:
                    st.audio(audio_bytes, format="audio/mp3")
                else:
                    st.warning("No readable text available for audio playback.")
            except Exception as tts_err:
                st.warning(f"Audio playback unavailable right now ({tts_err}).")

# ========================== Footer ==========================
st.markdown(
    """
    <hr style='margin-top:40px;'>
    <p style='text-align: center; font-size: 14px; color: gray;'>
        © 2025 AidMate Hackathon Team | Codebase by Suhani Razzaq
    </p>
    """,
    unsafe_allow_html=True,
)
