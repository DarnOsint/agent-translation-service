"""
Translator — translate text via pluggable backends.

Supported providers
-------------------
mock    No API key required.  Uses a rule-based mock engine suitable for
        development and testing.  Translations are annotated with the target
        language tag so you can see what *would* be sent to a real API.

google  Google Cloud Translation API v2 (requires GOOGLE_TRANSLATE_API_KEY or
        explicit api_key).

deepl   DeepL REST API (requires DEEPL_API_KEY or explicit api_key).

Usage
-----
>>> from agent_translation_service import Translator
>>> t = Translator()                          # mock provider
>>> t.translate("Hello!", target_lang="fr")
'[fr] Hello!'

>>> t = Translator(api_key="...", provider="google")
>>> t.translate("Hello!", target_lang="fr")
'Bonjour !'
"""

from __future__ import annotations

import os
from typing import Optional

import httpx
from pydantic import BaseModel, field_validator

from .cache import TranslationCache
from .detector import LanguageDetector
from .languages import is_supported


# ---------------------------------------------------------------------------
# Request / response models
# ---------------------------------------------------------------------------

class TranslationRequest(BaseModel):
    text: str
    target_lang: str
    source_lang: Optional[str] = None

    @field_validator("target_lang")
    @classmethod
    def target_must_be_supported(cls, v: str) -> str:
        if not is_supported(v):
            raise ValueError(
                f"'{v}' is not a supported target language code. "
                "See agent_translation_service.languages.SUPPORTED_LANGUAGES."
            )
        return v


class TranslationResult(BaseModel):
    text: str
    source_lang: str
    target_lang: str
    provider: str


# ---------------------------------------------------------------------------
# Provider backends
# ---------------------------------------------------------------------------

class _MockBackend:
    """
    Rule-based mock backend.  Returns '[<target>] <original text>' so it is
    easy to verify that the service is routing correctly in tests.
    """

    name = "mock"

    # A small set of phrase translations so examples look realistic.
    _phrases: dict[tuple[str, str], str] = {
        ("Hello, world!", "es"): "¡Hola, mundo!",
        ("Hello, world!", "fr"): "Bonjour le monde !",
        ("Hello, world!", "de"): "Hallo Welt!",
        ("Hello, world!", "it"): "Ciao, mondo!",
        ("Hello, world!", "pt"): "Olá, mundo!",
        ("Hello, world!", "ja"): "こんにちは、世界！",
        ("Hello, world!", "zh"): "你好，世界！",
        ("Hello, world!", "ar"): "مرحبًا بالعالم!",
        ("Hello, world!", "ru"): "Привет, мир!",
        ("Hello, world!", "ko"): "안녕하세요, 세계!",
        ("Good morning", "es"): "Buenos días",
        ("Good morning", "fr"): "Bonjour",
        ("Good morning", "de"): "Guten Morgen",
        ("Good morning", "ja"): "おはようございます",
        ("Good morning", "zh"): "早上好",
        ("Thank you", "es"): "Gracias",
        ("Thank you", "fr"): "Merci",
        ("Thank you", "de"): "Danke",
        ("Thank you", "ja"): "ありがとう",
        ("Thank you", "zh"): "谢谢",
        ("Thank you", "ar"): "شكراً",
        ("Goodbye", "es"): "Adiós",
        ("Goodbye", "fr"): "Au revoir",
        ("Goodbye", "de"): "Auf Wiedersehen",
        ("Goodbye", "ja"): "さようなら",
        ("Goodbye", "zh"): "再见",
        ("Translate this text for me", "es"): "Tradúceme este texto",
        ("Translate this text for me", "fr"): "Traduisez ce texte pour moi",
        ("Translate this text for me", "de"): "Übersetze diesen Text für mich",
    }

    def translate(self, text: str, target_lang: str, source_lang: Optional[str]) -> str:
        lookup = (text, target_lang)
        if lookup in self._phrases:
            return self._phrases[lookup]
        return f"[{target_lang}] {text}"


class _GoogleBackend:
    """Google Cloud Translation API v2."""

    name = "google"
    _base_url = "https://translation.googleapis.com/language/translate/v2"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def translate(self, text: str, target_lang: str, source_lang: Optional[str]) -> str:
        params: dict = {
            "q": text,
            "target": target_lang,
            "key": self._api_key,
            "format": "text",
        }
        if source_lang:
            params["source"] = source_lang

        response = httpx.post(self._base_url, params=params, timeout=15)
        response.raise_for_status()
        data = response.json()
        return data["data"]["translations"][0]["translatedText"]


class _DeepLBackend:
    """DeepL REST API."""

    name = "deepl"
    _base_url = "https://api-free.deepl.com/v2/translate"

    def __init__(self, api_key: str) -> None:
        self._api_key = api_key

    def translate(self, text: str, target_lang: str, source_lang: Optional[str]) -> str:
        payload: dict = {
            "text": [text],
            "target_lang": target_lang.upper(),
            "auth_key": self._api_key,
        }
        if source_lang:
            payload["source_lang"] = source_lang.upper()

        response = httpx.post(self._base_url, data=payload, timeout=15)
        response.raise_for_status()
        data = response.json()
        return data["translations"][0]["text"]


# ---------------------------------------------------------------------------
# Public Translator class
# ---------------------------------------------------------------------------

class Translator:
    """
    Translate text between languages using a pluggable provider backend.

    Parameters
    ----------
    api_key:
        API key for the chosen provider.  Falls back to the environment
        variable GOOGLE_TRANSLATE_API_KEY or DEEPL_API_KEY as appropriate.
        Not required for the ``mock`` provider.
    provider:
        One of ``"mock"`` (default), ``"google"``, ``"deepl"``.
    cache:
        Optional :class:`TranslationCache` instance.  Pass ``None`` to
        disable caching.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        provider: str = "mock",
        cache: Optional[TranslationCache] = None,
    ) -> None:
        provider = provider.lower()
        if provider == "mock":
            self._backend = _MockBackend()
        elif provider == "google":
            key = api_key or os.environ.get("GOOGLE_TRANSLATE_API_KEY", "")
            if not key:
                raise ValueError(
                    "Google provider requires an API key. Pass api_key= or set "
                    "GOOGLE_TRANSLATE_API_KEY in your environment."
                )
            self._backend = _GoogleBackend(key)
        elif provider == "deepl":
            key = api_key or os.environ.get("DEEPL_API_KEY", "")
            if not key:
                raise ValueError(
                    "DeepL provider requires an API key. Pass api_key= or set "
                    "DEEPL_API_KEY in your environment."
                )
            self._backend = _DeepLBackend(key)
        else:
            raise ValueError(
                f"Unknown provider '{provider}'. Choose from: mock, google, deepl."
            )

        self._provider_name = provider
        self._cache: Optional[TranslationCache] = cache if cache is not None else TranslationCache()
        self._detector = LanguageDetector()

    # ------------------------------------------------------------------
    # Core translation
    # ------------------------------------------------------------------

    def translate(
        self,
        text: str,
        target_lang: str,
        source_lang: Optional[str] = None,
    ) -> str:
        """
        Translate *text* into *target_lang*.

        Parameters
        ----------
        text:
            The text to translate.
        target_lang:
            ISO 639-1 target language code (e.g. ``"fr"``).
        source_lang:
            Optional ISO 639-1 source language code.  When omitted the
            provider will auto-detect (or the mock backend uses the detector).

        Returns
        -------
        str — the translated text.
        """
        if not text or not text.strip():
            return text

        # Validate via pydantic
        req = TranslationRequest(text=text, target_lang=target_lang, source_lang=source_lang)

        # Auto-detect source if not provided (useful for cache keying)
        detected_source = source_lang
        if detected_source is None:
            detected_source = self._detector.detect(text).get("language", "en")

        # Check cache
        if self._cache is not None:
            cached = self._cache.get(text, target_lang)
            if cached is not None:
                return cached

        # If already in target language skip the backend call
        if detected_source == target_lang:
            return text

        translated = self._backend.translate(req.text, req.target_lang, req.source_lang)

        # Store in cache
        if self._cache is not None:
            self._cache.set(text, target_lang, translated)

        return translated

    def translate_batch(
        self,
        texts: list[str],
        target_lang: str,
        source_lang: Optional[str] = None,
    ) -> list[str]:
        """
        Translate a list of texts into *target_lang*.

        Parameters
        ----------
        texts:
            List of strings to translate.
        target_lang:
            ISO 639-1 target language code.
        source_lang:
            Optional source language code applied to every item.

        Returns
        -------
        list[str] — translated texts in the same order as *texts*.
        """
        return [self.translate(t, target_lang, source_lang) for t in texts]

    def detect_language(self, text: str) -> dict:
        """
        Detect the language of *text*.

        Returns
        -------
        dict with keys:
            language    – ISO 639-1 code
            confidence  – float 0.0–1.0
            name        – human-readable language name
        """
        return self._detector.detect(text)

    # ------------------------------------------------------------------
    # Properties
    # ------------------------------------------------------------------

    @property
    def provider(self) -> str:
        """Name of the active translation provider."""
        return self._provider_name

    @property
    def cache(self) -> Optional[TranslationCache]:
        """The attached :class:`TranslationCache`, or None."""
        return self._cache

    def __repr__(self) -> str:
        return f"Translator(provider={self._provider_name!r})"
