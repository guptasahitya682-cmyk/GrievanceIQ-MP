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

# Bilingual Hindi -> canonical English/bilingual bridge terms so TF-IDF detects recurring
# issues across Devanagari Hindi, transliterated Hindi, and English complaints.
_BILINGUAL_BRIDGE = {
    "पानी": "water pani",
    "पेयजल": "drinking water peyjal",
    "नल": "tap water nal",
    "पाइपलाइन": "pipeline leak pipe",
    "रिसाव": "leakage leak",
    "दबाव": "low pressure",
    "गंदा": "contaminated dirty",
    "टैंकर": "water tanker",
    "बिजली": "electricity power bijli",
    "वोल्टेज": "voltage fluctuation",
    "ट्रांसफार्मर": "transformer",
    "कटौती": "power cut outage",
    "बत्ती": "power outage",
    "बिल": "billing bill",
    "मीटर": "meter",
    "सड़क": "road sadak",
    "गड्ढे": "potholes road damage",
    "गड्ढा": "pothole road damage",
    "जलभराव": "waterlogging drainage",
    "नाली": "drainage drain nali",
    "प्रमाणपत्र": "certificate pramanpatra",
    "जाति": "caste certificate",
    "निवास": "domicile residence certificate",
    "आय": "income certificate",
    "लोक सेवा": "lok seva kendra portal",
    "पोर्टल": "portal server error",
    "कचरा": "garbage waste kachra",
    "सफाई": "sanitation cleaning safai",
    "स्ट्रीट लाइट": "streetlight",
    "स्ट्रीटलाइट": "streetlight",
    "पुनः": "repeat reopened",
    "दोबारा": "repeat reopened",
    "बार-बार": "repeated recurring",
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

    # Expand bilingual root concepts while keeping original tokens
    extra_tokens = []
    for src, target in _BILINGUAL_BRIDGE.items():
        if src in normalized:
            extra_tokens.append(target)

    # Keep ASCII letters, digits, and Devanagari Unicode block (\u0900-\u097F)
    cleaned = re.sub(r"[^\w\s\u0900-\u097F]", " ", normalized)
    tokens = [tok for tok in cleaned.split() if len(tok) > 1 and tok not in _STOPWORDS]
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
