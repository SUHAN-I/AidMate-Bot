import asyncio
import io
import re
from concurrent.futures import ThreadPoolExecutor
from gtts import gTTS

try:
    import edge_tts
    HAS_EDGE_TTS = True
except ImportError:
    HAS_EDGE_TTS = False


def clean_text_for_tts(text: str) -> str:
    """Clean markdown and symbols into smooth spoken sentences with natural pauses."""
    text = re.sub(r"#{1,6}\s*", "", text)
    text = re.sub(r"^\s*[-*•]\s+", "", text, flags=re.MULTILINE)
    text = re.sub(r"^\s*\d+[.)]\s+", "", text, flags=re.MULTILINE)
    text = text.replace("**", "").replace("__", "").replace("`", "").replace("_", " ")
    text = re.sub(r"\n+", ". ", text)
    text = re.sub(r"[^\w\s.,!?;:'\"()\-\u0600-\u06FF\u06D4\u060C\u061B\u061F]", " ", text)
    text = re.sub(r"।?\s*\.", "۔", text) if "۔" in text else text
    text = re.sub(r"۔\s*\.", "۔", text)
    text = re.sub(r"\.{2,}", ".", text)
    text = re.sub(r"\.\s*\.", ".", text)
    return re.sub(r"\s+", " ", text).strip()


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
    """Use Microsoft Edge Neural TTS first, falling back to gTTS if unavailable."""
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

    tts = gTTS(text=cleaned, lang="ur" if output_lang == "urdu" else "en")
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read(), "fallback"
