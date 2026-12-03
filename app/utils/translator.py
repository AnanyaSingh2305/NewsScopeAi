
from deep_translator import GoogleTranslator, MyMemoryTranslator
from langdetect import detect_langs, DetectorFactory
from langdetect.lang_detect_exception import LangDetectException

DetectorFactory.seed = 0


LANGUAGE_MAP = {
    "en": "en-GB",
    "hi": "hi-IN",
    "kn": "kn-IN",
    "ta": "ta-IN",
    "te": "te-IN",
    "ml": "ml-IN",
    "mr": "mr-IN",
    "bn": "bn-IN",
    "gu": "gu-IN",
    "pa": "pa-IN",
    "ur": "ur-PK",
    "fr": "fr-FR",
    "de": "de-DE",
    "es": "es-ES",
    "ar": "ar-SA",
    "zh-CN": "zh-CN",
    "ja": "ja-JP",
    "ko": "ko-KR",
    "ru": "ru-RU",
    "it": "it-IT",
    "pt": "pt-PT"
}


class TranslationError(Exception):
    pass
def detect_source_language(text):
    if not isinstance(text, str) or not text.strip():
        raise TranslationError("No text available for language detection.")

    try:
        results = detect_langs(text)
        best = results[0]

        language = best.lang

        if language == "zh-cn":
            language = "zh-CN"

        if best.prob < 0.80:
            raise TranslationError(
                "Unable to confidently detect the input language."
            )

        if language not in LANGUAGE_MAP:
            raise TranslationError(
                f"Unsupported input language: {language}"
            )

        print(
            f"[Language Detection] {language} "
            f"({best.prob * 100:.2f}%)"
        )

        return language

    except LangDetectException as e:
        raise TranslationError(
            "Unable to detect the input language."
        ) from e


def translate_text(text, source="en", target="en"):

    if not isinstance(text, str):
        raise TranslationError("Invalid translation input.")

    text = text.strip()

    if not text:
        return ""

    if source == target:
        return text

    # Primary translation service
    try:
        translated = GoogleTranslator(
            source=source,
            target=target
        ).translate(text)

        if translated and translated.strip():
            print("[Translation] Google translation successful.")
            return translated.strip()

    except Exception as e:
        print(f"[Translation] Google failed: {e}")

    # Fallback translation service
    try:
        if source == "auto":
            raise TranslationError(
                "MyMemory requires a known source language."
            )

        source_lang = LANGUAGE_MAP.get(source, source)
        target_lang = LANGUAGE_MAP.get(target, target)

        translated = MyMemoryTranslator(
            source=source_lang,
            target=target_lang
        ).translate(text)

        if translated and translated.strip():

            if "MYMEMORY WARNING" in translated.upper():
                raise TranslationError(
                    "MyMemory usage limit reached."
                )

            print("[Translation] MyMemory translation successful.")
            return translated.strip()

    except Exception as e:
        print(f"[Translation] MyMemory failed: {e}")

    raise TranslationError(
        "Translation services are currently unavailable."
    )
