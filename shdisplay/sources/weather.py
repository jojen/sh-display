"""Weather from Open-Meteo (free, no API key)."""
from datetime import date

import requests

from ..model import DayForecast

URL = "https://api.open-meteo.com/v1/forecast"
TIMEOUT = 10


def fetch(latitude, longitude, days=4):
    """Returns (current temperature, current WMO code, [DayForecast])."""
    r = requests.get(URL, timeout=TIMEOUT, params={
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
        "timezone": "Europe/Berlin",
        "forecast_days": days,
    })
    r.raise_for_status()
    j = r.json()
    d = j["daily"]
    forecast = [
        DayForecast(
            day=date(*map(int, d["time"][i].split("-"))),
            code=int(d["weather_code"][i]),
            t_min=d["temperature_2m_min"][i],
            t_max=d["temperature_2m_max"][i],
        )
        for i in range(len(d["time"]))
    ]
    cur = j.get("current", {})
    return cur.get("temperature_2m"), cur.get("weather_code"), forecast


# WMO code -> (icon, German label)
def describe(code):
    if code is None:
        return "unknown", "–"
    if code == 0:
        return "sun", "Sonnig"
    if code in (1, 2):
        return "partly", "Heiter" if code == 1 else "Teils bewölkt"
    if code == 3:
        return "cloud", "Bewölkt"
    if code in (45, 48):
        return "fog", "Nebel"
    if 51 <= code <= 57:
        return "rain", "Niesel"
    if 61 <= code <= 67 or 80 <= code <= 82:
        return "rain", "Regen"
    if 71 <= code <= 77 or code in (85, 86):
        return "snow", "Schnee"
    if code >= 95:
        return "thunder", "Gewitter"
    return "cloud", "Bewölkt"
