"""
examples/translate_text.py
==========================

Demonstrates core translation, language detection, and caching.

Run:
    python examples/translate_text.py
"""

from __future__ import annotations

import sys
import os

# Allow running from the project root without installing the package.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from agent_translation_service import Translator, LanguageDetector, TranslationCache
from agent_translation_service.languages import get_name, is_supported, rtl_languages


def separator(title: str = "") -> None:
    width = 60
    if title:
        print(f"\n{'=' * 4} {title} {'=' * (width - len(title) - 6)}")
    else:
        print("=" * width)


# ---------------------------------------------------------------------------
# 1. Language detection
# ---------------------------------------------------------------------------
separator("Language Detection")

detector = LanguageDetector()

sample_texts = [
    "The quick brown fox jumps over the lazy dog.",
    "Le renard brun rapide saute par-dessus le chien paresseux.",
    "Der schnelle braune Fuchs springt über den faulen Hund.",
    "El rápido zorro marrón salta sobre el perro perezoso.",
    "Привет, как дела? Я изучаю Python и агентные системы.",
    "こんにちは世界！Pythonと翻訳サービスのデモです。",
    "مرحبا بالعالم! هذا مثال على خدمة الترجمة.",
]

for text in sample_texts:
    result = detector.detect(text)
    rtl_marker = " [RTL]" if result["language"] in rtl_languages else ""
    print(
        f"  [{result['language']}] {result['name']}{rtl_marker}"
        f"  (confidence: {result['confidence']:.0%})"
    )
    snippet = text[:50] + ("..." if len(text) > 50 else "")
    print(f"       \"{snippet}\"")

# ---------------------------------------------------------------------------
# 2. Top candidates
# ---------------------------------------------------------------------------
separator("Top Candidates")

ambiguous = "In de stad zijn veel mensen."  # Dutch
candidates = detector.get_top_candidates(ambiguous, n=4)
print(f"  Text: \"{ambiguous}\"")
for c in candidates:
    print(f"    {c['language']:6s}  {c['name']:<20s}  {c['confidence']:.0%}")

# ---------------------------------------------------------------------------
# 3. Single translation
# ---------------------------------------------------------------------------
separator("Single Translation (mock provider)")

translator = Translator()  # default: mock provider

pairs = [
    ("Hello, world!", "es"),
    ("Hello, world!", "fr"),
    ("Hello, world!", "de"),
    ("Hello, world!", "ja"),
    ("Hello, world!", "ar"),
    ("Hello, world!", "ru"),
    ("Hello, world!", "zh"),
    ("Good morning", "de"),
    ("Thank you", "fr"),
    ("Goodbye", "ja"),
]

for text, lang in pairs:
    translated = translator.translate(text, target_lang=lang)
    print(f"  [{lang}] {text!r:30s} -> {translated!r}")

# ---------------------------------------------------------------------------
# 4. Batch translation
# ---------------------------------------------------------------------------
separator("Batch Translation")

batch = ["Good morning", "Thank you", "Goodbye"]
print(f"  Source texts: {batch}")

for target in ("es", "fr", "de", "ja", "zh"):
    results = translator.translate_batch(batch, target_lang=target)
    print(f"  [{target}] {results}")

# ---------------------------------------------------------------------------
# 5. Auto-detect source language
# ---------------------------------------------------------------------------
separator("Auto-detect Source Language")

foreign_texts = [
    "Bonjour le monde !",
    "Hallo Welt!",
    "¡Hola, mundo!",
]
for ft in foreign_texts:
    detected = translator.detect_language(ft)
    print(
        f"  Detected {detected['name']} ({detected['language']})"
        f" in: \"{ft}\""
    )

# ---------------------------------------------------------------------------
# 6. Cache statistics
# ---------------------------------------------------------------------------
separator("Cache Statistics")

# Translate some repeated texts to fill the cache
for _ in range(3):
    translator.translate("Hello, world!", target_lang="es")

translator.translate("Thank you", target_lang="fr")
translator.translate("Thank you", target_lang="de")

stats = translator.cache.get_stats()
print(f"  Cache size   : {stats['size']} / {stats['max_size']}")
print(f"  Cache hits   : {stats['hits']}")
print(f"  Cache misses : {stats['misses']}")
print(f"  Hit rate     : {stats['hit_rate']:.0%}")

# ---------------------------------------------------------------------------
# 7. Language registry helpers
# ---------------------------------------------------------------------------
separator("Language Registry")

codes = ["fr", "ar", "zh", "xx", "de", "ja", "ur"]
for code in codes:
    name = get_name(code)
    supported = is_supported(code)
    rtl = code in rtl_languages
    print(
        f"  {code:6s}  supported={str(supported):<5s}  rtl={str(rtl):<5s}"
        f"  name={name or 'N/A'}"
    )

separator()
print("Done. Run examples/multilingual_agent.py for the agent workflow demo.")
