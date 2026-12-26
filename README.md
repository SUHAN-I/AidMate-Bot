# AidMate-Bot

Bilingual (English and Urdu) emergency first-aid assistant built with Python, Streamlit, deterministic JSON lookup, the Groq Chat Completions API, automatic language detection, and text-to-speech playback.

## Live Demo
- **App:** https://aidmate-bot.streamlit.app
- **Repository:** https://github.com/SUHAN-I/AidMate-Bot

## Features
- **Bilingual Input & Output:** Detects English or Urdu input (Unicode check + `langdetect`) and formats Urdu responses right-to-left (RTL).
- **Structured Local Reference Lookup:** Matches user queries against `tag` and `patterns` entries in `data.json` (skipping incomplete/blank entries) and passes relevant reference notes to the LLM.
- **Model-Agnostic Groq Integration with Failover:** Configured via Streamlit Secrets (`groq_model`, defaulting to `openai/gpt-oss-120b` with automatic fallback to `openai/gpt-oss-20b`). Replaces the earlier `meta-llama/llama-4-scout-17b-16e-instruct` integration after Groq retired that model on free and developer tiers in July 2026.
- **In-Memory Voice Playback:** Cleans Markdown and emoji characters before generating MP3 speech via `gTTS` using `io.BytesIO`.
- **Two-Section Output:** Separates adult and child first-aid guidance and highlights emergency warning signs.

## Tech Stack
- Python, Streamlit
- Groq Python SDK (`groq>=1.7.0`)
- `langdetect` (language detection)
- `gTTS` (text-to-speech audio)
- Local JSON reference dataset (`data.json`)

## Setup (Local or Streamlit Cloud)

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
