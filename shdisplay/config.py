import configparser
import os
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


@dataclass
class Config:
    base_dir: str
    # Loxone
    loxone_url: str = ""
    loxone_user: str = ""
    loxone_password: str = ""
    loxone_temperature: str = ""
    # (loxone name, value that means "open", label shown on display)
    doors: List[Tuple[str, str, str]] = field(default_factory=list)
    # Google Calendar
    service_account_file: str = ""
    calendar_ids: List[str] = field(default_factory=list)
    # label -> lowercase keywords matched against event titles
    waste_kinds: Dict[str, List[str]] = field(default_factory=dict)
    # Weather (Open-Meteo)
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    # Runtime
    state_file: str = ""


def _list(value):
    return [v.strip() for v in value.split(",") if v.strip()]


def load(path):
    cp = configparser.ConfigParser()
    cp.optionxform = str  # keep case of Loxone names and waste labels
    with open(path, encoding="utf-8") as f:
        cp.read_file(f)

    base_dir = os.path.dirname(os.path.abspath(path))
    cfg = Config(base_dir=base_dir)

    if cp.has_section("loxone"):
        s = cp["loxone"]
        url = s.get("url", "")
        cfg.loxone_url = url if url.endswith("/") or not url else url + "/"
        cfg.loxone_user = s.get("username", "")
        cfg.loxone_password = s.get("password", "")
        cfg.loxone_temperature = s.get("temperature", "")

    if cp.has_section("doors"):
        # Loxone name = open value [, label]
        for name, value in cp["doors"].items():
            parts = [p.strip() for p in value.split(",", 1)]
            label = parts[1] if len(parts) > 1 and parts[1] else name
            cfg.doors.append((name, parts[0], label))

    if cp.has_section("calendar"):
        s = cp["calendar"]
        sa = s.get("service_account_file", "")
        cfg.service_account_file = os.path.join(base_dir, sa) if sa else ""
        cfg.calendar_ids = _list(s.get("calendar_ids", ""))

    if cp.has_section("waste"):
        for label, keywords in cp["waste"].items():
            cfg.waste_kinds[label] = [k.lower() for k in _list(keywords)]

    if cp.has_section("weather"):
        s = cp["weather"]
        if s.get("latitude") and s.get("longitude"):
            cfg.latitude = s.getfloat("latitude")
            cfg.longitude = s.getfloat("longitude")

    state = cp.get("general", "state_file", fallback="state/last-image.sha1")
    cfg.state_file = os.path.join(base_dir, state)
    return cfg
