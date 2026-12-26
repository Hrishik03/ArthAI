from typing import Literal

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

ENGLISH = "en-IN"


class LanguageCapability(BaseModel, frozen=True):
    code: str
    english_name: str
    native_name: str
    direction: Literal["ltr", "rtl"]
    translation: bool = True
    voice_input: bool = True
    audio_explanations: bool
    comprehension: Literal["direct", "translation_assisted"]
    live_verified: tuple[str, ...] = ()


# The documented 105B and Bulbul sets currently match.
DIRECT_105B = frozenset("bn en gu hi kn ml mr od pa ta te".split())
BULBUL = frozenset("bn en gu hi kn ml mr od pa ta te".split())
RTL = frozenset({"ks", "sd", "ur"})
LIVE_VERIFIED = {
    "en": ("translation", "voice_input", "audio_explanations", "comprehension"),
    "hi": ("translation", "voice_input", "audio_explanations", "comprehension"),
    "ur": ("translation", "comprehension"),
}
NAMES = (
    ("as", "Assamese", "অসমীয়া"),
    ("bn", "Bengali", "বাংলা"),
    ("brx", "Bodo", "बड़ो"),
    ("doi", "Dogri", "डोगरी"),
    ("en", "English", "English"),
    ("gu", "Gujarati", "ગુજરાતી"),
    ("hi", "Hindi", "हिन्दी"),
    ("kn", "Kannada", "ಕನ್ನಡ"),
    ("ks", "Kashmiri", "کٲشُر"),
    ("kok", "Konkani", "कोंकणी"),
    ("mai", "Maithili", "मैथिली"),
    ("ml", "Malayalam", "മലയാളം"),
    ("mni", "Manipuri", "ꯃꯤꯇꯩ ꯂꯣꯟ"),
    ("mr", "Marathi", "मराठी"),
    ("ne", "Nepali", "नेपाली"),
    ("od", "Odia", "ଓଡ଼ିଆ"),
    ("pa", "Punjabi", "ਪੰਜਾਬੀ"),
    ("sa", "Sanskrit", "संस्कृतम्"),
    ("sat", "Santali", "ᱥᱟᱱᱛᱟᱲᱤ"),
    ("sd", "Sindhi", "سنڌي"),
    ("ta", "Tamil", "தமிழ்"),
    ("te", "Telugu", "తెలుగు"),
    ("ur", "Urdu", "اردو"),
)
LANGUAGES = {
    f"{code}-IN": LanguageCapability(
        code=f"{code}-IN", english_name=english, native_name=native,
        direction="rtl" if code in RTL else "ltr", audio_explanations=code in BULBUL,
        comprehension="direct" if code in DIRECT_105B else "translation_assisted",
        live_verified=LIVE_VERIFIED.get(code, ()),
    )
    for code, english, native in NAMES
}


def require_language(code: str) -> LanguageCapability:
    if code not in LANGUAGES:
        raise HTTPException(422, "Choose a supported language.")
    return LANGUAGES[code]


router = APIRouter(prefix="/api/v1")


@router.get("/languages", response_model=list[LanguageCapability])
async def list_languages():
    return list(LANGUAGES.values())
