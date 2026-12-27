import hashlib
import streamlit as st

from src.config import CSS_FILE, DATA_FILE, VOICES
from src.llm import build_messages, generate_answer
from src.locales import UI_TEXT
from src.retrieval import load_dataset, search_json
from src.tts import HAS_EDGE_TTS, synthesize_voice

# ========================== Page Setup ==========================
st.set_page_config(
    page_title="AidMate • Digital First-Aid Kit",
    layout="centered",
    page_icon="⛑️",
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
if "active_age_group" not in st.session_state:
    st.session_state.active_age_group = "adult"


def reset_app():
    st.session_state.query_text = ""
    st.session_state.last_result = None
    st.session_state.pop("pending_query", None)


def safe_segmented(label, options, default, key, format_func=None):
    """Compatibility wrapper supporting Streamlit >=1.56 required=True and older releases."""
    kwargs = dict(
        label=label,
        options=options,
        default=default,
        selection_mode="single",
        key=key,
        label_visibility="collapsed",
    )
    if format_func is not None:
        kwargs["format_func"] = format_func
    try:
        return st.segmented_control(**kwargs, required=True)
    except TypeError:
        return st.segmented_control(**kwargs)


# ========================== Language & Voice Bar ==========================
top_left, top_right = st.columns([1.25, 1])
with top_left:
    selected_label = safe_segmented(
        "Language",
        options=["English", "اردو"],
        default=st.session_state.active_lang_label,
        key="lang_toggle",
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
    st.markdown("### ⛑️ AidMate Kit")
    st.write(t["sidebar_about"])
    st.info(t["sidebar_kit_note"])
    st.markdown("---")
    engine_label = "Microsoft Neural TTS (edge-tts)" if HAS_EDGE_TTS else "gTTS Backup"
    st.caption(f"{t['sidebar_engine']}: {engine_label}")
    st.caption("Pakistan Emergency Helpline: 1122")

# ========================== First-Aid Kit Hero Header ==========================
st.markdown(
    f"""
    <div class="kit-shell">
        <div class="kit-handle" aria-hidden="true"></div>
        <div class="hero-glass {rtl_cls}">
            <div class="hero-icon-box" aria-hidden="true">
                <svg width="34" height="34" viewBox="0 0 24 24" fill="none">
                    <rect x="9.5" y="4" width="5" height="16" rx="1.6" fill="#ffffff"/>
                    <rect x="4" y="9.5" width="16" height="5" rx="1.6" fill="#ffffff"/>
                </svg>
            </div>
            <div class="hero-text-col">
                <div class="hero-meta-line {rtl_cls}">
                    <span class="hero-badge">{t['kit_badge']}</span>
                    <span class="status-pill"><span class="status-dot"></span>{t['kit_status']}</span>
                </div>
                <h1 class="hero-title">AidMate</h1>
                <p class="hero-sub">{t['tagline']}</p>
            </div>
            <div class="ecg-wrap" aria-hidden="true">
                <svg class="ecg-svg" viewBox="0 0 120 40" fill="none">
                    <path class="ecg-track" d="M0 22 H28 L35 22 L41 10 L48 32 L54 16 L60 22 H84 L90 15 L96 22 H120" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>
                    <path class="ecg-pulse" d="M0 22 H28 L35 22 L41 10 L48 32 L54 16 L60 22 H84 L90 15 L96 22 H120" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"/>
                </svg>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

# ========================== Emergency 1122 Strip ==========================
disclaimer_html = t["disclaimer"].replace("**1122**", "<strong>1122</strong>")
st.markdown(
    f"""
    <div class="disclaimer-glass {rtl_cls}">
        <div class="disclaimer-copy">
            <strong>⚠️ {t['disclaimer_lead']}</strong> {disclaimer_html}
        </div>
        <a class="call-chip" href="tel:1122">📞 {t['call_btn']}</a>
    </div>
    """,
    unsafe_allow_html=True,
)

# ========================== First-Aid Kit Input Card ==========================
with st.container(border=True, key="input_card"):
    # Step 1: Age-Group Selector (Adult | Child | Infant)
    st.markdown(
        f'<div class="step-label {rtl_cls}">{t["age_section_label"]}</div>',
        unsafe_allow_html=True,
    )

    age_options = ["adult", "child", "infant"]
    chosen_age = safe_segmented(
        "Age group",
        options=age_options,
        default=st.session_state.active_age_group,
        key="age_group_selector",
        format_func=lambda k: f"🧑 {t['age_labels'][k]}" if k == "adult"
        else (f"🧒 {t['age_labels'][k]}" if k == "child" else f"👶 {t['age_labels'][k]}"),
    )
    selected_age = chosen_age or st.session_state.active_age_group
    st.session_state.active_age_group = selected_age

    st.markdown(
        f'<div class="age-hint age-hint-{selected_age} {rtl_cls}">{t["age_hint"][selected_age]}</div>',
        unsafe_allow_html=True,
    )

    # Step 2: Emergency Input
    st.markdown(
        f'<div class="step-label {rtl_cls}" style="margin-top:0.85rem;">{t["input_label"]}</div>',
        unsafe_allow_html=True,
    )
    user_query = st.text_input(
        t["input_label"],
        key="query_text",
        placeholder=t["input_placeholder"],
        label_visibility="collapsed",
    )

    # 2x2 First-Aid Kit Compartment Quick Topics (clean on both desktop & mobile!)
    st.markdown(
        f'<div class="quick-label {rtl_cls}">{t["quick_label"]}</div>',
        unsafe_allow_html=True,
    )
    q_items = t["quick_items"]
    row1 = st.columns(2)
    row2 = st.columns(2)
    grid_slots = [row1[0], row1[1], row2[0], row2[1]]
    for idx, (chip_label, chip_prompt) in enumerate(q_items):
        if grid_slots[idx].button(chip_label, key=f"chip_{output_lang}_{idx}", width="stretch"):
            st.session_state.pending_query = chip_prompt
            st.rerun()

    st.write("")
    btn_submit, btn_clear = st.columns([3.8, 1.2])
    with btn_submit:
        submit_clicked = st.button(f"⛑️  {t['button']}", type="primary", width="stretch")
    with btn_clear:
        st.button(t["clear_button"], on_click=reset_app, width="stretch")

# ========================== Run Query (Age-Targeted Text First!) ==========================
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
        messages = build_messages(active_query, matched_notes, output_lang, selected_age)
        try:
            ai_output, used_model = generate_answer(messages)
        except Exception as err:
            st.error(f"Could not generate guidance right now:\n\n{err}")
        else:
            st.session_state.last_result = {
                "query": active_query,
                "output": ai_output,
                "lang": output_lang,
                "age": selected_age,
                "model": used_model,
            }

# ========================== Render Action Card & On-Demand Audio ==========================
result = st.session_state.last_result
if result:
    res_lang = result["lang"]
    res_age = result.get("age", "adult")
    res_t = UI_TEXT[res_lang]
    res_rtl = res_lang == "urdu"
    res_rtl_cls = "rtl" if res_rtl else ""
    marker_cls = "rtl-marker" if res_rtl else "ltr-marker"
    age_icon = "🧑" if res_age == "adult" else ("🧒" if res_age == "child" else "👶")

    if res_lang != output_lang or res_age != selected_age:
        st.caption(t["context_switched"])

    st.markdown(
        f'<div class="section-heading {res_rtl_cls}">📋 {res_t["guidance_title"]}</div>',
        unsafe_allow_html=True,
    )

    with st.container(border=True, key="response_card"):
        st.markdown(
            f"""
            <span class="{marker_cls} age-card-{res_age}"></span>
            <div class="card-top-strip {res_rtl_cls}">
                <span class="age-pill age-pill-{res_age}">{age_icon} {res_t['age_badges'][res_age]}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(result["output"])
        # Subtle model badge (remove if you prefer hiding model ID)
        st.markdown(
            f'<div class="meta-row {res_rtl_cls}"><span class="model-chip">{result["model"]}</span></div>',
            unsafe_allow_html=True,
        )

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
        f"{res_lang}:{res_age}:{active_voice_id}:{result['output']}".encode("utf-8")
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
