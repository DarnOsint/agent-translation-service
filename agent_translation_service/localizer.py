"""
Localizer — format dates, numbers, and currencies according to locale conventions.

The localizer intentionally avoids requiring the ``babel`` or ``locale``
system packages so it works out-of-the-box in constrained environments.
Locale data is embedded directly as lookup tables.

For a full ICU-compliant implementation in production, swap the formatting
methods for ``babel.dates``, ``babel.numbers`` etc while keeping the same
public interface.
"""

from __future__ import annotations

import re
from datetime import date, datetime
from typing import Union


# ---------------------------------------------------------------------------
# Locale data tables
# ---------------------------------------------------------------------------

# Decimal separator, thousands separator, and date format per locale.
# Format strings use strftime codes.
_LOCALE_DATA: dict[str, dict] = {
    # locale_id: {decimal, thousands, date_fmt, currency_pos}
    #   currency_pos: "before" | "after" | "before_space" | "after_space"
    "en_US": {"decimal": ".", "thousands": ",",  "date_fmt": "%B %-d, %Y",       "currency_pos": "before"},
    "en_GB": {"decimal": ".", "thousands": ",",  "date_fmt": "%-d %B %Y",        "currency_pos": "before"},
    "en_AU": {"decimal": ".", "thousands": ",",  "date_fmt": "%-d %B %Y",        "currency_pos": "before"},
    "fr_FR": {"decimal": ",", "thousands": "\u202f","date_fmt": "%-d %B %Y",     "currency_pos": "after_space"},
    "fr_CA": {"decimal": ",", "thousands": "\u202f","date_fmt": "%Y-%m-%d",      "currency_pos": "after_space"},
    "de_DE": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d. %B %Y",       "currency_pos": "after_space"},
    "de_AT": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d. %B %Y",       "currency_pos": "after_space"},
    "de_CH": {"decimal": ".", "thousands": "'",  "date_fmt": "%-d. %B %Y",       "currency_pos": "before_space"},
    "es_ES": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d de %B de %Y",  "currency_pos": "after_space"},
    "es_MX": {"decimal": ".", "thousands": ",",  "date_fmt": "%-d de %B de %Y",  "currency_pos": "before"},
    "es_AR": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d de %B de %Y",  "currency_pos": "before_space"},
    "pt_BR": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d de %B de %Y",  "currency_pos": "before_space"},
    "pt_PT": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d de %B de %Y",  "currency_pos": "before_space"},
    "it_IT": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "before_space"},
    "nl_NL": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "after_space"},
    "nl_BE": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "after_space"},
    "ru_RU": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d %B %Y г.",  "currency_pos": "after_space"},
    "zh_CN": {"decimal": ".", "thousands": ",",  "date_fmt": "%Y年%m月%d日",      "currency_pos": "before"},
    "zh_TW": {"decimal": ".", "thousands": ",",  "date_fmt": "%Y年%m月%d日",      "currency_pos": "before"},
    "ja_JP": {"decimal": ".", "thousands": ",",  "date_fmt": "%Y年%m月%d日",      "currency_pos": "before"},
    "ko_KR": {"decimal": ".", "thousands": ",",  "date_fmt": "%Y년 %m월 %d일",    "currency_pos": "before"},
    "ar_SA": {"decimal": ".", "thousands": ",",  "date_fmt": "%d %B %Y",         "currency_pos": "after_space"},
    "he_IL": {"decimal": ".", "thousands": ",",  "date_fmt": "%-d %B %Y",        "currency_pos": "before_space"},
    "hi_IN": {"decimal": ".", "thousands": ",",  "date_fmt": "%-d %B %Y",        "currency_pos": "before"},
    "tr_TR": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "after_space"},
    "pl_PL": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d %B %Y",     "currency_pos": "after_space"},
    "sv_SE": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d %B %Y",     "currency_pos": "after_space"},
    "da_DK": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d. %B %Y",       "currency_pos": "after_space"},
    "fi_FI": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d. %B %Y",    "currency_pos": "after_space"},
    "nb_NO": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d. %B %Y",    "currency_pos": "after_space"},
    "cs_CZ": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d. %B %Y",    "currency_pos": "after_space"},
    "ro_RO": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "after_space"},
    "hu_HU": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%Y. %B %-d.",   "currency_pos": "after_space"},
    "uk_UA": {"decimal": ",", "thousands": "\u00a0","date_fmt": "%-d %B %Y р.",  "currency_pos": "after_space"},
    "el_GR": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "after_space"},
    "id_ID": {"decimal": ",", "thousands": ".",  "date_fmt": "%-d %B %Y",        "currency_pos": "before"},
    "vi_VN": {"decimal": ",", "thousands": ".",  "date_fmt": "ngày %-d tháng %m năm %Y", "currency_pos": "after_space"},
    "th_TH": {"decimal": ".", "thousands": ",",  "date_fmt": "%-d %B %Y",        "currency_pos": "before"},
}

# Month name translations for selected locales.
_MONTH_NAMES: dict[str, list[str]] = {
    "en_US": ["January","February","March","April","May","June","July","August","September","October","November","December"],
    "en_GB": ["January","February","March","April","May","June","July","August","September","October","November","December"],
    "en_AU": ["January","February","March","April","May","June","July","August","September","October","November","December"],
    "fr_FR": ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"],
    "fr_CA": ["janvier","février","mars","avril","mai","juin","juillet","août","septembre","octobre","novembre","décembre"],
    "de_DE": ["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"],
    "de_AT": ["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"],
    "de_CH": ["Januar","Februar","März","April","Mai","Juni","Juli","August","September","Oktober","November","Dezember"],
    "es_ES": ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"],
    "es_MX": ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"],
    "es_AR": ["enero","febrero","marzo","abril","mayo","junio","julio","agosto","septiembre","octubre","noviembre","diciembre"],
    "pt_BR": ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"],
    "pt_PT": ["janeiro","fevereiro","março","abril","maio","junho","julho","agosto","setembro","outubro","novembro","dezembro"],
    "it_IT": ["gennaio","febbraio","marzo","aprile","maggio","giugno","luglio","agosto","settembre","ottobre","novembre","dicembre"],
    "nl_NL": ["januari","februari","maart","april","mei","juni","juli","augustus","september","oktober","november","december"],
    "nl_BE": ["januari","februari","maart","april","mei","juni","juli","augustus","september","oktober","november","december"],
    "ru_RU": ["января","февраля","марта","апреля","мая","июня","июля","августа","сентября","октября","ноября","декабря"],
    "zh_CN": ["01","02","03","04","05","06","07","08","09","10","11","12"],
    "zh_TW": ["01","02","03","04","05","06","07","08","09","10","11","12"],
    "ja_JP": ["01","02","03","04","05","06","07","08","09","10","11","12"],
    "ko_KR": ["01","02","03","04","05","06","07","08","09","10","11","12"],
    "ar_SA": ["يناير","فبراير","مارس","أبريل","مايو","يونيو","يوليو","أغسطس","سبتمبر","أكتوبر","نوفمبر","ديسمبر"],
    "he_IL": ["ינואר","פברואר","מרץ","אפריל","מאי","יוני","יולי","אוגוסט","ספטמבר","אוקטובר","נובמבר","דצמבר"],
    "hi_IN": ["जनवरी","फ़रवरी","मार्च","अप्रैल","मई","जून","जुलाई","अगस्त","सितंबर","अक्तूबर","नवंबर","दिसंबर"],
    "tr_TR": ["Ocak","Şubat","Mart","Nisan","Mayıs","Haziran","Temmuz","Ağustos","Eylül","Ekim","Kasım","Aralık"],
    "pl_PL": ["stycznia","lutego","marca","kwietnia","maja","czerwca","lipca","sierpnia","września","października","listopada","grudnia"],
    "sv_SE": ["januari","februari","mars","april","maj","juni","juli","augusti","september","oktober","november","december"],
    "da_DK": ["januar","februar","marts","april","maj","juni","juli","august","september","oktober","november","december"],
    "fi_FI": ["tammikuuta","helmikuuta","maaliskuuta","huhtikuuta","toukokuuta","kesäkuuta","heinäkuuta","elokuuta","syyskuuta","lokakuuta","marraskuuta","joulukuuta"],
    "nb_NO": ["januar","februar","mars","april","mai","juni","juli","august","september","oktober","november","desember"],
    "cs_CZ": ["ledna","února","března","dubna","května","června","července","srpna","září","října","listopadu","prosince"],
    "ro_RO": ["ianuarie","februarie","martie","aprilie","mai","iunie","iulie","august","septembrie","octombrie","noiembrie","decembrie"],
    "hu_HU": ["január","február","március","április","május","június","július","augusztus","szeptember","október","november","december"],
    "uk_UA": ["січня","лютого","березня","квітня","травня","червня","липня","серпня","вересня","жовтня","листопада","грудня"],
    "el_GR": ["Ιανουαρίου","Φεβρουαρίου","Μαρτίου","Απριλίου","Μαΐου","Ιουνίου","Ιουλίου","Αυγούστου","Σεπτεμβρίου","Οκτωβρίου","Νοεμβρίου","Δεκεμβρίου"],
    "id_ID": ["Januari","Februari","Maret","April","Mei","Juni","Juli","Agustus","September","Oktober","November","Desember"],
    "vi_VN": ["01","02","03","04","05","06","07","08","09","10","11","12"],
    "th_TH": ["มกราคม","กุมภาพันธ์","มีนาคม","เมษายน","พฤษภาคม","มิถุนายน","กรกฎาคม","สิงหาคม","กันยายน","ตุลาคม","พฤศจิกายน","ธันวาคม"],
}

# Currency symbol table
_CURRENCY_SYMBOLS: dict[str, str] = {
    "USD": "$", "EUR": "€", "GBP": "£", "JPY": "¥", "CNY": "¥",
    "KRW": "₩", "INR": "₹", "RUB": "₽", "BRL": "R$", "CAD": "CA$",
    "AUD": "A$", "CHF": "CHF", "SEK": "kr", "NOK": "kr", "DKK": "kr",
    "PLN": "zł", "CZK": "Kč", "HUF": "Ft", "TRY": "₺", "MXN": "$",
    "ARS": "$", "CLP": "$", "COP": "$", "PEN": "S/", "VND": "₫",
    "THB": "฿", "IDR": "Rp", "MYR": "RM", "SGD": "S$", "HKD": "HK$",
    "NZD": "NZ$", "ZAR": "R", "NGN": "₦", "GHS": "₵", "KES": "KSh",
    "EGP": "£", "SAR": "﷼", "AED": "د.إ", "ILS": "₪", "UAH": "₴",
    "RON": "lei", "BGN": "лв", "HRK": "kn", "ISK": "kr",
}


def _resolve_locale(locale: str) -> str:
    """Normalise locale string and fall back gracefully."""
    locale = locale.replace("-", "_")
    if locale in _LOCALE_DATA:
        return locale
    # Try language-only match e.g. "fr" -> "fr_FR"
    lang = locale.split("_")[0]
    for key in _LOCALE_DATA:
        if key.startswith(lang + "_"):
            return key
    return "en_US"


def _format_decimal(n: float, decimal_sep: str, thousands_sep: str, decimals: int = 2) -> str:
    """Format a number using custom separators."""
    if decimals == 0:
        int_part = f"{int(round(n)):,}"
    else:
        fmt = f"{{:,.{decimals}f}}"
        formatted = fmt.format(n)
        if "." in formatted:
            int_part, dec_part = formatted.split(".")
        else:
            int_part, dec_part = formatted, "0" * decimals

    # Replace default separators
    int_part = int_part.replace(",", thousands_sep)

    if decimals == 0:
        return int_part
    return f"{int_part}{decimal_sep}{dec_part}"


class Localizer:
    """
    Format text, dates, numbers, and currencies according to a locale.

    All methods accept a *locale* parameter in the form ``"en_US"`` or
    ``"fr_FR"``.  Language-only codes (``"fr"``) are supported and resolve
    to the primary territory variant.
    """

    def localize(self, text: str, locale: str) -> str:
        """
        Return *text* with locale-appropriate adaptations.

        Currently this annotates the text with the resolved locale tag and
        handles basic RTL marker insertion.  For a production implementation
        replace this with a transliteration or Unicode BIDI adapter.

        Parameters
        ----------
        text:
            Text to localise.
        locale:
            Target locale (e.g. ``"ar_SA"``).

        Returns
        -------
        str — localised text.
        """
        resolved = _resolve_locale(locale)
        lang = resolved.split("_")[0]
        from .languages import is_rtl
        if is_rtl(lang):
            # Wrap in Unicode RLM marker for correct bidi rendering
            return f"\u200f{text}\u200f"
        return text

    def format_date(self, d: Union[date, datetime], locale: str) -> str:
        """
        Format a :class:`datetime.date` or :class:`datetime.datetime`
        according to *locale* conventions.

        Parameters
        ----------
        d:
            Date to format.
        locale:
            Target locale (e.g. ``"fr_FR"``).

        Returns
        -------
        str — formatted date string.
        """
        resolved = _resolve_locale(locale)
        data = _LOCALE_DATA[resolved]
        month_names = _MONTH_NAMES.get(resolved, _MONTH_NAMES["en_US"])

        fmt = data["date_fmt"]
        # Replace %B with localised month name before calling strftime
        # (strftime uses the C locale for month names on some systems)
        localised_month = month_names[d.month - 1]
        fmt_with_month = fmt.replace("%B", localised_month)

        # Handle %-d (Linux) / %e (some systems) — day without leading zero
        day_no_pad = str(d.day)
        fmt_with_month = fmt_with_month.replace("%-d", day_no_pad)
        fmt_with_month = fmt_with_month.replace("%e", day_no_pad)

        # Let strftime handle the rest (%Y, %m, %d, etc.)
        # Avoid %-d passing through to strftime on non-Linux by pre-replacing.
        result = d.strftime(fmt_with_month)
        return result

    def format_number(self, n: float, locale: str, decimals: int = 2) -> str:
        """
        Format a number according to *locale* conventions.

        Parameters
        ----------
        n:
            Number to format.
        locale:
            Target locale (e.g. ``"de_DE"``).
        decimals:
            Number of decimal places (default 2).

        Returns
        -------
        str — formatted number string.
        """
        resolved = _resolve_locale(locale)
        data = _LOCALE_DATA[resolved]
        return _format_decimal(n, data["decimal"], data["thousands"], decimals)

    def format_currency(self, amount: float, currency: str, locale: str) -> str:
        """
        Format a monetary amount with currency symbol according to *locale*.

        Parameters
        ----------
        amount:
            Monetary amount.
        currency:
            ISO 4217 currency code (e.g. ``"EUR"``).
        locale:
            Target locale (e.g. ``"de_DE"``).

        Returns
        -------
        str — formatted currency string (e.g. ``"1.234,56 €"``).
        """
        resolved = _resolve_locale(locale)
        data = _LOCALE_DATA[resolved]
        symbol = _CURRENCY_SYMBOLS.get(currency.upper(), currency)

        # JPY and KRW are typically displayed without decimal places.
        decimals = 0 if currency.upper() in ("JPY", "KRW", "VND", "IDR") else 2
        formatted_amount = _format_decimal(amount, data["decimal"], data["thousands"], decimals)

        pos = data["currency_pos"]
        if pos == "before":
            return f"{symbol}{formatted_amount}"
        elif pos == "before_space":
            return f"{symbol} {formatted_amount}"
        elif pos == "after":
            return f"{formatted_amount}{symbol}"
        else:  # after_space
            return f"{formatted_amount} {symbol}"
