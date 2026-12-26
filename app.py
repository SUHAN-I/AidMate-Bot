


PY icon
app
import io
import os
import re
import json
import string
import asyncio
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

import streamlit as st
from groq import Groq
from gtts import gTTS

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False

# ========================== Page Config ==========================
st.set_page_config(
    page_title="AidMate • Bilingual First-Aid Assistant",
    layout="centered",
    page_icon="🩺",
    initial_sidebar_state="collapsed",
)


def get_secret(key: str, default: str | None = None) -> str | None:
    """Safely read from st.secrets or env vars without crashing if secrets.toml is missing."""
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

STOPWORDS = {
    "what", "to", "do", "if", "i", "get", "a", "an", "the", "is", "are",
    "how", "can", "you", "treat", "cure", "for", "of", "in", "on", "my",
    "me", "have", "got", "with", "which", "medicine", "apply", "take",
    "someone", "person", "mild", "help", "steps", "treatment", "due",
}

# Maps common Urdu & Roman-Urdu words silently to English tags in data.json
URDU_TO_EN_KEYWORDS = {
    "کٹ لگ": "cuts",
    "کٹ گیا": "cuts",
    "کٹ گئی": "cuts",
    "کٹا": "cuts",
    "بلیڈ": "cuts",
    "زخم": "wound",
    "zakham": "wound",
    "خراش": "abrasions",
    "ڈنک": "stings",
    "شہد کی مکھی": "stings",
    "بھڑ": "stings",
    "کانٹا": "splinter",
    "پھانس": "splinter",
    "موچ": "sprains",
    "moch": "sprains",
    "کھچاؤ": "strains",
    "بخار": "fever",
    "bukhar": "fever",
    "بند ناک": "nasal congestion",
    "ناک بند": "nasal congestion",
    "کھانسی": "cough",
    "khansi": "cough",
    "گلا": "sore throat",
    "گلے": "sore throat",
    "gala": "sore throat",
    "گیس": "gastrointestinal problems",
    "بدہضمی": "gastrointestinal problems",
    "خارش": "skin problems rash",
    "الرجی": "skin problems",
    "پیٹ": "abdominal pain",
    "pait": "abdominal pain",
    "نیل": "bruises",
    "انگوٹھا": "broken toe",
    "گلا گھٹ": "choking",
    "پھنس": "choking",
    "دم گھٹ": "choking",
    "دست": "diarrhea",
    "اسہال": "diarrhea",
    "دانت": "teeth",
    "سر درد": "headache",
    "sar dard": "headache",
    "نزلہ": "cold",
    "زکام": "cold",
    "nazla": "cold",
    "دانے": "rash",
    "سانپ": "snake bite",
    "saanp": "snake bite",
    "کتا": "animal bite",
    "کتے": "animal bite",
    "بندر": "animal bite",
    "kutta": "animal bite",
    "ڈوب": "drowning",
    "سی پی آر": "cpr",
    "ہڈی": "fracture",
    "فریکچر": "fracture",
    "haddi": "fracture",
    "ہڈی ٹوٹ": "fracture",
}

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

UI_TEXT = {
    "english": {
        "tagline": "Calm, bilingual first-aid guidance when every second counts",
        "disclaimer": (
            "Educational prototype only — not a substitute for professional medical care. "
            "In a severe emergency, call **1122** (Pakistan) or your local emergency number immediately."
        ),
        "input_label": "Describe the emergency",
        "input_placeholder": "e.g., Minor kitchen cut, mild fever, snake bite, or fracture steps...",
        "quick_label": "Quick topics",
        "quick_items": [
            ("Cuts", "How to treat a minor cut?"),
            ("Fever", "What to do for a mild fever?"),
            ("Fracture", "First aid steps for a fracture"),
            ("Snake Bite", "What to do after a snake bite?"),
        ],
        "button": "Get First-Aid Guidance",
        "spinner": "Preparing step-by-step guidance...",
        "empty_warn": "Please enter a question or pick one of the quick topics above.",
        "guidance_title": "Assistant Guidance",
        "voice_title": "Voice Playback",
        "voice_spinner": "Generating natural voice...",
        "voice_fallback": "Played via backup voice engine (neural voice was temporarily unavailable).",
        "voice_unavailable": "Voice playback is unavailable right now.",
        "voice_select_label": "Voice",
        "sidebar_about": "Built for fast, accessible English & Urdu emergency first-aid learning.",
        "sidebar_engine": "Voice Engine",
    },
    "urdu": {
        "tagline": "ہنگامی لمحات کے لیے پُرسکون اور واضح ابتدائی طبی امداد",
        "disclaimer": (
            "یہ صرف ایک تعلیمی پروٹوٹائپ ہے، ڈاکٹر کا متبادل نہیں۔ "
            "شدید ایمرجنسی کی صورت میں فوراً **1122** یا اپنی قریبی ایمرجنسی سروس سے رابطہ کریں۔"
        ),
        "input_label": "اپنا ایمرجنسی سوال لکھیں",
        "input_placeholder": "مثلاً: زخم یا کٹ لگ جائے تو کیا کریں، بخار کا علاج، سانپ کے کاٹنے کی ابتدائی امداد...",
        "quick_label": "فوری موضوعات",
        "quick_items": [
            ("زخم / کٹ", "چھوٹے کٹ یا زخم کی ابتدائی طبی امداد کیا ہے؟"),
            ("بخار", "ہلکے بخار میں گھر پر کیا کریں؟"),
            ("فریکچر", "ہڈی ٹوٹ جائے تو کیا کرنا چاہیے؟"),
            ("سانپ کا کاٹنا", "سانپ کاٹ لے تو فوری طور پر کیا کریں؟"),
        ],
        "button": "ایمرجنسی رہنمائی حاصل کریں",
        "spinner": "اردو میں رہنمائی تیار کی جا رہی ہے...",
        "empty_warn": "براہِ کرم اپنا سوال لکھیں یا اوپر دیے گئے موضوعات میں سے کوئی منتخب کریں۔",
        "guidance_title": "ابتدائی طبی رہنمائی",
        "voice_title": "آواز میں سنیں",
        "voice_spinner": "قدرتی اردو آواز تیار کی جا رہی ہے...",
        "voice_fallback": "عارضی مسئلے کے باعث بیک اپ آواز استعمال ہوئی۔",
        "voice_unavailable": "اس وقت آواز تیار نہیں کی جا سکی۔",
        "voice_select_label": "آواز منتخب کریں",
        "sidebar_about": "یہ ایپ انگریزی اور اردو میں تیز اور آسان ابتدائی طبی امداد سیکھنے کے لیے بنائی گئی ہے۔",
        "sidebar_engine": "وائس انجن",
    },
}


# ========================== Load JSON (Silent Background) ==========================
@st.cache_data
def load_json(path: str) -> list[dict]:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


try:
    data = load_json(str(JSON_FILE))
except Exception:
    data = []


# ========================== Retrieval & Prompt Helpers ==========================
def normalize_word(w: str) -> str:
    if len(w) > 4 and w.endswith("es") and w[:-2].endswith(("sh", "ch", "s", "x", "z")):
        return w[:-2]
    if len(w) > 3 and w.endswith("s") and not w.endswith("ss"):
        return w[:-1]
    return w


def tokenize(text: str) -> set[str]:
    clean = text.lower().translate(str.maketrans("", "", string.punctuation))
    return {normalize_word(w) for w in clean.split() if w not in STOPWORDS and len(w) > 1}


def expand_query_for_json(query: str) -> str:
    """Silently append mapped English keywords so Urdu/Roman-Urdu queries hit data.json."""
    q_low = query.lower()
    extras = []
    for ur_kw, en_kw in URDU_TO_EN_KEYWORDS.items():
        if ur_kw in q_low:
            extras.append(en_kw)
    if extras:
        return query + " " + " ".join(extras)
    return query


def search_json(query: str, top_k: int = 2) -> list[dict]:
    """Silently match query against local data.json to ground LLM responses (never shown in UI)."""
    if not data:
        return []

    expanded = expand_query_for_json(query)
    q_lower = expanded.lower().strip()
    q_tokens = tokenize(expanded)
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
            elif len(query.strip()) >= 3 and query.lower().strip() in tag_lower:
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


def build_messages(question: str, matched_entries: list[dict], output_lang: str) -> list[dict]:
    if output_lang == "urdu":
        instructions = (
            "آپ ایک ذمہ دار تعلیمی فرسٹ ایڈ اسسٹنٹ ہیں۔ چاہے صارف نے سوال انگریزی، رومن اردو یا اردو میں پوچھا ہو، "
            "آپ نے پورا جواب لازماً صرف صاف، آسان اور قدرتی **اردو رسم الخط** (Nastaliq-friendly Urdu script) میں دینا ہے۔ "
            "انگریزی یا رومن اردو میں جواب نہ دیں (صرف ضروری دوائیوں کے نام یا 1122 نمبر ساتھ لکھے جا سکتے ہیں)۔\n\n"
            "جواب کو ان دو واضح حصوں میں ترتیب دیں:\n"
            "### 1. بڑوں کے لیے ابتدائی طبی امداد\n"
            "### 2. بچوں کے لیے ابتدائی طبی امداد\n\n"
            "قواعد:\n"
            "- سادہ، پُرسکون اور قدم بہ قدم بُلٹ پوائنٹس لکھیں۔\n"
            "- جملے چھوٹے اور روزمرہ کی صاف اردو میں رکھیں تاکہ آواز (TTS) بھی قدرتی اور رواں سنائی دے۔\n"
            "- آخر میں ایک مختصر حصہ 'کب فوراً ایمرجنسی مدد لیں' شامل کریں جس میں خطرے کی علامات اور 1122 کا ذکر ہو۔\n"
            "- خود کو ڈاکٹر یا پیرامیڈک ظاہر نہ کریں۔\n"
            "- ریفرنس نوٹس میں اگر کوئی پرانی یا غیر محفوظ بات ہو (مثلاً منہ سے کھانے کی دوا زخم پر لگانا) تو اسے نظرانداز کریں۔\n"
            "- کسی بھی JSON، ڈیٹا سورس یا تکنیکی عمل کا ذکر نہ کریں۔"
        )
    else:
        instructions = (
            "You are an educational emergency first-aid assistant. Regardless of the input language, "
            "write the entire response in clear, calm, natural **English**.\n\n"
            "Organize your response into these clear sections:\n"
            "### 1. Adult First-Aid Guidance\n"
            "### 2. Child First-Aid Guidance\n"
            "### When to Seek Immediate Emergency Care\n\n"
            "Rules:\n"
            "- Use short, easy-to-read step-by-step bullet points that also sound natural when read aloud.\n"
            "- Mention red-flag symptoms and emergency care (e.g., 1122 in Pakistan or local emergency services).\n"
            "- Do not impersonate a doctor or paramedic, and do not claim to diagnose.\n"
            "- Ignore any outdated or unsafe tips in the reference notes (for example, oral painkillers are never applied topically).\n"
            "- Never mention JSON files, prompts, or backend data sources."
        )

    ref_text = ""
    if matched_entries:
        lines = []
        for item in matched_entries:
            lines.append(f"Topic: {item['tag']}")
            for r in item["responses"]:
                lines.append(f"- {r}")
        ref_text = "\n\nInternal reference notes:\n" + "\n".join(lines)

    combined = f"{instructions}\n\nUser question: {question}{ref_text}"
    return [{"role": "user", "content": combined}]


def call_model(client: Groq, model_id: str, messages: list[dict]):
    kwargs = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.55,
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
                    "Invalid Groq API key (401). Please update `api_key` in Streamlit Secrets."
                ) from err
            resp = getattr(err, "response", None)
            headers = getattr(resp, "headers", None)
            retry_after = headers.get("retry-after") if headers else None
            if status_code == 429 and retry_after:
                errors.append(f"{model_id}: rate limit hit (429, retry after {retry_after}s)")
            else:
                errors.append(f"{model_id}: {err}")

    raise RuntimeError("All configured models failed:\n- " + "\n- ".join(errors))


# ========================== Natural Voice Synthesis ==========================
def clean_text_for_tts(text: str) -> str:
    """Clean markdown/symbols into smooth spoken sentences with natural pauses."""
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"^\s*[-*•]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "").replace("`", "").replace("_", " ")
    # Convert line breaks to gentle pauses for more natural neural reading
    text = re.sub(r"\n+", ". ", text)
    # Remove emojis & unsupported special symbols while preserving Urdu/Arabic punctuation
    text = re.sub(r"[^\w\s.,!?;:'\"()\-\u0600-\u06FF\u06D4\u060C\u061B\u061F]", " ", text)
    text = re.sub(r"۔\s*\.", "۔", text)
    text = re.sub(r"\.{2,}", ".", text)
    text = re.sub(r"\.\s*\.", ".", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


async def _edge_tts_collect(text: str, voice: str, rate: str) -> bytes:
    communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
    audio_chunks = bytearray()
    async for chunk in communicate.stream():
        if chunk.get("type") == "audio":
            audio_chunks.extend(chunk["data"])
    return bytes(audio_chunks)


def _run_async(coro):
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    with ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def synthesize_voice(text: str, output_lang: str, voice_id: str) -> tuple[bytes, str]:
    """Use Microsoft Edge Neural TTS for natural Pakistani Urdu / English voice; fall back to gTTS."""
    cleaned = clean_text_for_tts(text)
    if not cleaned:
        return b"", "none"

    if HAS_EDGE_TTS:
        try:
            rate = "-4%" if output_lang == "urdu" else "-2%"
            audio_bytes = _run_async(_edge_tts_collect(cleaned, voice_id, rate))
            if audio_bytes:
                return audio_bytes, "neural"
        except Exception:
            pass

    # Backup fallback (gTTS)
    tts = gTTS(text=cleaned, lang="ur" if output_lang == "urdu" else "en")
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read(), "fallback"


# ========================== Glassmorphism CSS ==========================
st.markdown(
    """
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=Noto+Nastaliq+Urdu:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
        /* ---- Global Canvas: Deep Cool Teal / Midnight Mesh ---- */
        .stApp {
            background:
                radial-gradient(circle at 12% 18%, rgba(20, 184, 166, 0.24) 0%, transparent 40%),
                radial-gradient(circle at 86% 14%, rgba(56, 189, 248, 0.22) 0%, transparent 38%),
                radial-gradient(circle at 72% 84%, rgba(16, 185, 129, 0.16) 0%, transparent 42%),
                linear-gradient(145deg, #06131a 0%, #0a1f2b 45%, #071922 100%) !important;
            background-attachment: fixed !important;
            color: #ebf6f8 !important;
            font-family: 'Inter', -apple-system, BlinkMacSystemFont, sans-serif;
        }

        [data-testid="stHeader"] {
            background: transparent !important;
        }

        .block-container {
            padding-top: 2.2rem !important;
            padding-bottom: 2.5rem !important;
            max-width: 780px !important;
        }

        /* ---- Sidebar Glass ---- */
        section[data-testid="stSidebar"] {
            background: rgba(8, 25, 34, 0.72) !important;
            backdrop-filter: blur(22px) saturate(150%) !important;
            -webkit-backdrop-filter: blur(22px) saturate(150%) !important;
            border-right: 1px solid rgba(255, 255, 255, 0.10) !important;
        }
        section[data-testid="stSidebar"] * {
            color: #e2f1f5 !important;
        }

        /* ---- Typography Contrast ---- */
        .stApp p, .stApp li, .stApp label, .stApp span,
        .stApp h1, .stApp h2, .stApp h3, .stApp h4 {
            color: #ebf6f8;
        }

        /* ---- Hero Glass Card ---- */
        .hero-glass {
            background: linear-gradient(135deg, rgba(255, 255, 255, 0.09) 0%, rgba(255, 255, 255, 0.03) 100%);
            border: 1px solid rgba(255, 255, 255, 0.16);
            border-radius: 24px;
            padding: 1.5rem 1.75rem;
            backdrop-filter: blur(20px) saturate(160%);
            -webkit-backdrop-filter: blur(20px) saturate(160%);
            box-shadow:
                0 16px 40px rgba(0, 0, 0, 0.32),
                inset 0 1px 0 rgba(255, 255, 255, 0.20);
            display: flex;
            align-items: center;
            gap: 1.15rem;
            margin-bottom: 1.1rem;
        }
        .hero-glass.rtl {
            flex-direction: row-reverse;
            text-align: right;
            font-family: 'Noto Nastaliq Urdu', 'Inter', sans-serif;
        }
        .hero-icon-box {
            width: 62px;
            height: 62px;
            min-width: 62px;
            border-radius: 18px;
            background: linear-gradient(135deg, rgba(45, 212, 191, 0.28), rgba(56, 189, 248, 0.20));
            border: 1px solid rgba(125, 211, 252, 0.35);
            display: flex;
            align-items: center;
            justify-content: center;
            box-shadow: 0 8px 24px rgba(20, 184, 166, 0.22);
        }
        .hero-title {
            font-size: 1.7rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            line-height: 1.2;
            background: linear-gradient(90deg, #f0fdff 0%, #99f6e4 55%, #7dd3fc 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            margin: 0;
        }
        .hero-sub {
            color: rgba(219, 239, 244, 0.80) !important;
            font-size: 0.94rem;
            margin: 0.3rem 0 0 0;
            line-height: 1.65;
        }
        .hero-glass.rtl .hero-sub {
            line-height: 2.0;
        }
        .hero-badge {
            display: inline-block;
            font-size: 0.68rem;
            font-weight: 600;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #99f6e4 !important;
            background: rgba(20, 184, 166, 0.16);
            border: 1px solid rgba(94, 234, 212, 0.30);
            padding: 0.18rem 0.62rem;
            border-radius: 999px;
            margin-bottom: 0.35rem;
        }

        /* ---- Disclaimer Strip ---- */
        .disclaimer-glass {
            background: rgba(245, 158, 11, 0.09);
            border: 1px solid rgba(251, 191, 36, 0.26);
            border-radius: 14px;
            padding: 0.72rem 1rem;
            backdrop-filter: blur(12px);
            -webkit-backdrop-filter: blur(12px);
            color: #fef3c7 !important;
            font-size: 0.85rem;
            line-height: 1.55;
            margin-bottom: 1.15rem;
        }
        .disclaimer-glass.rtl {
            direction: rtl;
            text-align: right;
            font-family: 'Noto Nastaliq Urdu', sans-serif;
            line-height: 2.05;
            font-size: 0.90rem;
        }

        /* ---- Frosted Container Cards (Input & Response) ---- */
        .st-key-input_card,
        .st-key-response_card,
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.glass-panel-marker) {
            background: linear-gradient(155deg, rgba(255, 255, 255, 0.08) 0%, rgba(255, 255, 255, 0.03) 100%) !important;
            border: 1px solid rgba(255, 255, 255, 0.14) !important;
            border-radius: 22px !important;
            padding: 1.25rem 1.35rem !important;
            backdrop-filter: blur(18px) saturate(150%) !important;
            -webkit-backdrop-filter: blur(18px) saturate(150%) !important;
            box-shadow:
                0 14px 36px rgba(0, 0, 0, 0.28),
                inset 0 1px 0 rgba(255, 255, 255, 0.16) !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker),
        .st-key-response_card:has(.rtl-marker) {
            direction: rtl;
            text-align: right;
            font-family: 'Noto Nastaliq Urdu', sans-serif;
            line-height: 2.25;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) h3,
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) h4,
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) p,
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) li,
        .st-key-response_card:has(.rtl-marker) h3,
        .st-key-response_card:has(.rtl-marker) h4,
        .st-key-response_card:has(.rtl-marker) p,
        .st-key-response_card:has(.rtl-marker) li {
            font-family: 'Noto Nastaliq Urdu', sans-serif !important;
            text-align: right !important;
            line-height: 2.25 !important;
            color: #eef8fa !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) ul {
            padding-right: 1.35rem !important;
            padding-left: 0 !important;
        }

        div[data-testid="stVerticalBlockBorderWrapper"]:has(.ltr-marker) h3 {
            color: #99f6e4 !important;
            font-size: 1.08rem !important;
            margin-top: 0.7rem !important;
        }
        div[data-testid="stVerticalBlockBorderWrapper"]:has(.rtl-marker) h3 {
            color: #99f6e4 !important;
            font-size: 1.12rem !important;
            margin-top: 0.85rem !important;
        }

        /* ---- Inputs & Selectors ---- */
        .stTextInput > label p {
            color: rgba(226, 241, 245, 0.90) !important;
            font-weight: 500 !important;
            font-size: 0.92rem !important;
        }
        .stTextInput > div > div > input {
            background: rgba(255, 255, 255, 0.06) !important;
            border: 1px solid rgba(153, 246, 228, 0.24) !important;
            border-radius: 14px !important;
            color: #f4fbfc !important;
            padding: 0.78rem 1rem !important;
            font-size: 0.96rem !important;
            transition: all 0.2s ease !important;
        }
        .stTextInput > div > div > input::placeholder {
            color: rgba(203, 226, 232, 0.50) !important;
        }
        .stTextInput > div > div > input:focus {
            border-color: #2dd4bf !important;
            background: rgba(255, 255, 255, 0.10) !important;
            box-shadow: 0 0 0 3px rgba(45, 212, 191, 0.18) !important;
        }

        /* Selectbox glass */
        div[data-baseweb="select"] > div {
            background: rgba(255, 255, 255, 0.07) !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            border-radius: 12px !important;
            color: #f0f9fb !important;
        }
        div[data-baseweb="select"] span {
            color: #f0f9fb !important;
        }

        /* Segmented Control / Radio Pills */
        div[data-testid="stRadio"] > div[role="radiogroup"] {
            gap: 0.5rem;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 999px;
            padding: 0.25rem;
            display: inline-flex;
        }
        div[data-testid="stRadio"] label {
            border-radius: 999px !important;
            padding: 0.28rem 0.95rem !important;
            margin: 0 !important;
        }

        /* ---- Buttons ---- */
        .stButton > button {
            background: rgba(255, 255, 255, 0.07) !important;
            color: #e6f6f8 !important;
            border: 1px solid rgba(255, 255, 255, 0.16) !important;
            border-radius: 12px !important;
            padding: 0.45rem 0.9rem !important;
            font-weight: 500 !important;
            backdrop-filter: blur(10px) !important;
            transition: all 0.2s ease !important;
        }
        .stButton > button:hover {
            background: rgba(45, 212, 191, 0.16) !important;
            border-color: rgba(94, 234, 212, 0.45) !important;
            color: #ffffff !important;
            transform: translateY(-1px);
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #14b8a6 0%, #0284c7 100%) !important;
            border: 1px solid rgba(153, 246, 228, 0.42) !important;
            color: #ffffff !important;
            font-weight: 600 !important;
            font-size: 0.98rem !important;
            padding: 0.68rem 1.4rem !important;
            border-radius: 14px !important;
            box-shadow: 0 10px 26px rgba(20, 184, 166, 0.30) !important;
        }
        .stButton > button[kind="primary"]:hover {
            background: linear-gradient(135deg, #2dd4bf 0%, #0ea5e9 100%) !important;
            box-shadow: 0 12px 30px rgba(45, 212, 191, 0.42) !important;
        }

        /* ---- Audio Player Glass ---- */
        div[data-testid="stAudio"] {
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.12);
            border-radius: 16px;
            padding: 0.55rem 0.7rem;
            backdrop-filter: blur(10px);
        }

        /* ---- Subtle Metadata Chip (Model) ---- */
        .meta-row {
            display: flex;
            justify-content: flex-end;
            margin-top: 0.55rem;
        }
        .meta-row.rtl {
            justify-content: flex-start;
        }
        .model-chip {
            display: inline-block;
            font-size: 0.70rem;
            color: rgba(207, 232, 238, 0.60) !important;
            background: rgba(255, 255, 255, 0.05);
            border: 1px solid rgba(255, 255, 255, 0.10);
            border-radius: 999px;
            padding: 0.18rem 0.65rem;
            letter-spacing: 0.02em;
            direction: ltr;
            font-family: 'Inter', sans-serif !important;
        }

        .section-heading {
            font-size: 1.05rem;
            font-weight: 600;
            color: #99f6e4 !important;
            margin: 1.15rem 0 0.5rem 0;
        }
        .section-heading.rtl {
            text-align: right;
            font-family: 'Noto Nastaliq Urdu', sans-serif;
            font-size: 1.18rem;
            line-height: 2.0;
        }

        /* ---- Footer ---- */
        .glass-footer {
            text-align: center;
            color: rgba(196, 222, 229, 0.52) !important;
            font-size: 0.78rem;
            margin-top: 2.2rem;
            padding-top: 1rem;
            border-top: 1px solid rgba(255, 255, 255, 0.08);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

# ========================== Session State ==========================
if "query_text" not in st.session_state:
    st.session_state.query_text = ""
if "last_result" not in st.session_state:
    st.session_state.last_result = None

# ========================== Language Toggle ==========================
top_left, top_right = st.columns([1.3, 1])
with top_left:
    if hasattr(st, "segmented_control"):
        try:
            selected_label = st.segmented_control(
                "Language",
                options=["English", "اردو"],
                default="English",
                selection_mode="single",
                required=True,
                label_visibility="collapsed",
            )
        except TypeError:
            selected_label = st.segmented_control(
                "Language",
                options=["English", "اردو"],
                default="English",
                selection_mode="single",
                label_visibility="collapsed",
            )
        # Prevent None if a user clicks the already-active segment on older builds
        selected_label = selected_label or st.session_state.get("active_lang_label", "English")
    else:
        selected_label = st.radio(
            "Language",
            options=["English", "اردو"],
            horizontal=True,
            label_visibility="collapsed",
        )
st.session_state.active_lang_label = selected_label
output_lang = "urdu" if selected_label == "اردو" else "english"
t = UI_TEXT[output_lang]
is_rtl = output_lang == "urdu"

voice_options = VOICES[output_lang]
with top_right:
    chosen_voice_label = st.selectbox(
        t["voice_select_label"],
        options=list(voice_options.keys()),
        label_visibility="collapsed",
        key=f"voice_{output_lang}",
    )
selected_voice_id = voice_options[chosen_voice_label]

# ========================== Sidebar ==========================
with st.sidebar:
    st.markdown("### 🩺 AidMate")
    st.write(t["sidebar_about"])
    st.markdown("---")
    engine_label = "Microsoft Neural TTS (edge-tts)" if HAS_EDGE_TTS else "gTTS Backup"
    st.caption(f"{t['sidebar_engine']}: {engine_label}")
    st.caption("Emergency Helpline (Pakistan): 1122")

# ========================== Hero Glass Header ==========================
rtl_cls = "rtl" if is_rtl else ""
st.markdown(
    f"""
    <div class="hero-glass {rtl_cls}">
        <div class="hero-icon-box">
            <svg width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="#99f6e4" stroke-width="2.1" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/>
                <path d="M9 12h6"/>
                <path d="M12 9v6"/>
            </svg>
        </div>
        <div>
            <span class="hero-badge">First-Aid AI</span>
            <h1 class="hero-title">AidMate</h1>
            <p class="hero-sub">{t['tagline']}</p>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ========================== Disclaimer Strip ==========================
disclaimer_html = t["disclaimer"].replace("**1122**", "<strong>1122</strong>")
st.markdown(
    f'<div class="disclaimer-glass {rtl_cls}">⚠️ {disclaimer_html}</div>',
    unsafe_allow_html=True,
)

# ========================== Input Glass Card ==========================
def glass_container(key_name: str):
    try:
        return st.container(border=True, key=key_name)
    except TypeError:
        return st.container(border=True)


with glass_container('input_card'):
    st.markdown('<span class="glass-panel-marker"></span>', unsafe_allow_html=True)

    user_query = st.text_input(
        t["input_label"],
        key="query_text",
        placeholder=t["input_placeholder"],
    )

    st.caption(t["quick_label"])
    chip_cols = st.columns(len(t["quick_items"]))
    for idx, (chip_label, chip_prompt) in enumerate(t["quick_items"]):
        if chip_cols[idx].button(chip_label, key=f"chip_{output_lang}_{idx}", use_container_width=True):
            st.session_state.pending_query = chip_prompt
            st.rerun()

    st.write("")
    submit_clicked = st.button(f"🚑  {t['button']}", type="primary", use_container_width=True)

# Handle quick-topic chip click cleanly without mutating an active widget key
active_query = None
if "pending_query" in st.session_state:
    active_query = st.session_state.pop("pending_query")
elif submit_clicked:
    active_query = user_query.strip()
    if not active_query:
        st.warning(t["empty_warn"])

# ========================== Generate Response & Voice ==========================
if active_query:
    with st.spinner(t["spinner"]):
        # Silent background JSON lookup (not displayed to user)
        json_match = search_json(active_query)
        messages = build_messages(active_query, json_match, output_lang)

        try:
            ai_output, used_model = generate_answer(messages)
        except Exception as err:
            st.error(f"Could not generate guidance right now:\n\n{err}")
        else:
            audio_bytes = b""
            audio_mode = "none"
            with st.spinner(t["voice_spinner"]):
                try:
                    audio_bytes, audio_mode = synthesize_voice(ai_output, output_lang, selected_voice_id)
                except Exception:
                    audio_bytes, audio_mode = b"", "error"

            st.session_state.last_result = {
                "query": active_query,
                "output": ai_output,
                "lang": output_lang,
                "model": used_model,
                "audio_bytes": audio_bytes,
                "audio_mode": audio_mode,
                "voice_label": chosen_voice_label,
            }

# ========================== Render Glass Response Card ==========================
result = st.session_state.last_result
if result:
    res_lang = result["lang"]
    res_t = UI_TEXT[res_lang]
    res_rtl = res_lang == "urdu"
    res_rtl_cls = "rtl" if res_rtl else ""
    marker_cls = "rtl-marker" if res_rtl else "ltr-marker"

    if res_lang != output_lang:
        hint = (
            "زبان تبدیل ہو گئی ہے — اردو میں جواب کے لیے اوپر والا بٹن دوبارہ دبائیں۔"
            if output_lang == "urdu"
            else "Language switched — click the button above to regenerate in English."
        )
        st.caption(hint)

    st.markdown(
        f'<div class="section-heading {res_rtl_cls}">{res_t["guidance_title"]}</div>',
        unsafe_allow_html=True,
    )

    with glass_container('response_card'):
        st.markdown(
            f'<span class="glass-panel-marker {marker_cls}"></span>',
            unsafe_allow_html=True,
        )
        st.markdown(result["output"])

        # Subtle model chip (delete this block if you want to hide the model name completely)
        st.markdown(
            f'<div class="meta-row {res_rtl_cls}"><span class="model-chip">{result["model"]}</span></div>',
            unsafe_allow_html=True,
        )

    st.markdown(
        f'<div class="section-heading {res_rtl_cls}">🔊 {res_t["voice_title"]}</div>',
        unsafe_allow_html=True,
    )
    if result["audio_bytes"]:
        st.audio(result["audio_bytes"], format="audio/mp3")
        if result["audio_mode"] == "fallback":
            st.caption(res_t["voice_fallback"])
    else:
        st.caption(res_t["voice_unavailable"])

# ========================== Footer ==========================
st.markdown(
    """
    <div class="glass-footer">
        © 2025 AidMate Hackathon Team &nbsp;•&nbsp; Codebase by Suhani Razzaq
    </div>
    """,
    unsafe_allow_html=True,
)
Finalizing Urdu application code
