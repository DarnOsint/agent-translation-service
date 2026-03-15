"""
MultilingualPromptManager — store and retrieve prompt templates per language.

Designed for AI agent pipelines that need to issue prompts in the user's
language while maintaining a canonical source in a base language (typically
English).
"""

from __future__ import annotations

from typing import Optional

from pydantic import BaseModel, field_validator

from .languages import is_supported, get_name


# ---------------------------------------------------------------------------
# Internal models
# ---------------------------------------------------------------------------

class PromptEntry(BaseModel):
    key: str
    lang: str
    text: str

    @field_validator("lang")
    @classmethod
    def lang_must_be_supported(cls, v: str) -> str:
        if not is_supported(v):
            raise ValueError(
                f"'{v}' is not a supported language code. "
                "See agent_translation_service.languages.SUPPORTED_LANGUAGES."
            )
        return v

    @field_validator("key")
    @classmethod
    def key_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Prompt key must not be empty.")
        return v.strip()

    @field_validator("text")
    @classmethod
    def text_must_not_be_empty(cls, v: str) -> str:
        if not v or not v.strip():
            raise ValueError("Prompt text must not be empty.")
        return v


# ---------------------------------------------------------------------------
# Manager
# ---------------------------------------------------------------------------

class MultilingualPromptManager:
    """
    Store, retrieve, and auto-translate named prompt templates.

    The store is an in-memory dictionary keyed by ``(prompt_key, lang_code)``.
    Prompts are validated via :class:`PromptEntry` (pydantic).

    Parameters
    ----------
    translator:
        An optional :class:`~agent_translation_service.Translator` instance
        used by :meth:`translate_missing`.  If ``None`` a new mock-provider
        Translator is created on first need.
    base_lang:
        The canonical source language for :meth:`translate_missing`.
        Defaults to ``"en"``.
    """

    def __init__(
        self,
        translator=None,
        base_lang: str = "en",
    ) -> None:
        self._store: dict[tuple[str, str], str] = {}
        self._translator = translator
        self._base_lang = base_lang

    # ------------------------------------------------------------------
    # Storage
    # ------------------------------------------------------------------

    def add_prompt(self, key: str, lang: str, text: str) -> None:
        """
        Add or update a prompt template.

        Parameters
        ----------
        key:
            Logical name for the prompt (e.g. ``"greeting"``, ``"system_prompt"``).
        lang:
            ISO 639-1 language code (e.g. ``"fr"``).
        text:
            The prompt text in *lang*.
        """
        entry = PromptEntry(key=key, lang=lang, text=text)
        self._store[(entry.key, entry.lang)] = entry.text

    def get_prompt(self, key: str, lang: str) -> Optional[str]:
        """
        Retrieve a prompt template.

        Parameters
        ----------
        key:
            Prompt key.
        lang:
            ISO 639-1 language code.

        Returns
        -------
        str if found, else None.

        Notes
        -----
        Falls back to *base_lang* automatically if no entry exists for the
        requested *lang* (but does NOT auto-translate).  Call
        :meth:`translate_missing` first to populate all variants.
        """
        # Exact match
        result = self._store.get((key, lang))
        if result is not None:
            return result
        # Fallback: base language
        return self._store.get((key, self._base_lang))

    def list_languages(self, key: str) -> list[str]:
        """
        Return all language codes for which *key* has an entry.

        Parameters
        ----------
        key:
            Prompt key.

        Returns
        -------
        Sorted list of ISO 639-1 codes.
        """
        langs = [lang for (k, lang) in self._store if k == key]
        return sorted(set(langs))

    def list_keys(self) -> list[str]:
        """Return all prompt keys currently stored."""
        return sorted({k for (k, _) in self._store})

    # ------------------------------------------------------------------
    # Auto-translation
    # ------------------------------------------------------------------

    def translate_missing(
        self,
        key: str,
        target_langs: list[str],
    ) -> dict[str, str]:
        """
        Translate *key* into every language in *target_langs* that does not
        yet have an entry.  Uses the *base_lang* variant as the source.

        Parameters
        ----------
        key:
            Prompt key to translate.
        target_langs:
            List of ISO 639-1 codes to ensure are populated.

        Returns
        -------
        dict mapping each newly translated language code -> translated text.
        Missing source text raises :class:`KeyError`.
        Unsupported language codes are skipped with a warning.
        """
        source_text = self._store.get((key, self._base_lang))
        if source_text is None:
            raise KeyError(
                f"No '{self._base_lang}' variant found for prompt key '{key}'. "
                "Add a base-language entry first with add_prompt()."
            )

        # Lazy import to avoid circular dependency
        if self._translator is None:
            from .translator import Translator
            self._translator = Translator()

        newly_translated: dict[str, str] = {}
        for lang in target_langs:
            if not is_supported(lang):
                import warnings
                warnings.warn(
                    f"Language code '{lang}' is not supported and will be skipped.",
                    stacklevel=2,
                )
                continue
            if (key, lang) in self._store:
                continue  # already exists
            translated = self._translator.translate(
                source_text,
                target_lang=lang,
                source_lang=self._base_lang,
            )
            self._store[(key, lang)] = translated
            newly_translated[lang] = translated

        return newly_translated

    # ------------------------------------------------------------------
    # Bulk operations
    # ------------------------------------------------------------------

    def export(self) -> dict[str, dict[str, str]]:
        """
        Export all stored prompts as a nested dict.

        Returns
        -------
        ``{key: {lang: text, ...}, ...}``
        """
        result: dict[str, dict[str, str]] = {}
        for (key, lang), text in self._store.items():
            result.setdefault(key, {})[lang] = text
        return result

    def import_bulk(self, data: dict[str, dict[str, str]]) -> int:
        """
        Import prompts from a nested dict (as produced by :meth:`export`).

        Parameters
        ----------
        data:
            ``{key: {lang: text, ...}, ...}``

        Returns
        -------
        int — number of entries imported.
        """
        count = 0
        for key, lang_map in data.items():
            for lang, text in lang_map.items():
                self.add_prompt(key, lang, text)
                count += 1
        return count

    # ------------------------------------------------------------------
    # Dunder helpers
    # ------------------------------------------------------------------

    def __len__(self) -> int:
        return len(self._store)

    def __repr__(self) -> str:
        keys = self.list_keys()
        return f"MultilingualPromptManager(keys={len(keys)}, entries={len(self._store)})"
