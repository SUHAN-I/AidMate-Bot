# ⛑️ AidMate-Bot — Digital First-Aid Kit

**AidMate-Bot** is a bilingual (**English & Urdu**), age-aware **Digital First-Aid Kit** web application built with **Python**, **Streamlit**, modular local JSON retrieval, the **Groq Chat Completions API**, and natural neural voice playback (**`edge-tts`** with automatic **`gTTS`** fallback).

Designed with a **Clinical Glassmorphism UI**, AidMate delivers calm, scannable, age-specific emergency first-aid steps tailored strictly to the selected patient group (**Adult**, **Child**, or **Infant**).

---

## 🌐 Live Links
* **Live App:** [aidmate-bot.streamlit.app](https://aidmate-bot.streamlit.app)
* **GitHub Repository:** [github.com/SUHAN-I/AidMate-Bot](https://github.com/SUHAN-I/AidMate-Bot)
* **Product Requirements Document:** [`PRD.md`](./PRD.md)

---

## ✨ Key Features

* **🩺 Digital First-Aid Kit UI (Glassmorphism):** Frosted clinical white glass cards, red-cross emblem, subtle ECG heartbeat animation, light clinical theme (`[theme] base = "light"`), and a direct **`Call 1122`** emergency helpline strip (Pakistan).
* **🌐 Explicit `English | اردو` Language Toggle:** Switches the entire interface and AI output cleanly between English (LTR) and **Urdu Nastaliq script (RTL)** regardless of the language used in the user's question.
* **👥 Age-Specific Guidance (`Adult | Child | Infant`):**
  * **🧑 Adult (12+ yrs):** Practical adult/teen steps with medication safety notes.
  * **🧒 Child (1–12 yrs):** Size-adjusted, gentle guidance with pediatric dosing cautions.
  * **👶 Infant (Under 1 yr):** Extra-delicate infant safety rules (explicitly prohibits honey under 12 months and abdominal thrusts).
  * Outputs 3 concise, scannable sections: *Immediate Steps*, *What to Avoid*, and *When to Call 1122 / Emergency Care*.
* **⚡ Fast Text-First Response & On-Demand Natural Voice:**
  * Guidance renders immediately before audio synthesis to eliminate unnecessary waiting.
  * Clicking **Listen / اقدامات آواز میں سنیں** generates smooth speech using **Microsoft Neural TTS (`edge-tts`)**:
    * **Urdu (Pakistani):** `ur-PK-UzmaNeural` (Female) & `ur-PK-AsadNeural` (Male)
    * **English:** `en-US-AriaNeural` (Female) & `en-US-GuyNeural` (Male)
  * Audio is generated in memory (no leftover temp files) and cached in `st.session_state.audio_cache`, with automatic fallback to **`gTTS`** if neural TTS is temporarily unavailable.
* **🔍 Silent Bilingual JSON Retrieval:** Matches English, Urdu, and Roman-Urdu queries against `tag`, `patterns`, and `urdu_keywords` in `data/data.json` (with plural normalization and short-word boundary protection) without cluttering the screen with raw JSON.
* **🔄 Model Failover & Resilience:** Uses Groq's production reasoning models (**`openai/gpt-oss-120b`** primary → **`openai/gpt-oss-20b`** fallback) configured via Streamlit Secrets (`reasoning_effort="low"`, `include_reasoning=False`).
* **🧹 Quick Topics & Reset Kit:** 2×2 mobile-friendly quick-topic tray (*Minor Cut*, *Fever*, *Fracture*, *Snake Bite*) plus a **Reset Kit / Clear** button.

---

## 📁 Project Structure

```text
AidMate-Bot/
├── app.py                   # Entry point: layout, language/age toggles, on-demand audio & state
├── .streamlit/
│   ├── config.toml          # Forced light clinical theme & top header padding (no secrets)
│   └── secrets.example.toml # Empty template showing required secret key names
├── assets/
│   └── styles.css           # Clinical Glassmorphism CSS, ECG pulse & Urdu RTL styling
├── data/
│   └── data.json            # Cleaned first-aid dataset (26 entries with Urdu/Roman-Urdu keywords)
├── src/
│   ├── __init__.py
│   ├── config.py            # File paths, safe Secrets reader, model chain & voice map
│   ├── locales.py           # Bilingual UI strings (English & Urdu)
│   ├── retrieval.py         # Tokenization, plural normalization & bilingual JSON search
│   ├── llm.py               # Age-specific prompt builder & Groq API failover
│   └── tts.py               # Markdown/Urdu punctuation cleanup, edge-tts & gTTS fallback
├── requirements.txt
├── .gitignore
├── PRD.md                   # Product Requirements Document
└── README.md
```

---

## 🛠️ Tech Stack

| Layer | Technology |
| :--- | :--- |
| **Frontend / App Framework** | Python, Streamlit (`>=1.53.0`) |
| **UI & Styling** | Custom CSS (Glassmorphism), Google Fonts (`Inter`, `Noto Nastaliq Urdu`), inline SVG |
| **LLM Inference & Failover** | Groq Python SDK (`groq>=1.7.0`) — `openai/gpt-oss-120b` → `openai/gpt-oss-20b` |
| **Knowledge Grounding** | Structured local JSON (`data/data.json`) with bilingual keyword matching |
| **Text-to-Speech (Voice)** | `edge-tts>=7.3.1` (Microsoft Neural Voices) + `gTTS` automatic backup |

---

## 🚀 Setup & Running Locally

### 1. Clone the Repository
```bash
git clone https://github.com/SUHAN-I/AidMate-Bot.git
cd AidMate-Bot
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Configure Secrets (Do NOT Commit API Keys)
Create `.streamlit/secrets.toml` locally (already ignored by `.gitignore`) or add them in **Streamlit Cloud → Manage app → Settings → Secrets**:

```toml
api_key = "your_groq_api_key_here"
# Optional model override:
# groq_model = "openai/gpt-oss-120b"
```

### 4. Run the App
```bash
streamlit run app.py
```

---

## ⚠️ Disclaimer & Known Limitations

* **Educational Prototype Only:** AidMate-Bot is **not** a medical device and does not replace professional medical advice, diagnosis, or emergency services. In any severe emergency, call **1122** (Pakistan) or your local emergency number immediately.
* **Dataset Scope:** `data/data.json` contains **26 populated first-aid topics** (18 blank placeholder entries from the initial draft were removed, and typos/unsafe phrasing were corrected). Topics outside the JSON dataset are answered directly by the LLM under strict safety prompts.
* **API & TTS Availability:** Free-tier Groq accounts enforce organization-level rate limits. `edge-tts` uses Microsoft Edge's online endpoint with no SLA, so the app gracefully falls back to `gTTS` when needed.
* **Infant Safety Note:** While the prompt strictly enforces modern infant safety rules (no honey under 12 months, no abdominal thrusts), always verify CPR/choking steps with official Red Cross / AHA training materials before real-world use.

---

## 👩‍💻 Author & Team Context
* **Codebase & Architecture:** Suhani Razzaq (`github.com/SUHAN-I` | `linkedin.com/in/suhan-i`)
* **Origin:** Built as a collaborative hackathon prototype and subsequently refactored into a modular, bilingual Digital First-Aid Kit.
