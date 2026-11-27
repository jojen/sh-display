from dataclasses import dataclass, field
from datetime import date, datetime
from typing import List, Optional


@dataclass
class DayForecast:
    day: date
    code: int  # WMO weather code
    t_min: float
    t_max: float


@dataclass
class Pickup:
    day: date
    kinds: List[str]  # e.g. ["Papier", "Gelber Sack"] if collected on the same day


@dataclass
class DisplayData:
    now: datetime
    outside_temp: Optional[float] = None
    current_code: Optional[int] = None
    forecast: List[DayForecast] = field(default_factory=list)
    pickups: List[Pickup] = field(default_factory=list)
    # None = status unknown (Loxone not reachable), [] = all closed
    open_doors: Optional[List[str]] = None
    errors: List[str] = field(default_factory=list)
