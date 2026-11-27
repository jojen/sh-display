"""Collects the data, renders layout A and pushes it to the e-paper display.

  python3 -m shdisplay                      fetch, render, update display if changed
  python3 -m shdisplay --preview out.png    also save the image (no display needed
                                            with --no-display)
  python3 -m shdisplay --demo hint ...      use built-in sample data (calm | hint)
"""
import argparse
import logging
import os
import sys
from datetime import datetime, timedelta

from . import display, render
from .model import DayForecast, DisplayData, Pickup

log = logging.getLogger("shdisplay")


def collect(cfg):
    from .sources import gcal, loxone, weather

    data = DisplayData(now=datetime.now())
    today = data.now.date()

    if cfg.latitude is not None:
        try:
            data.outside_temp, data.current_code, data.forecast = weather.fetch(cfg.latitude, cfg.longitude)
        except Exception:
            log.exception("weather failed")
            data.errors.append("Wetter")
    else:
        data.errors.append("Wetter")

    if cfg.loxone_url:
        lox = loxone.Loxone(cfg.loxone_url, cfg.loxone_user, cfg.loxone_password)
        if cfg.loxone_temperature:
            try:
                data.outside_temp = lox.temperature(cfg.loxone_temperature)
            except Exception:
                log.exception("loxone temperature failed, using weather service value")
        try:
            data.open_doors = lox.open_doors(cfg.doors)
        except Exception:
            log.exception("loxone doors failed")
            data.errors.append("Türen")

    if cfg.service_account_file and cfg.calendar_ids:
        try:
            data.pickups = gcal.fetch_pickups(cfg.service_account_file, cfg.calendar_ids,
                                              cfg.waste_kinds, today)
        except Exception:
            log.exception("calendar failed")
            data.errors.append("Kalender")
    return data


def demo(variant):
    if variant == "hint":
        now = datetime(2026, 12, 6, 18, 15)
        d0 = now.date()
        return DisplayData(
            now=now, outside_temp=-3.2, current_code=73,
            forecast=[DayForecast(d0, 73, -5, -1), DayForecast(d0 + timedelta(1), 3, -4, 2),
                      DayForecast(d0 + timedelta(2), 0, -6, 1), DayForecast(d0 + timedelta(3), 2, -3, 3)],
            pickups=[Pickup(d0 + timedelta(1), ["Gelber Sack"]), Pickup(d0 + timedelta(4), ["Restmüll"]),
                     Pickup(d0 + timedelta(9), ["Papier"])],
            open_doors=["Garagentor", "Freisitz"])
    now = datetime(2026, 11, 26, 7, 30)
    d0 = now.date()
    return DisplayData(
        now=now, outside_temp=4.4, current_code=3,
        forecast=[DayForecast(d0, 61, 1, 6), DayForecast(d0 + timedelta(1), 3, 0, 5),
                  DayForecast(d0 + timedelta(2), 0, -2, 4), DayForecast(d0 + timedelta(3), 61, 3, 8)],
        pickups=[Pickup(d0 + timedelta(5), ["Papier"]), Pickup(d0 + timedelta(7), ["Restmüll"]),
                 Pickup(d0 + timedelta(11), ["Gelber Sack"])],
        open_doors=[])


def main():
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    p = argparse.ArgumentParser(prog="shdisplay")
    p.add_argument("--config", default=os.path.join(here, "config.ini"))
    p.add_argument("--preview", metavar="PNG", help="save the rendered image")
    p.add_argument("--no-display", action="store_true", help="do not touch the e-paper")
    p.add_argument("--force", action="store_true", help="refresh even if unchanged")
    p.add_argument("--demo", choices=["calm", "hint"], help="use sample data instead of live data")
    p.add_argument("-v", "--verbose", action="store_true")
    args = p.parse_args()

    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(levelname)s %(name)s: %(message)s")

    cfg = None
    if args.demo:
        data = demo(args.demo)
    else:
        from . import config
        cfg = config.load(args.config)
        data = collect(cfg)

    img = render.render(data)
    if args.preview:
        img.save(args.preview)
        log.info("preview saved to %s", args.preview)

    if args.no_display:
        return 0
    state_file = cfg.state_file if cfg else os.path.join(here, "state", "last-image.sha1")
    if not args.force and not display.changed(img, state_file):
        log.info("unchanged, display not refreshed")
        return 0
    display.show(img)
    display.remember(img, state_file)
    return 0


if __name__ == "__main__":
    sys.exit(main())
