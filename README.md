# sh-display

Shows outdoor temperature, weather forecast, the next waste collection and open
doors on a Waveshare 7.5" e-paper (V2, 800×480, black/white) in the entrance hall.

Runs on a Raspberry Pi 2 (Raspbian Buster, Python 3.7) as a systemd timer every
15 minutes: fetch data → draw the image with Pillow → refresh the display only if
the image changed (at least every 6 h against ghosting). No browser, no
long-running process.

| Data | Source |
|---|---|
| Outdoor temperature, doors/windows | Loxone Miniserver HTTP API (`/dev/sps/io/<name>/state`) |
| Waste collection | Google Calendar via service account |
| Weather & forecast | [Open-Meteo](https://open-meteo.com) (no API key) |

If a source fails, the rest is still shown and the header says what is missing
(e.g. "ohne Wetter").

## Layout

![calm](docs/calm.png) ![hint](docs/hint.png)

The waste column turns black the day before a collection. A black bar at the
bottom appears only when a monitored door or window is open; otherwise nothing
is shown, since not every door has a sensor.

## Setup

```sh
cp config.example.ini config.ini   # fill in Loxone, calendar, location
# put the service account key next to it as serviceAccount.json
```

Dependencies on the Pi are already part of Raspbian Buster: `python3-pil`,
`python3-requests`, `python3-cryptography`, `python3-spidev`, `python3-rpi.gpio`.
SPI must be enabled (`raspi-config` → Interface Options → SPI).

## Run

```sh
python3 -m shdisplay                              # live data → display
python3 -m shdisplay --no-display --preview a.png # live data → PNG only
python3 -m shdisplay --demo hint --no-display --preview a.png   # sample data
python3 -m shdisplay --force                      # refresh even if unchanged
```

Logs: `journalctl -u sh-display`.

## Deploy

From WSL in the repository root:

```sh
sh deploy/deploy.sh            # default target pi@10.0.0.50
```

Copies code, `config.ini` and `serviceAccount.json` to `/home/pi/sh-display`,
installs `sh-display.service` + `sh-display.timer` and runs once.

## Code

```
shdisplay/
  __main__.py      CLI, collects data, demo data
  config.py        reads config.ini
  sources/         loxone.py, gcal.py (JWT signed with cryptography), weather.py
  render.py        draws layout A with Pillow (compatible with Pillow 5.4)
  display.py       change detection + e-paper update
  epd/             Waveshare epd7in5_V2 driver (MIT) + epdconfig on RPi.GPIO
  fonts/           Inter (SIL OFL)
```
