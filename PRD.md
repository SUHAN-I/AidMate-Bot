# Product Requirements Document (PRD) — AidMate-Bot

| Field | Details |
| :--- | :--- |
| **Product Name** | AidMate-Bot (Digital First-Aid Kit) |
| **Version** | 2.0 (Modular & Age-Aware Release) |
| **Owner / Developer** | Suhani Razzaq |
| **Status** | Live Prototype ([aidmate-bot.streamlit.app](https://aidmate-bot.streamlit.app)) |
| **Last Updated** | December 2026 |

---

## 1. Problem Statement
During minor home injuries or stressful emergencies, people often struggle to read dense medical articles—especially in their native language (**Urdu**) or when trying to remember whether first-aid steps differ for an **adult**, a **child**, or an **infant** under 1 year old. Existing basic chatbots typically return long, mixed-age walls of text, rely on robotic voices, or break when underlying free-tier LLM models are deprecated.

## 2. Product Vision & Goals
Deliver a fast, accessible, calm **Digital First-Aid Kit** web application that:
1. Provides **age-specific**, scannable first-aid steps (**Adult**, **Child**, or **Infant**) in **3 structured sections** (*Immediate Steps*, *What to Avoid*, *When to Call 1122*).
2. Supports seamless **English and Urdu (RTL Nastaliq)** switching regardless of the user's input language.
3. Offers **natural, on-demand voice playback** so caregivers can listen hands-free without delaying text output.
4. Remains **reliable and maintainable** through a modular codebase, secret-based configuration, and automatic LLM/TTS failover.

## 3. Target Users
* Parents and caregivers in Pakistan needing quick, readable first-aid guidance in English or Urdu.
* Students and community members learning basic emergency response steps.
* Technical reviewers and recruiters evaluating modular Python/Streamlit AI application architecture.

---

## 4. Core Functional Requirements

| ID | Feature | Requirement | Status |
| :--- | :--- | :--- | :--- |
| **FR-1** | **Language Toggle** | Explicit `English | اردو` segmented control updating UI labels, quick topics, RTL layout, and LLM output language. | Done |
| **FR-2** | **Age-Group Selector** | 3-option selector (`Adult 12+ yrs`, `Child 1–12 yrs`, `Infant Under 1 yr`) with color-coded safety hints and strict single-age LLM output. | Done |
| **FR-3** | **Bilingual JSON Grounding** | Silent background lookup in `data/data.json` matching English, Urdu, and Roman-Urdu keywords, skipping blank entries. | Done |
| **FR-4** | **LLM Failover** | Groq API integration defaulting to `openai/gpt-oss-120b` with automatic fallback to `openai/gpt-oss-20b` (`reasoning_effort="low"`, `include_reasoning=False`). | Done |
| **FR-5** | **On-Demand Neural TTS** | Separate **Listen** button using `edge-tts` (`ur-PK-UzmaNeural`, `ur-PK-AsadNeural`, `en-US-AriaNeural`, `en-US-GuyNeural`), cached in session state, with `gTTS` fallback. | Done |
| **FR-6** | **Emergency Callout** | Persistent disclaimer banner noting the app is an educational prototype, paired with a direct `tel:1122` call button. | Done |
| **FR-7** | **Quick Topics & Reset** | 2×2 mobile-friendly quick-topic tray and a **Reset Kit / Clear** button to wipe state cleanly. | Done |

---

## 5. Non-Functional Requirements
* **Performance / Latency:** Text guidance renders immediately upon LLM completion without blocking on audio generation. Audio bytes are cached per `(language, age_group, voice_id, response_text)` hash.
* **Security:** No API keys hardcoded in source code; all secrets loaded safely via `st.secrets` or environment variables. `.streamlit/secrets.toml` excluded via `.gitignore`.
* **Usability & Accessibility:** Forced light clinical theme (`[theme] base = "light"`) for readability regardless of browser dark mode; Urdu text rendered in `Noto Nastaliq Urdu` with generous line height (`2.25–2.3`).
* **Maintainability:** Clean separation across `app.py`, `src/` modules (`config`, `locales`, `retrieval`, `llm`, `tts`), `assets/styles.css`, and `data/data.json`.

---

## 6. Architecture & Data Flow
1. User selects **Language** (`English` / `اردو`), **Voice**, and **Age Group** (`adult` / `child` / `infant`), then enters a query or taps a quick topic.
2. `src/retrieval.py` normalizes tokens and matches English, Urdu, or Roman-Urdu keywords against `data/data.json` (returning top 2 relevant reference notes silently).
3. `src/llm.py` builds a single `user` prompt containing strict age-group safety rules, output language rules, the user question, and matched reference notes, then calls Groq with failover.
4. `app.py` renders the color-coded **Quick-Reference Action Card** immediately.
5. On **Listen**, `src/tts.py` strips Markdown/emojis, normalizes Urdu/English punctuation, and synthesizes MP3 bytes in memory via `edge-tts` (falling back to `gTTS` if needed).

---

## 7. Safety Guardrails & Out of Scope
* **Not a Medical Device:** Does not diagnose conditions, prescribe medications, or replace emergency medical responders.
* **Infant Safety Enforcement:** Explicitly blocks honey recommendations for infants under 12 months and abdominal thrusts for choking infants.
* **Out of Scope (v2.0):** User accounts/history persistence, image-based injury classification, live hospital/ambulance GPS routing, and offline mobile packaging.

---

## 8. Future Roadmap (v2.1+)
* **Expand `data/data.json`:** Add verified WHO/Red Cross reference entries for **Burns**, **Nosebleeds**, **Heat Exhaustion**, and **Seizures**, and update the `CPR` entry to reflect latest 2025/2026 infant guidelines.
* **LLM Response Caching:** Cache `(query, output_lang, age_group)` responses to conserve Groq free-tier rate limits during repeated demo clicks.
* **Automated Unit Tests:** Add `tests/test_retrieval.py` and `tests/test_tts.py` using `pytest`.
* **Visual Assets:** Add English and Urdu RTL app screenshots/GIFs to `README.md`.
