"""External API clients with strict try/except error handling and TTL caching."""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass
import aiohttp

from app.config import settings

logger = logging.getLogger(__name__)

CBU_URL = "https://cbu.uz/uz/arkhiv-kursov-valyut/json/"
OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

_CACHE_TTL_SECONDS = 600
_currency_cache: tuple[float, dict] | None = None
_weather_cache: tuple[float, dict] | None = None


@dataclass(frozen=True)
class CurrencyRates:
    """Exchange rates returned by CBU.uz."""

    usd: float
    eur: float
    date: str
    source: str


def _weather_description(code: int) -> tuple[str, int]:
    """Map WMO weather code to Uzbek label and extra delivery minutes."""
    if code in (0, 1):
        return "☀️ Ochiq / Quyoshli", 0
    if code in (2, 3):
        return "⛅️ Bulutli", 0
    if code in (45, 48):
        return "🌫 Tuman", 5
    if 51 <= code <= 67 or 80 <= code <= 82:
        return "🌧 Yomg'ir", 10
    if 71 <= code <= 77 or 85 <= 86:
        return "❄️ Qor", 15
    if code >= 95:
        return "⛈ Momaqaldiroq", 15
    return "🌤 Mo'tadil", 0


async def fetch_currency_rates(force_refresh: bool = False) -> dict:
    """Fetch USD & EUR rates in UZS from CBU.uz with caching and fallback."""
    global _currency_cache
    now = time.monotonic()
    if not force_refresh and _currency_cache and (now - _currency_cache[0]) < _CACHE_TTL_SECONDS:
        return _currency_cache[1]

    timeout = aiohttp.ClientTimeout(total=6)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as http:
            async with http.get(CBU_URL) as resp:
                resp.raise_for_status()
                data = await resp.json()

        rates: dict[str, float] = {}
        rate_date = ""
        for item in data:
            ccy = item.get("Ccy")
            if ccy in ("USD", "EUR"):
                rates[ccy] = float(item["Rate"])
                rate_date = item.get("Date", rate_date)

        if "USD" in rates and "EUR" in rates:
            payload = {
                "usd": rates["USD"],
                "eur": rates["EUR"],
                "date": rate_date or "Bugun",
                "source": "CBU.uz (jonli)",
            }
            _currency_cache = (now, payload)
            return payload
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError) as exc:
        logger.warning("CBU.uz API xatoligi (fallback ishlatiladi): %s", exc)

    if _currency_cache:
        return _currency_cache[1]

    return {
        "usd": 12850.0,
        "eur": 13650.0,
        "date": "Zaxira kursi",
        "source": "Fallback (offline)",
    }


async def fetch_delivery_weather(force_refresh: bool = False) -> dict:
    """Fetch current weather from Open-Meteo and estimate delivery ETA."""
    global _weather_cache
    now = time.monotonic()
    if not force_refresh and _weather_cache and (now - _weather_cache[0]) < _CACHE_TTL_SECONDS:
        return _weather_cache[1]

    params = {
        "latitude": settings.city_lat,
        "longitude": settings.city_lon,
        "current_weather": "true",
    }
    timeout = aiohttp.ClientTimeout(total=6)
    try:
        async with aiohttp.ClientSession(timeout=timeout) as http:
            async with http.get(OPEN_METEO_URL, params=params) as resp:
                resp.raise_for_status()
                data = await resp.json()

        current = data["current_weather"]
        temp = float(current["temperature"])
        wind = float(current["windspeed"])
        code = int(current["weathercode"])
        condition, extra_min = _weather_description(code)
        eta_min = 30 + extra_min

        payload = {
            "city": settings.city_name,
            "temperature": round(temp, 1),
            "windspeed": round(wind, 1),
            "condition": condition,
            "eta_min": eta_min,
            "eta_max": eta_min + 15,
            "source": "Open-Meteo (jonli)",
        }
        _weather_cache = (now, payload)
        return payload
    except (aiohttp.ClientError, asyncio.TimeoutError, ValueError, KeyError, TypeError) as exc:
        logger.warning("Open-Meteo API xatoligi (fallback ishlatiladi): %s", exc)

    if _weather_cache:
        return _weather_cache[1]

    return {
        "city": settings.city_name,
        "temperature": 18.0,
        "windspeed": 5.0,
        "condition": "🌤 Mo'tadil",
        "eta_min": 30,
        "eta_max": 45,
        "source": "Fallback (offline)",
    }
