## 💖 Support This Project — Donations Keep It Free!

Built for the developer and AI agent community. If this saved you hours of work, please consider donating:

- **Bitcoin (BTC):** `bc1pzwa89e05x3ym25729tdduc0t77ktpe2xf24mwlw6ryamx3dz6v9q478eul`
- **Solana (SOL):** `DScse4Skd1JpW3sc7RrdMeJdZVkUpXw6X98B28Uv9Gmp`

Every contribution keeps this project free and actively maintained. Thank you! 🙏

---

# agent-translation-service

A translation service built for AI agents — detect language, translate text, localise outputs, and manage multi-language prompts. Designed to slot cleanly into any agentic pipeline with a simple, Pythonic API.

---

## Features

- **Language Detection** — identify language from text with confidence scores and ranked candidates
- **Translation** — translate single texts or batches; auto-detect source language
- **Localisation** — format dates, numbers, and currencies per locale
- **Multilingual Prompt Manager** — store, retrieve, and auto-translate prompt templates per language
- **Translation Cache** — in-memory cache with hit/miss statistics to reduce redundant API calls
- **Language Registry** — 100+ supported languages, RTL list, code↔name lookups

---

## Installation

```bash
pip install -r requirements.txt
```

> This library ships as a local package. Install dependencies, then import directly from your project.

---

## Quick Start

```python
from agent_translation_service import Translator, LanguageDetector, Localizer

# Detect language
detector = LanguageDetector()
result = detector.detect("Bonjour le monde")
print(result)  # {"language": "fr", "confidence": 0.97, "name": "French"}

# Translate text
translator = Translator()
translated = translator.translate("Hello, world!", target_lang="es")
print(translated)  # "¡Hola, mundo!"

# Batch translate
texts = ["Good morning", "Thank you", "Goodbye"]
results = translator.translate_batch(texts, target_lang="de")

# Localise output
localizer = Localizer()
from datetime import date
print(localizer.format_date(date(2025, 3, 15), locale="fr_FR"))   # 15 mars 2025
print(localizer.format_number(1234567.89, locale="de_DE"))         # 1.234.567,89
print(localizer.format_currency(99.99, "EUR", locale="de_DE"))     # 99,99 €
```

---

## Module Reference

### `Translator`

```python
from agent_translation_service import Translator

t = Translator(api_key="...", provider="google")  # provider: "google" | "deepl" | "mock"

t.translate(text, target_lang, source_lang=None)   # -> str
t.translate_batch(texts, target_lang, source_lang=None)  # -> list[str]
t.detect_language(text)   # -> dict {language, confidence, name}
```

### `LanguageDetector`

```python
from agent_translation_service import LanguageDetector

d = LanguageDetector()

d.detect(text)                      # -> dict {language, confidence, name}
d.get_confidence(text, lang)        # -> float 0.0–1.0
d.is_language(text, lang)           # -> bool
d.get_top_candidates(text, n=3)     # -> list[dict]
```

### `Localizer`

```python
from agent_translation_service import Localizer

loc = Localizer()

loc.localize(text, locale)                          # -> str (transliterate/adapt text)
loc.format_date(date, locale)                       # -> str
loc.format_number(n, locale)                        # -> str
loc.format_currency(amount, currency, locale)       # -> str
```

### `MultilingualPromptManager`

```python
from agent_translation_service import MultilingualPromptManager

pm = MultilingualPromptManager()

pm.add_prompt(key, lang, text)                      # store a prompt variant
pm.get_prompt(key, lang)                            # -> str | None
pm.list_languages(key)                              # -> list[str]
pm.translate_missing(key, target_langs)             # -> dict[lang, translated_text]
```

### `TranslationCache`

```python
from agent_translation_service import TranslationCache

cache = TranslationCache(max_size=1000)

cache.get(text, lang)               # -> str | None
cache.set(text, lang, translation)  # store entry
cache.get_stats()                   # -> dict {hits, misses, size, hit_rate}
cache.clear()                       # flush all entries
```

### `LanguageInfo` / `languages`

```python
from agent_translation_service.languages import (
    SUPPORTED_LANGUAGES,
    get_name,
    get_code,
    is_supported,
    rtl_languages,
)

get_name("fr")           # -> "French"
get_code("French")       # -> "fr"
is_supported("zh")       # -> True
"ar" in rtl_languages    # -> True
```

---

## Examples

```bash
python examples/translate_text.py
python examples/multilingual_agent.py
```

---

## Project Structure

```
agent-translation-service/
├── agent_translation_service/
│   ├── __init__.py
│   ├── translator.py
│   ├── detector.py
│   ├── localizer.py
│   ├── prompt_manager.py
│   ├── cache.py
│   └── languages.py
├── examples/
│   ├── translate_text.py
│   └── multilingual_agent.py
├── requirements.txt
├── .gitignore
├── LICENSE
└── README.md
```

---

## Provider Support

| Provider | Env Var | Notes |
|---|---|---|
| `mock` | — | Default; rule-based, no API key needed |
| `google` | `GOOGLE_TRANSLATE_API_KEY` | Cloud Translation API v2 |
| `deepl` | `DEEPL_API_KEY` | DeepL REST API |

Set the provider and key when constructing `Translator`:

```python
import os
from agent_translation_service import Translator

t = Translator(api_key=os.environ["GOOGLE_TRANSLATE_API_KEY"], provider="google")
```

---

## License

MIT License — see [LICENSE](LICENSE)

---

## Contributing

Pull requests welcome. Please open an issue first to discuss major changes.

---

*Built with care for the AI agent developer community.*
