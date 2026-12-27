from groq import Groq
from src.config import get_api_key, get_model_chain

AGE_DESCRIPTIONS = {
    "en": {
        "adult": (
            "an **Adult or teenager (12 years and older)**. "
            "Provide guidance ONLY for this age group — do NOT include separate Child or Infant sections. "
            "Note medication age cautions if relevant (e.g., avoid aspirin under age 18 and check heart/kidney risks before NSAIDs)."
        ),
        "child": (
            "a **Child (1 to 12 years old)**. "
            "Provide guidance ONLY for a child of this age — do NOT include Adult or Infant sections. "
            "Adjust pressure/handling proportionally for a child's smaller body, emphasize calm reassurance, "
            "never recommend guessing medication doses (always check label weight/age or consult a pediatrician), "
            "and never suggest aspirin."
        ),
        "infant": (
            "an **Infant / Baby (under 1 year / under 12 months old)**. "
            "Provide guidance ONLY for an infant — do NOT include Adult or older Child sections. "
            "Strict infant safety rules: NEVER suggest honey (botulism risk under 12 months), "
            "NEVER suggest abdominal thrusts (Heimlich) for choking (use gentle age-appropriate back blows and chest thrusts per current emergency guidelines), "
            "do NOT give OTC medicines without a pediatrician's direction, and strongly advise prompt medical evaluation for fever or breathing changes."
        ),
    },
    "ur": {
        "adult": (
            "ایک **بالغ فرد (12 سال یا اس سے زیادہ عمر)**۔ "
            "صرف اسی عمر کے لیے رہنمائی دیں — بچوں یا نوزائیدہ کے الگ سیکشن ہرگز نہ بنائیں۔ "
            "اگر دوا کا ذکر ضروری ہو تو حفاظتی احتیاط بتائیں (مثلاً 18 سال سے کم عمر کو اسپرین نہ دیں، گردے/دل کے مریض NSAIDs سے پہلے ڈاکٹر سے پوچھیں)۔"
        ),
        "child": (
            "ایک **بچہ (1 سے 12 سال عمر)**۔ "
            "صرف اسی عمر کے بچے کے لیے رہنمائی دیں — بالغوں یا نوزائیدہ کے الگ سیکشن ہرگز نہ بنائیں۔ "
            "اقدامات بچے کے چھوٹے جسم اور نرمی کے لحاظ سے لکھیں، دوا کی مقدار اندازے سے دینے سے منع کریں (ہمیشہ لیبل/ڈاکٹر سے تصدیق)، "
            "اور اسپرین سے سختی سے منع کریں۔"
        ),
        "infant": (
            "ایک **نوزائیدہ یا بہت چھوٹا بچہ (1 سال / 12 ماہ سے کم)**۔ "
            "صرف نوزائیدہ کے لیے رہنمائی دیں — بالغ یا بڑے بچے کا الگ سیکشن ہرگز نہ بنائیں۔ "
            "سخت حفاظتی اصول: 1 سال سے کم بچے کو **شہد ہرگز نہ دیں**، گلے میں چیز پھنسنے پر **پیٹ پر دباؤ (abdominal thrusts) ہرگز نہ ڈالیں**، "
            "ڈاکٹر کے مشورے کے بغیر کوئی دوا نہ دیں، اور بخار یا سانس میں تبدیلی پر فوراً ڈاکٹر یا 1122 سے رابطے کی تاکید کریں۔"
        ),
    },
}


def build_messages(
    question: str,
    matched_entries: list[dict],
    output_lang: str,
    age_group: str = "adult",
) -> list[dict]:
    safe_age = age_group if age_group in ("adult", "child", "infant") else "adult"

    if output_lang == "urdu":
        target_desc = AGE_DESCRIPTIONS["ur"][safe_age]
        instructions = (
            "آپ ایک ذمہ دار تعلیمی فرسٹ ایڈ اسسٹنٹ ہیں۔ چاہے صارف نے سوال انگریزی، رومن اردو یا اردو میں پوچھا ہو، "
            "پورا جواب لازماً صرف صاف، آسان اور قدرتی **اردو رسم الخط** (Nastaliq-friendly Urdu) میں دیں "
            "(صرف ضروری دوائیوں کے نام یا 1122 نمبر ساتھ لکھے جا سکتے ہیں)۔\n\n"
            f"مریض کی منتخب عمر: {target_desc}\n\n"
            "جواب کو صرف ان 3 مختصر اور واضح حصوں میں ترتیب دیں:\n"
            "### 1. فوری اقدامات (قدم بہ قدم)\n"
            "### 2. کیا نہ کریں (اہم احتیاط)\n"
            "### 3. کب فوراً 1122 یا ایمرجنسی مدد لیں\n\n"
            "قواعد:\n"
            "- صرف منتخب عمر کے مطابق ہی ایک ٹارگٹڈ جواب دیں — دوسری عمروں کا ذکر یا الگ سیکشن نہ بنائیں۔\n"
            "- جملے چھوٹے، پُرسکون اور آسان بُلٹ پوائنٹس میں رکھیں تاکہ آواز (TTS) بھی قدرتی سنائی دے۔\n"
            "- اگر حوالہ نوٹس میں کوئی دوسری عمر کی بات یا غیر محفوظ تجویز ہو تو اسے نظرانداز کریں۔\n"
            "- خود کو ڈاکٹر یا پیرامیڈک ظاہر نہ کریں اور JSON یا تکنیکی عمل کا ذکر نہ کریں۔"
        )
    else:
        target_desc = AGE_DESCRIPTIONS["en"][safe_age]
        instructions = (
            "You are an educational emergency first-aid assistant. Regardless of the input language, "
            "write the entire response in clear, calm, natural **English**.\n\n"
            f"Selected patient age group: {target_desc}\n\n"
            "Organize your response into ONLY these 3 concise, scannable sections:\n"
            "### 1. Immediate First-Aid Steps\n"
            "### 2. What to Avoid\n"
            "### 3. When to Call 1122 / Emergency Care\n\n"
            "Rules:\n"
            "- Give focused guidance ONLY for the selected age group — do NOT add sections for other age groups.\n"
            "- Keep bullet points short, calm, and easy to read aloud via text-to-speech.\n"
            "- Ignore any reference note details that conflict with this age group's safety rules or are outdated (e.g., oral painkillers are never applied topically; for infant CPR/choking follow current pediatric guidelines rather than abdominal thrusts).\n"
            "- Do not impersonate a doctor or paramedic, and never mention JSON files or backend prompts."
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


def _call_model(client: Groq, model_id: str, messages: list[dict]):
    kwargs = {
        "model": model_id,
        "messages": messages,
        "temperature": 0.45,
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
