"""Bilingual (Hindi + English) text normalization and PII redaction utilities."""

import re
import unicodedata
from typing import Tuple

# PII detection patterns (conservative redaction so no personal data leaks into storage/logs)
_PHONE_RE = re.compile(r"(?<!\d)(?:\+91[\-\s]?)?[6-9]\d{9}(?!\d)")
_AADHAAR_RE = re.compile(r"(?<!\d)\d{4}[\s\-]?\d{4}[\s\-]?\d{4}(?!\d)")
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_HOUSE_NO_RE = re.compile(
    r"\b(?:H\.?\s*No\.?|House\s*No\.?|Flat\s*No\.?|Plot\s*No\.?|मकान\s*नंबर)\s*[:#\-]?\s*[A-Za-z0-9\-/]+\b",
    re.IGNORECASE,
)

# Multi-word phrases bridged before single-token matching
_PHRASE_BRIDGE = {
    "लोक सेवा": "lok seva kendra portal",
    "स्ट्रीट लाइट": "streetlight",
    "बार-बार": "repeated recurring",
}

# Token-level Hindi (Devanagari + Hinglish) -> canonical English/bilingual bridge terms
_TOKEN_BRIDGE = {
    "पानी": "water pani",
    "पेयजल": "drinking water peyjal",
    "जल": "water",
    "नल": "tap water nal",
    "पाइपलाइन": "pipeline leak pipe",
    "रिसाव": "leakage leak",
    "दबाव": "low pressure",
    "गंदा": "contaminated dirty",
    "दूषित": "contaminated dirty",
    "मटमैला": "turbid muddy dirty",
    "बदबूदार": "foul smelling",
    "टैंकर": "water tanker",
    "सीवर": "sewer",
    "बिजली": "electricity power bijli",
    "वोल्टेज": "voltage fluctuation",
    "ट्रांसफार्मर": "transformer",
    "ट्रिपिंग": "tripping",
    "कटौती": "power cut outage",
    "बत्ती": "power outage",
    "फ्यूज": "fuse",
    "ओवरलोड": "overload",
    "बिल": "billing bill",
    "मीटर": "meter",
    "सड़क": "road sadak",
    "गड्ढे": "potholes road damage",
    "गड्ढा": "pothole road damage",
    "गड्ढों": "potholes road damage",
    "जलभराव": "waterlogging drainage",
    "नाली": "drainage drain nali",
    "खुदाई": "digging trench",
    "प्रमाणपत्र": "certificate pramanpatra",
    "जाति": "caste certificate",
    "निवास": "domicile residence certificate",
    "आय": "income certificate",
    "खसरा": "khasra land record",
    "जन्म": "birth certificate",
    "पोर्टल": "portal server error",
    "ओटीपी": "otp",
    "लंबित": "pending delayed",
    "अटका": "pending stuck",
    "निरस्त": "rejected",
    "कचरा": "garbage waste kachra",
    "गंदगी": "garbage filth",
    "सफाई": "sanitation cleaning safai",
    "वाहन": "vehicle tipper",
    "गाड़ी": "vehicle tipper",
    "स्ट्रीटलाइट": "streetlight",
    "अंधेरा": "dark unlit",
    "पुनः": "repeat reopened",
    "दोबारा": "repeat reopened",
    "शिकायत": "complaint grievance",
    "paani": "water",
    "pani": "water",
    "bijli": "electricity power",
    "sadak": "road",
    "gaddhe": "potholes",
    "kachra": "garbage waste",
    "nali": "drainage drain",
    "pramanpatra": "certificate",
}

_STOPWORDS = {
    "the", "and", "for", "with", "from", "that", "this", "have", "has", "been",
    "are", "was", "were", "not", "but", "our", "near", "since", "last", "many",
    "days", "very", "still", "please", "kindly", "issue", "problem", "area",
    "है", "हैं", "में", "से", "को", "का", "की", "के", "पर", "और", "नहीं", "भी",
    "हो", "रहा", "रही", "रहे", "गया", "गई", "दिन", "दिनों", "कृपया", "समस्या",
}


def redact_pii(text: str) -> Tuple[str, int]:
    """Redact phone numbers, emails, Aadhaar-like numbers, and explicit house numbers."""
    if not text:
        return "", 0

    redacted = text
    count = 0

    for pattern, token in (
        (_EMAIL_RE, "[REDACTED_EMAIL]"),
        (_AADHAAR_RE, "[REDACTED_ID]"),
        (_PHONE_RE, "[REDACTED_PHONE]"),
        (_HOUSE_NO_RE, "[REDACTED_ADDRESS]"),
    ):
        redacted, n = pattern.subn(token, redacted)
        count += n

    return redacted.strip(), count


def normalize_bilingual_text(text: str) -> str:
    """Normalize Hindi (Devanagari + transliterated) and English text for TF-IDF similarity."""
    if not text:
        return ""

    normalized = unicodedata.normalize("NFKC", text).lower()
    # Strip redaction placeholders before vectorization
    normalized = re.sub(r"\[redacted_[a-z]+\]", " ", normalized)

    extra_tokens = []
    for phrase, target in _PHRASE_BRIDGE.items():
        if phrase in normalized:
            extra_tokens.append(target)

    # Keep ASCII letters, digits, and Devanagari characters/matras (\u0900-\u097F)
    cleaned = re.sub(r"[^\w\s\u0900-\u097F]", " ", normalized)
    tokens = [tok for tok in cleaned.split() if len(tok) > 1 and tok not in _STOPWORDS]

    for tok in tokens:
        if tok in _TOKEN_BRIDGE:
            extra_tokens.append(_TOKEN_BRIDGE[tok])

    if extra_tokens:
        tokens.extend(" ".join(extra_tokens).split())

    return " ".join(tokens)


def sanitize_for_log(text: str, max_len: int = 120) -> str:
    """Redact PII and truncate text before storing in audit logs."""
    cleaned, _ = redact_pii(text or "")
    cleaned = " ".join(cleaned.split())
    if len(cleaned) > max_len:
        return cleaned[: max_len - 3] + "..."
    return cleaned
