import json
import re
import string
from pathlib import Path
from src.config import STOPWORDS


def load_dataset(path: Path) -> list[dict]:
    """Load first-aid reference JSON safely."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = json.load(f)
        return raw if isinstance(raw, list) else []
    except Exception:
        return []


def normalize_word(word: str) -> str:
    if len(word) > 4 and word.endswith("es") and word[:-2].endswith(("sh", "ch", "s", "x", "z")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def tokenize(text: str) -> set[str]:
    clean = text.lower().translate(str.maketrans("", "", string.punctuation))
    return {normalize_word(w) for w in clean.split() if w not in STOPWORDS and len(w) > 1}


def _keyword_matches(keyword: str, q_lower: str) -> bool:
    kw = keyword.lower().strip()
    if not kw:
        return False
    # Short keywords (e.g., "کٹ", "cut") require standalone boundaries to avoid false hits like "کرکٹ"
    if len(kw) <= 3 and " " not in kw:
        pattern = rf"(?:^|[\s.,!?;:'\"()\-،؟۔]){re.escape(kw)}(?:$|[\s.,!?;:'\"()\-،؟۔])"
        return bool(re.search(pattern, q_lower))
    return kw in q_lower


def search_json(query: str, dataset: list[dict], top_k: int = 2) -> list[dict]:
    """Match English, Urdu, or Roman-Urdu queries against tags, patterns, and urdu_keywords."""
    if not dataset or not query.strip():
        return []

    q_lower = query.lower().strip()
    q_tokens = tokenize(query)
    scored = []

    for entry in dataset:
        responses = [r.strip() for r in entry.get("responses", []) if r and r.strip()]
        if not responses:
            continue

        tag = entry.get("tag", "")
        tag_lower = tag.lower().strip()
        patterns = entry.get("patterns", [])
        urdu_keywords = entry.get("urdu_keywords", [])

        score = 0

        # Direct tag check
        if tag_lower:
            if re.search(rf"\b{re.escape(tag_lower)}\b", q_lower):
                score += 5
            elif len(q_lower) >= 3 and q_lower in tag_lower:
                score += 4

        # Embedded Urdu / Roman-Urdu keyword match
        for kw in urdu_keywords:
            if _keyword_matches(kw, q_lower):
                score += 5
                break

        # Token overlap with tag and patterns
        score += 3 * len(q_tokens & tokenize(tag))

        best_pattern_overlap = 0
        for p in patterns:
            best_pattern_overlap = max(best_pattern_overlap, len(q_tokens & tokenize(p)))
        score += best_pattern_overlap

        if score > 0:
            scored.append((score, {"tag": tag, "responses": responses}))

    scored.sort(key=lambda x: x[0], reverse=True)
    return [item for _, item in scored[:top_k]]
