"""Local language check: block input that's clearly in the wrong language."""

from lingua import Language, LanguageDetectorBuilder

_LANGS = {"English": Language.ENGLISH, "French": Language.FRENCH}
_detector = LanguageDetectorBuilder.from_languages(*_LANGS.values()).build()


def is_wrong_language(text: str, expected: str, threshold: float = 0.65) -> bool:
    """True only if the text is confidently the other language. Ambiguous text passes."""
    other = "French" if expected == "English" else "English"
    return _detector.compute_language_confidence(text, _LANGS[other]) >= threshold