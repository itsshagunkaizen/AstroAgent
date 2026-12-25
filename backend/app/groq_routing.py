"""Choose a model before inference, using the requested workload.

Each model uses the same Groq account and API key. This is not a quota
bypass: no alternative model is automatically tried after a 429. The
existing one-time factual correction may use the primary model when the
original specialized reading has failed factual validation.
"""
from dataclasses import dataclass
import re
import unicodedata

PRIMARY_MODEL = "openai/gpt-oss-120b"
NUMEROLOGY_MODEL = "openai/gpt-oss-20b"
TAROT_MODEL = "qwen/qwen3.8-27b"

@dataclass(frozen=True)
class ModelRoute:
    model: str
    reason: str

_TAROT = re.compile(r"\b(?:tarot|tarot\s+reading)\b|टैरो", re.I)
_NUMEROLOGY = re.compile(r"\b(?:numerology|chaldean|pythagorean|ank\s+jyotish)\b|अंक\s*ज्योतिष|अंकशास्त्र", re.I)
_CHART = re.compile(
    r"\b(?:kundli|kundali|birth\s+chart|natal|varga\w*|divisional|"
    r"d\s*-?\s*\d{1,3}|dasha|mahadasha|antardasha|pratyantardasha|"
    r"gochar|transits?|kp|krishnamurti|ashtakavarga|shadbala|"
    r"muhurta|prashna|rectification|vedic\s+astrology)\b|कुंडली|कुण्डली|दशा|गोचर",
    re.I,
)
_DETAILED = re.compile(
    r"\b(?:detailed|in.depth|comprehensive|elaborate|deep|full\s+analysis|"
    r"complete\s+analysis|detail\s+mein|detail\s+me)\b|विस्तार\s*से",
    re.I,
)
_CONCEPT = re.compile(
    r"^(?:what\s+(?:is|are|does)|define|meaning\s+of|"
    r"explain(?:\s+the\s+meaning\s+of)?)\s+"
    r"(?:a\s+|an\s+|the\s+)?"
    r"(?:nakshatra|rashi|lagna|ascendant|mahadasha|antardasha|"
    r"pratyantardasha|dasha|navamsa|hora|ayanamsha|retrograde|"
    r"whole.sign\s+houses?|tarot|numerology)(?:\b|$)",
    re.I,
)
_PERSONAL = re.compile(
    r"\b(?:my|mine|me|i|mera|meri|mere|mujhe|apna|apni|"
    r"our|us|his|her|their|predict|prediction|when|kab|date|202\d|203\d)\b",
    re.I,
)

def has_tarot_topic(question):
    return isinstance(question, str) and bool(_TAROT.search(question))

def has_numerology_topic(question):
    return isinstance(question, str) and bool(_NUMEROLOGY.search(question))

def select_groq_model(messages, mode="auto"):
    # The setting is controlled by the backend environment, never user text.
    if str(mode).strip().casefold() != "auto":
        return ModelRoute(PRIMARY_MODEL, "primary_only")

    # Only a genuine system correction marker can escalate the second attempt.
    if any(isinstance(item, dict) and item.get("role") == "system"
           and str(item.get("content", "")).startswith("CORRECTION REQUIREMENTS:")
           for item in messages):
        return ModelRoute(PRIMARY_MODEL, "factual_correction")

    question = next((item.get("content", "") for item in reversed(messages)
                     if isinstance(item, dict) and item.get("role") == "user"), "")
    if not isinstance(question, str):
        return ModelRoute(PRIMARY_MODEL, "general_astrology")
    question = unicodedata.normalize("NFKC", question).strip()

    if _DETAILED.search(question):
        return ModelRoute(PRIMARY_MODEL, "detailed_reading")

    # Very short definitions that do not request a personal prediction.
    if len(question.split()) <= 18 and _CONCEPT.search(question) and not _PERSONAL.search(question):
        return ModelRoute(NUMEROLOGY_MODEL, "short_concept")

    tarot = has_tarot_topic(question)
    numeric = has_numerology_topic(question)
    if _CHART.search(question) or (tarot and numeric):
        return ModelRoute(PRIMARY_MODEL, "chart_or_mixed_reading")

    if tarot:
        return ModelRoute(TAROT_MODEL, "focused_tarot")
    if numeric:
        return ModelRoute(NUMEROLOGY_MODEL, "focused_numerology")
    # Ordinary career/relationship questions, follow-ups and ambiguous
    # questions still receive the strongest default model.
    return ModelRoute(PRIMARY_MODEL, "general_astrology")
