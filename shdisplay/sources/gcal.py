"""Waste collection dates from Google Calendar via a service account.

Uses only requests + cryptography (both preinstalled on Raspbian) to sign
the OAuth JWT, so google-auth / google-api-python-client are not needed.
"""
import base64
import json
import time
from datetime import date, datetime, timedelta, timezone
from urllib.parse import quote

import requests
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding

from ..model import Pickup

SCOPE = "https://www.googleapis.com/auth/calendar.readonly"
TIMEOUT = 10


def _b64(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=")


def _access_token(sa):
    now = int(time.time())
    header = {"alg": "RS256", "typ": "JWT"}
    claims = {
        "iss": sa["client_email"],
        "scope": SCOPE,
        "aud": sa["token_uri"],
        "iat": now,
        "exp": now + 3600,
    }
    signing_input = _b64(json.dumps(header).encode()) + b"." + _b64(json.dumps(claims).encode())
    key = serialization.load_pem_private_key(
        sa["private_key"].encode(), password=None, backend=default_backend())
    signature = key.sign(signing_input, padding.PKCS1v15(), hashes.SHA256())
    assertion = (signing_input + b"." + _b64(signature)).decode()

    r = requests.post(sa["token_uri"], timeout=TIMEOUT, data={
        "grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
        "assertion": assertion,
    })
    r.raise_for_status()
    return r.json()["access_token"]


def _event_day(event):
    start = event.get("start", {})
    if "date" in start:
        return date(*map(int, start["date"].split("-")))
    if "dateTime" in start:
        return datetime.fromisoformat(start["dateTime"].replace("Z", "+00:00")).date()
    return None


def _kind(summary, waste_kinds):
    s = summary.lower()
    for label, keywords in waste_kinds.items():
        if any(k in s for k in keywords):
            return label
    return None


def fetch_pickups(service_account_file, calendar_ids, waste_kinds, today, days=28):
    with open(service_account_file, encoding="utf-8") as f:
        sa = json.load(f)
    headers = {"Authorization": "Bearer " + _access_token(sa)}

    start = datetime.combine(today, datetime.min.time()).astimezone(timezone.utc)
    end = start + timedelta(days=days)
    by_day = {}
    for cal_id in calendar_ids:
        r = requests.get(
            "https://www.googleapis.com/calendar/v3/calendars/%s/events" % quote(cal_id, safe=""),
            headers=headers, timeout=TIMEOUT, params={
                "timeMin": start.isoformat(),
                "timeMax": end.isoformat(),
                "singleEvents": "true",
                "orderBy": "startTime",
                "maxResults": 100,
            })
        r.raise_for_status()
        for event in r.json().get("items", []):
            kind = _kind(event.get("summary", ""), waste_kinds)
            day = _event_day(event)
            if kind and day and day >= today:
                kinds = by_day.setdefault(day, [])
                if kind not in kinds:
                    kinds.append(kind)

    return [Pickup(day=d, kinds=by_day[d]) for d in sorted(by_day)]
