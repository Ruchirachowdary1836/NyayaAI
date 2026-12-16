"""Multilingual support (English, Hindi, Telugu) and optional Whisper voice transcription."""

from __future__ import annotations

import os
import re
from typing import Any

import httpx

from packages.agents.llm import LLMClient

SUPPORTED_LANGUAGES = {"en": "English", "hi": "Hindi", "te": "Telugu"}

_DEVANAGARI_RE = re.compile(r"[\u0900-\u097F]")
_TELUGU_RE = re.compile(r"[\u0C00-\u0C7F]")

# Offline legal glossary for deterministic Hindi/Telugu fallback when no remote LLM/IndicTrans2 is configured
_HI_TO_EN: dict[str, str] = {
    "हत्या": "murder",
    "जमानत": "bail",
    "अग्रिम जमानत": "anticipatory bail",
    "धोखाधड़ी": "cheating",
    "चोरी": "theft",
    "प्राथमिकी": "FIR",
    "एफआईआर": "FIR",
    "धारा": "Section",
    "संविधान": "Constitution",
    "अनुच्छेद": "Article",
    "गिरफ्तारी": "arrest",
    "उपभोक्ता": "consumer",
    "निजता": "privacy",
    "दहेज": "dowry",
    "मानहानि": "defamation",
    "अनुबंध": "contract",
}

_TE_TO_EN: dict[str, str] = {
    "హత్య": "murder",
    "బెయిల్": "bail",
    "ముందస్తు బెయిల్": "anticipatory bail",
    "మోసం": "cheating",
    "దొంగతనం": "theft",
    "ఎఫ్ఐఆర్": "FIR",
    "సెక్షన్": "Section",
    "రాజ్యాంగం": "Constitution",
    "ఆర్టికల్": "Article",
    "అరెస్టు": "arrest",
    "వినియోగదారు": "consumer",
    "గోప్యత": "privacy",
    "వరకట్నం": "dowry",
    "పరువు నష్టం": "defamation",
    "ఒప్పందం": "contract",
}

_DISCLAIMER_BY_LANG: dict[str, str] = {
    "en": "Disclaimer: NyayaAI provides legal information for research and educational purposes only, not formal legal advice. Consult a qualified advocate.",
    "hi": "अस्वीकरण (Disclaimer): NyayaAI केवल कानूनी जानकारी और शोध के लिए है, औपचारिक कानूनी सलाह नहीं। कृपया योग्य अधिवक्ता से परामर्श लें।",
    "te": "నిరాకరణ (Disclaimer): NyayaAI కేవలం చట్టపరమైన సమాచారం మరియు పరిశోధన కోసం మాత్రమే, అధికారిక న్యాయ సలహా కాదు. దయచేసి అర్హత కలిగిన న్యాయవాదిని సంప్రదించండి.",
}


def detect_language(text: str) -> str:
    """Detect English ('en'), Hindi ('hi'), or Telugu ('te') from Unicode script."""
    if _TELUGU_RE.search(text):
        return "te"
    if _DEVANAGARI_RE.search(text):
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
    """Translate legal text between English, Hindi, and Telugu.

    Uses configured LLM translation when remote API keys are available,
    otherwise applies a deterministic legal-glossary translation fallback
    preserving all statute section numbers and citations verbatim.
    """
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

    # Deterministic offline fallback
    out = text
    if source_lang == "hi" and target_lang == "en":
        for hi, en in _HI_TO_EN.items():
            out = out.replace(hi, f" {en} ")
        return re.sub(r"\s+", " ", out).strip()
    if source_lang == "te" and target_lang == "en":
        for te, en in _TE_TO_EN.items():
            out = out.replace(te, f" {en} ")
        return re.sub(r"\s+", " ", out).strip()
    if target_lang == "hi":
        return f"[हिंदी कानूनी सारांश / Hindi Legal Summary]\n{text}\n\n{_DISCLAIMER_BY_LANG['hi']}"
    if target_lang == "te":
        return f"[తెలుగు చట్టపరమైన సారాంశం / Telugu Legal Summary]\n{text}\n\n{_DISCLAIMER_BY_LANG['te']}"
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
            "detail": "Whisper voice transcription requires WHISPER_API_KEY, GROQ_API_KEY, or OPENAI_API_KEY.",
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
