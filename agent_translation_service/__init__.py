"""
agent-translation-service
=========================

A translation service for AI agents.

Detect language, translate text, localise outputs, and manage multi-language
prompts — all through a clean, Pythonic API.

Quick start
-----------
>>> from agent_translation_service import Translator, LanguageDetector, Localizer
>>> t = Translator()
>>> t.translate("Hello, world!", target_lang="fr")
'[fr] Hello, world!'
>>> d = LanguageDetector()
>>> d.detect("Bonjour le monde")["language"]
'fr'
"""

from .cache import TranslationCache
from .detector import LanguageDetector
from .localizer import Localizer
from .prompt_manager import MultilingualPromptManager
from .translator import Translator
from . import languages

__all__ = [
    "Translator",
    "LanguageDetector",
    "Localizer",
    "MultilingualPromptManager",
    "TranslationCache",
    "languages",
]

__version__ = "0.1.0"
__author__ = "DarnOsint"
__license__ = "MIT"
