"""Open-Meteo weather briefing source."""

from collections.abc import Sequence
from datetime import date
from typing import Any, cast

import httpx

from mysa_mail.briefing.models import (
    BriefingItem,
    BriefingPriority,
    BriefingSection,
    BriefingSlot,
    BriefingSourceResult,
    BriefingWarning,
    SourceHealth,
)
from mysa_mail.briefing.protocol import BriefingSource

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"
QueryParamValue = str | int | float | bool | None | Sequence[str | int | float | bool | None]


class OpenMeteoWeatherSource(BriefingSource):
    """Collect current weather and forecast from Open-Meteo."""

    def __init__(
        self,
        *,
        latitude: float = 36.4818,
        longitude: float = -94.2730,
        location_name: str = "Bella Vista, AR",
        timezone: str = "America/Chicago",
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.latitude = latitude
        self.longitude = longitude
        self.location_name = location_name
        self.timezone = timezone
        self._client = client

    @property
    def name(self) -> str:
        return "weather.open_meteo"

    async def collect(
        self,
        *,
        briefing_date: date,
        slot: BriefingSlot,
        context: dict[str, Any] | None = None,
    ) -> BriefingSourceResult:
        """Fetch weather and return a single Weather section."""
        del briefing_date, slot, context
        try:
            data = await self._fetch()
        except Exception as exc:
            return BriefingSourceResult(
                source_name=self.name,
                health=SourceHealth.FAILED,
                warnings=[
                    BriefingWarning(
                        source=self.name,
                        message="Weather source failed",
                        error_code="WEATHER_FAILED",
                        details={"error_type": type(exc).__name__},
                    )
                ],
            )

        current = data.get("current", {})
        daily = data.get("daily", {})
        temp = _float(current.get("temperature_2m"))
        condition = weather_code_to_text(_int(current.get("weather_code")))
        high = _first_float(daily.get("temperature_2m_max"), default=temp)
        low = _first_float(daily.get("temperature_2m_min"), default=temp)
        precip = _first_int(daily.get("precipitation_probability_max"), default=0)

        headline = f"{round(temp)}°F and {condition.lower()} in {self.location_name}"
        summary = f"High {round(high)}°F · Low {round(low)}°F · Precipitation {precip}%"
        priority = BriefingPriority.MEDIUM if precip >= 60 else BriefingPriority.LOW

        item = BriefingItem(
            headline=headline,
            summary=summary,
            why_it_matters=(
                "Weather affects school runs, errands, commute timing, and outdoor plans."
            ),
            recommended_action=_weather_action(condition=condition, precip=precip),
            priority=priority,
            metadata={
                "temperature_f": temp,
                "high_f": high,
                "low_f": low,
                "precipitation_chance": precip,
                "condition": condition,
                "location_name": self.location_name,
            },
        )

        return BriefingSourceResult(
            source_name=self.name,
            sections=[
                BriefingSection(
                    id="weather",
                    title="Weather",
                    icon="☀️",
                    items=[item],
                )
            ],
        )

    async def _fetch(self) -> dict[str, Any]:
        params: dict[str, QueryParamValue] = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": "temperature_2m,weather_code",
            "daily": (
                "temperature_2m_max,temperature_2m_min,"
                "precipitation_probability_max,weather_code"
            ),
            "timezone": self.timezone,
            "temperature_unit": "fahrenheit",
            "forecast_days": 7,
        }
        if self._client is not None:
            response = await self._client.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            return cast(dict[str, Any], response.json())

        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(OPEN_METEO_URL, params=params)
            response.raise_for_status()
            return cast(dict[str, Any], response.json())


def weather_code_to_text(code: int) -> str:
    """Map WMO weather code to user-facing text."""
    return {
        0: "Clear sky",
        1: "Mainly clear",
        2: "Partly cloudy",
        3: "Overcast",
        45: "Foggy",
        48: "Foggy",
        51: "Light drizzle",
        53: "Moderate drizzle",
        55: "Dense drizzle",
        61: "Slight rain",
        63: "Moderate rain",
        65: "Heavy rain",
        71: "Slight snow",
        73: "Moderate snow",
        75: "Heavy snow",
        77: "Snow grains",
        80: "Slight rain showers",
        81: "Moderate rain showers",
        82: "Violent rain showers",
        85: "Slight snow showers",
        86: "Heavy snow showers",
        95: "Thunderstorm",
        96: "Thunderstorm with hail",
        99: "Thunderstorm with heavy hail",
    }.get(code, "Unknown")


def _weather_action(*, condition: str, precip: int) -> str | None:
    if "thunderstorm" in condition.lower():
        return "Check outdoor plans and leave extra travel buffer."
    if precip >= 60:
        return "Bring rain gear and plan for wet roads."
    return None


def _int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _first_int(value: Any, *, default: int) -> int:
    if isinstance(value, list) and value:
        return _int(value[0], default=default)
    return default


def _first_float(value: Any, *, default: float) -> float:
    if isinstance(value, list) and value:
        return _float(value[0], default=default)
    return default
