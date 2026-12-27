import hashlib
import streamlit as st

from src.config import CSS_FILE, DATA_FILE, VOICES
from src.llm import build_messages, generate_answer
from src.locales import UI_TEXT
from src.retrieval import load_dataset, search_json
from src.tts import HAS_EDGE_TTS, synthesize_voice

# ========================== Page Setup ==========================
st.set_page_config(
    page_title="AidMate • Bilingual First-Aid Assistant",
    layout="centered",
    page_icon="🩺",
    initial_sidebar_state="collapsed",
)


@st.cache_data
def get_cached_data() -> list[dict]:
    return load_dataset(DATA_FILE)


@st.cache_data
def load_css() -> str:
    if CSS_FILE.exists():
        return CSS_FILE.read_text(encoding="utf-8")
    return ""


# Inject CSS cleanly via st.html (only <style> keeps it in the event container)
css_content = load_css()
if css_content:
    st.html(f"<style>{css_content}</style>")

dataset = get_cached_data()

# ========================== Session State ==========================
if "query_text" not in st.session_state:
    st.session_state.query_text = ""
if "last_result" not in st.session_state:
    st.session_state.last_result = None
if "audio_cache" not in st.session_state:
    st.session_state.audio_cache = {}
if "active_lang_label" not in st.session_state:
    st.session_state.active_lang_label = "English"


def reset_app():
    st.session_state.query_text = ""
    st.session_state.last_result = None
    st.session_state.pop("pending_query", None)


# ========================== Language & Voice Bar ==========================
top_left, top_right = st.columns([1.3, 1])
with top_left:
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
    selected_label = selected_label or st.session_state.active_lang_label

st.session_state.active_lang_label = selected_label
output_lang = "urdu" if selected_label == "اردو" else "english"
t = UI_TEXT[output_lang]
is_rtl = output_lang == "urdu"
rtl_cls = "rtl" if is_rtl else ""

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

# ========================== Hero & Disclaimer ==========================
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

disclaimer_html = t["disclaimer"].replace("**1122**", "<strong>1122</strong>")
st.markdown(
    f'<div class="disclaimer-glass {rtl_cls}">⚠️ {disclaimer_html}</div>',
    unsafe_allow_html=True,
)

# ========================== Input Card ==========================
with st.container(border=True, key="input_card"):
    user_query = st.text_input(
        t["input_label"],
        key="query_text",
        placeholder=t["input_placeholder"],
    )

    st.caption(t["quick_label"])
    chip_cols = st.columns(len(t["quick_items"]))
    for idx, (chip_label, chip_prompt) in enumerate(t["quick_items"]):
        if chip_cols[idx].button(chip_label, key=f"chip_{output_lang}_{idx}", width="stretch"):
            st.session_state.pending_query = chip_prompt
            st.rerun()

    st.write("")
    btn_submit, btn_clear = st.columns([4, 1])
    with btn_submit:
        submit_clicked = st.button(f"🚑  {t['button']}", type="primary", width="stretch")
    with btn_clear:
        st.button(t["clear_button"], on_click=reset_app, width="stretch")

# ========================== Run Query (Text First!) ==========================
active_query = None
if "pending_query" in st.session_state:
    active_query = st.session_state.pop("pending_query")
elif submit_clicked:
    active_query = user_query.strip()
    if not active_query:
        st.warning(t["empty_warn"])

if active_query:
    with st.spinner(t["spinner"]):
        matched_notes = search_json(active_query, dataset)
        messages = build_messages(active_query, matched_notes, output_lang)
        try:
            ai_output, used_model = generate_answer(messages)
        except Exception as err:
            st.error(f"Could not generate guidance right now:\n\n{err}")
        else:
            st.session_state.last_result = {
                "query": active_query,
                "output": ai_output,
                "lang": output_lang,
                "model": used_model,
            }

# ========================== Render Guidance & On-Demand Audio ==========================
result = st.session_state.last_result
if result:
    res_lang = result["lang"]
    res_t = UI_TEXT[res_lang]
    res_rtl = res_lang == "urdu"
    res_rtl_cls = "rtl" if res_rtl else ""
    marker_cls = "rtl-marker" if res_rtl else "ltr-marker"

    if res_lang != output_lang:
        st.caption(t["lang_switched"])

    st.markdown(
        f'<div class="section-heading {res_rtl_cls}">{res_t["guidance_title"]}</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True, key="response_card"):
        st.markdown(f'<span class="{marker_cls}"></span>', unsafe_allow_html=True)
        st.markdown(result["output"])
        # Subtle model badge (remove this line to hide the model ID)
        st.markdown(
            f'<div class="meta-row {res_rtl_cls}"><span class="model-chip">{result["model"]}</span></div>',
            unsafe_allow_html=True,
        )

    # On-demand cached voice generation so text renders instantaneously
    st.markdown(
        f'<div class="section-heading {res_rtl_cls}">🔊 {res_t["voice_title"]}</div>',
        unsafe_allow_html=True,
    )

    active_voice_id = (
        VOICES[res_lang].get(chosen_voice_label)
        if res_lang == output_lang
        else next(iter(VOICES[res_lang].values()))
    )
    cache_key = hashlib.sha256(
        f"{res_lang}:{active_voice_id}:{result['output']}".encode("utf-8")
    ).hexdigest()[:16]

    if cache_key not in st.session_state.audio_cache:
        if st.button(f"🎧  {res_t['listen_button']}", key=f"listen_{cache_key}", width="stretch"):
            with st.spinner(res_t["voice_spinner"]):
                try:
                    audio_bytes, audio_mode = synthesize_voice(result["output"], res_lang, active_voice_id)
                except Exception:
                    audio_bytes, audio_mode = b"", "error"
                st.session_state.audio_cache[cache_key] = (audio_bytes, audio_mode)
                st.rerun()
    else:
        audio_bytes, audio_mode = st.session_state.audio_cache[cache_key]
        if audio_bytes:
            st.audio(audio_bytes, format="audio/mp3")
            if audio_mode == "fallback":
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
