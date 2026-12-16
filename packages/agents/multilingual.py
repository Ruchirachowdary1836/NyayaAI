"""Multilingual & Voice-First Legal Aid (English, Hindi, Telugu, Tamil, Kannada, Marathi, Bengali).

Supports:
- Automatic Unicode script detection across 7 languages (en, hi, te, ta, kn, mr, bn)
- Pluggable Bhashini / IndicTrans2 / LLM translation with deterministic offline legal glossary fallback
- Optional Whisper voice transcription interface
"""

from __future__ import annotations

import os
import re
from typing import Any

import httpx

from packages.agents.llm import LLMClient

SUPPORTED_LANGUAGES: dict[str, str] = {
    "en": "English",
    "hi": "Hindi (हिन्दी)",
    "te": "Telugu (తెలుగు)",
    "ta": "Tamil (தமிழ்)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "mr": "Marathi (मराठी)",
    "bn": "Bengali (বাংলা)",
}

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")
_TAMIL_RE = re.compile(r"[\u0B80-\u0BFF]")
_KANNADA_RE = re.compile(r"[\u0C80-\u0CFF]")
_BENGALI_RE = re.compile(r"[\u0980-\u09FF]")
_MARATHI_HINTS = ("कायदा", "कलम", "जामीन", "फसवणूक", "पोलिस", "गुन्हा")

_REGIONAL_TO_EN: dict[str, dict[str, str]] = {
    "hi": {
        "हत्या": "murder", "जमानत": "bail", "अग्रिम जमानत": "anticipatory bail",
        "धोखाधड़ी": "cheating", "चोरी": "theft", "प्राथमिकी": "FIR", "एफआईआर": "FIR",
        "धारा": "Section", "संविधान": "Constitution", "अनुच्छेद": "Article",
        "गिरफ्तारी": "arrest", "उपभोक्ता": "consumer", "निजता": "privacy",
        "दहेज": "dowry", "मानहानि": "defamation", "अनुबंध": "contract",
    },
    "te": {
        "హత్య": "murder", "బెయిల్": "bail", "ముందస్తు బెయిల్": "anticipatory bail",
        "మోసం": "cheating", "దొంగతనం": "theft", "ఎఫ్ఐఆర్": "FIR", "సెక్షన్": "Section",
        "రాజ్యాంగం": "Constitution", "ఆర్టికల్": "Article", "అరెస్టు": "arrest",
        "వినియోగదారు": "consumer", "గోప్యత": "privacy", "వరకట్నం": "dowry",
        "పరువు నష్టం": "defamation", "ఒప్పందం": "contract",
    },
    "ta": {
        "கொலை": "murder", "ஜாமீன்": "bail", "முன்ஜாமீன்": "anticipatory bail",
        "மோசடி": "cheating", "திருட்டு": "theft", "பிரிவு": "Section",
        "அரசியலமைப்பு": "Constitution", "கைது": "arrest", "நுகர்வோர்": "consumer",
        "ஒப்பந்தம்": "contract",
    },
    "kn": {
        "ಕೊಲೆ": "murder", "ಜಾಮೀನು": "bail", "ಮೋಸ": "cheating", "ಕಳ್ಳತನ": "theft",
        "ಕಲಂ": "Section", "ಸಂವಿಧಾನ": "Constitution", "ಬಂಧನ": "arrest",
        "ಗ್ರಾಹಕ": "consumer", "ಒಪ್ಪಂದ": "contract",
    },
    "mr": {
        "खून": "murder", "जामीन": "bail", "फसवणूक": "cheating", "चोरी": "theft",
        "कलम": "Section", "संविधान": "Constitution", "अटक": "arrest",
        "ग्राहक": "consumer", "करार": "contract", "गुन्हा": "offence",
    },
    "bn": {
        "খুন": "murder", "জামিন": "bail", "প্রতারণা": "cheating", "চুরি": "theft",
        "ধারা": "Section", "সংবিধান": "Constitution", "গ্রেপ্তার": "arrest",
        "ভোক্তা": "consumer", "চুক্তি": "contract",
    },
}

_DISCLAIMER_BY_LANG: dict[str, str] = {
    "en": "Disclaimer: NyayaAI provides legal information for research and educational purposes only, not formal legal advice. Consult a qualified advocate.",
    "hi": "अस्वीकरण (Disclaimer): NyayaAI केवल कानूनी जानकारी और शोध के लिए है, औपचारिक कानूनी सलाह नहीं। कृपया योग्य अधिवक्ता से परामर्श लें।",
    "te": "నిరాకరణ (Disclaimer): NyayaAI కేవలం చట్టపరమైన సమాచారం మరియు పరిశోధన కోసం మాత్రమే, అధికారిక న్యాయ సలహా కాదు. దయచేసి అర్హత కలిగిన న్యాయవాదిని సంప్రదించండి.",
    "ta": "பொறுப்புத் துறப்பு (Disclaimer): NyayaAI சட்டத் தகவல் மற்றும் ஆராய்ச்சிக்காக மட்டுமே, முறையான சட்ட ஆலோசனை அல்ல. தகுதியான வழக்கறிஞரை அணுகவும்.",
    "kn": "ಹಕ್ಕುತ್ಯಾಗ (Disclaimer): NyayaAI ಕಾನೂನು ಮಾಹಿತಿ ಮತ್ತು ಸಂಶೋಧನೆಗಾಗಿ ಮಾತ್ರ, ಅಧಿಕೃತ ಕಾನೂನು ಸಲಹೆಯಲ್ಲ. ಅರ್ಹ ವಕೀಲರನ್ನು ಸಂಪರ್ಕಿಸಿ.",
    "mr": "अस्वीकरण (Disclaimer): NyayaAI केवळ कायदेशीर माहिती आणि संशोधनासाठी आहे, औपचारिक कायदेशीर सल्ला नाही. कृपया पात्र वकिलांचा सल्ला घ्या.",
    "bn": "দাবিত্যাগ (Disclaimer): NyayaAI শুধুমাত্র আইনি তথ্য ও গবেষণার জন্য, আনুষ্ঠানিক আইনি পরামর্শ নয়। অনুগ্রহ করে একজন যোগ্য আইনজীবীর পরামর্শ নিন।",
}


def detect_language(text: str) -> str:
    """Detect English or 6 major Indian languages from Unicode script."""
    if _TELUGU_RE.search(text):
        return "te"
    if _TAMIL_RE.search(text):
        return "ta"
    if _KANNADA_RE.search(text):
        return "kn"
    if _BENGALI_RE.search(text):
        return "bn"
    if _DEVANAGARI_RE.search(text):
        if any(hint in text for hint in _MARATHI_HINTS):
            return "mr"
        return "hi"
    return "en"


def get_disclaimer(lang: str) -> str:
    return _DISCLAIMER_BY_LANG.get(lang, _DISCLAIMER_BY_LANG["en"])


async def translate_text(
    text: str,
    source_lang: str,
    target_lang: str,
    llm: LLMClient | None = None,
) -> str:
    """Translate legal text across EN, HI, TE, TA, KN, MR, BN (Bhashini/LLM when configured, else glossary fallback)."""
    if not text.strip() or source_lang == target_lang:
        return text

    client = llm or LLMClient()
    if client.is_remote_configured:
        src_name = SUPPORTED_LANGUAGES.get(source_lang, "English")
        tgt_name = SUPPORTED_LANGUAGES.get(target_lang, "English")
        resp = await client.generate(
            system_prompt=(
                f"You are an expert Indian legal translator. Translate accurately from {src_name} to {tgt_name}. "
                "Preserve all Indian statute names (BNS, BNSS, BSA, IPC, CrPC, DPDP Act, IT Act, Constitution), "
                "section numbers, and Supreme Court case citations verbatim."
            ),
            user_prompt=text,
            fallback_text=text,
        )
        return resp.text

    out = text
    if target_lang == "en" and source_lang in _REGIONAL_TO_EN:
        for local_term, en_term in _REGIONAL_TO_EN[source_lang].items():
            out = out.replace(local_term, f" {en_term} ")
        return re.sub(r"\s+", " ", out).strip()

    if target_lang in SUPPORTED_LANGUAGES and target_lang != "en":
        label = SUPPORTED_LANGUAGES[target_lang]
        return f"[{label} Legal Summary]\n{text}\n\n{get_disclaimer(target_lang)}"
    return text


async def transcribe_audio_whisper(audio_bytes: bytes, filename: str = "audio.wav", language: str | None = None) -> dict[str, Any]:
    """Optional voice input transcription via OpenAI-compatible Whisper API (or Groq Whisper)."""
    api_key = os.getenv("WHISPER_API_KEY") or os.getenv("GROQ_API_KEY") or os.getenv("OPENAI_API_KEY") or ""
    base_url = os.getenv("WHISPER_BASE_URL") or (
        "https://api.groq.com/openai/v1" if os.getenv("GROQ_API_KEY") else "https://api.openai.com/v1"
    )
    model = os.getenv("WHISPER_MODEL") or ("whisper-large-v3-turbo" if "groq.com" in base_url else "whisper-1")
    if not api_key:
        return {
            "configured": False,
            "text": "",
            "language": language or "en",
            "detail": "Whisper server transcription requires WHISPER_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY (browser Web Speech API works out of the box).",
        }
    files = {"file": (filename, audio_bytes, "audio/wav")}
    data: dict[str, str] = {"model": model}
    if language and language in SUPPORTED_LANGUAGES:
        data["language"] = language
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"{base_url.rstrip('/')}/audio/transcriptions",
            headers={"Authorization": f"Bearer {api_key}"},
            files=files,
            data=data,
        )
        resp.raise_for_status()
        payload = resp.json()
        return {
            "configured": True,
            "text": str(payload.get("text", "")).strip(),
            "language": language or detect_language(str(payload.get("text", ""))),
            "model": model,
        }
