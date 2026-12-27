# AidMate-Bot

Bilingual (English & Urdu) emergency first-aid assistant built with Python, Streamlit, modular local JSON retrieval, the Groq Chat Completions API, and natural neural voice playback (`edge-tts` with `gTTS` fallback).

## Live Demo
- **App:** https://aid-mate-bot.streamlit.app
- **Repository:** https://github.com/SUHAN-I/AidMate-Bot

## Project Structure
```text
AidMate-Bot/
├── app.py                   # Entry point: layout, language toggle, on-demand audio, state
├── assets/
│   └── styles.css           # Glassmorphism styling & Urdu RTL layout
├── data/
│   └── data.json            # Cleaned first-aid dataset (26 entries with Urdu/Roman-Urdu keywords)
├── src/
│   ├── __init__.py
│   ├── config.py            # Paths, Streamlit Secrets reader, model chain & voice map
│   ├── locales.py           # Bilingual UI strings (English & Urdu)
│   ├── retrieval.py         # Tokenization, plural normalization & bilingual JSON matching
│   ├── llm.py               # Prompt builder & Groq failover (gpt-oss-120b -> gpt-oss-20b)
│   └── tts.py               # Speech text cleanup, edge-tts neural voices & gTTS backup
├── requirements.txt
└── README.md
```

## Key Features
- **Explicit `English | اردو` Toggle:** Full bilingual UI and right-to-left (RTL) Nastaliq Urdu output regardless of input language.
- **Silent Bilingual JSON Retrieval:** Matches English, Urdu, and Roman-Urdu queries against `tag`, `patterns`, and `urdu_keywords` in `data/data.json` without cluttering the interface.
- **Model Failover via Secrets:** Defaults to `openai/gpt-oss-120b` with fallback to `openai/gpt-oss-20b` (`reasoning_effort="low"`, `include_reasoning=False`).
- **On-Demand Cached Natural Voice:** Text renders immediately; audio generates only when the user clicks **Listen / رہنمائی آواز میں سنیں**, using Pakistani Urdu neural voices (`ur-PK-UzmaNeural`, `ur-PK-AsadNeural`) or English neural voices (`en-US-AriaNeural`, `en-US-GuyNeural`), cached in session state with automatic `gTTS` backup.
- **Reset / Clear Button:** Quickly clears input and output state between queries.

## Setup (Local or Streamlit Cloud)

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Add your Groq API key in **Streamlit Cloud → Manage app → Settings → Secrets** (never hardcode keys in `app.py` or commit `.streamlit/secrets.toml`):
   ```toml
   api_key = "your_groq_api_key"
   # Optional model override:
   # groq_model = "openai/gpt-oss-120b"
   ```
3. Run locally:
   ```bash
   streamlit run app.py
   ```

## Disclaimer & Limitations
- **Educational Prototype Only:** AidMate-Bot is not a medical device and does not replace professional medical care or emergency services. Call **1122** (Pakistan) or your local emergency number immediately in severe emergencies.
- **Dataset Scope:** Contains 26 populated reference topics (18 blank placeholder entries from the original draft were removed, and typos/safety wording were corrected). Queries outside these topics are answered directly by the LLM.
- **API & TTS Availability:** Free-tier Groq accounts enforce organization-level rate limits. `edge-tts` uses Microsoft Edge's online TTS endpoint with no SLA, so the app automatically falls back to `gTTS` if temporarily unavailable.
