from groq import Groq
from src.config import get_api_key, get_model_chain


def build_messages(question: str, matched_entries: list[dict], output_lang: str) -> list[dict]:
    if output_lang == "urdu":
        instructions = (
            "آپ ایک ذمہ دار تعلیمی فرسٹ ایڈ اسسٹنٹ ہیں۔ چاہے صارف نے سوال انگریزی، رومن اردو یا اردو میں پوچھا ہو، "
            "آپ نے پورا جواب لازماً صرف صاف، آسان اور قدرتی **اردو رسم الخط** (Nastaliq-friendly Urdu script) میں دینا ہے۔ "
            "انگریزی یا رومن اردو میں جواب نہ دیں (صرف ضروری دوائیوں کے نام یا 1122 نمبر ساتھ لکھے جا سکتے ہیں)۔\n\n"
            "جواب کو ان واضح حصوں میں ترتیب دیں:\n"
            "### 1. بڑوں کے لیے ابتدائی طبی امداد\n"
            "### 2. بچوں کے لیے ابتدائی طبی امداد\n"
            "### کب فوراً ایمرجنسی مدد لیں\n\n"
            "قواعد:\n"
            "- سادہ، پُرسکون اور قدم بہ قدم بُلٹ پوائنٹس لکھیں۔\n"
            "- جملے چھوٹے اور روزمرہ کی صاف اردو میں رکھیں تاکہ آواز (TTS) بھی قدرتی اور رواں سنائی دے۔\n"
            "- خطرے کی علامات اور 1122 کا واضح ذکر کریں۔\n"
            "- خود کو ڈاکٹر یا پیرامیڈک ظاہر نہ کریں۔\n"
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
            "- Use short, easy-to-read step-by-step bullet points that sound natural when read aloud.\n"
            "- Mention red-flag symptoms and emergency care (e.g., 1122 in Pakistan or local emergency services).\n"
            "- Do not impersonate a doctor or paramedic, and do not claim to diagnose.\n"
            "- Ignore any outdated or unsafe tips in the reference notes (oral painkillers are never applied topically).\n"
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

    # Single user message matches Groq's guidance for reasoning models
    combined = f"{instructions}\n\nUser question: {question}{ref_text}"
    return [{"role": "user", "content": combined}]


def _call_model(client: Groq, model_id: str, messages: list[dict]):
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
    api_key = get_api_key()
    if not api_key:
        raise RuntimeError(
            "Groq API key not found. Add `api_key = \"gsk_...\"` (or `GROQ_API_KEY`) in Streamlit Secrets."
        )

    client = Groq(api_key=api_key, timeout=45.0, max_retries=1)
    errors = []

    for model_id in get_model_chain():
        try:
            response = _call_model(client, model_id, messages)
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
