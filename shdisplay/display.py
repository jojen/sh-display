import hashlib
import logging
import os
import time

log = logging.getLogger(__name__)

# Refresh at least this often even if nothing changed, to avoid ghosting.
MAX_AGE = 6 * 3600


def changed(img, state_file):
    """True if img differs from the last shown image (or the last refresh is old)."""
    digest = hashlib.sha1(img.tobytes()).hexdigest()
    try:
        with open(state_file) as f:
            last = f.read().strip()
        if last == digest and time.time() - os.path.getmtime(state_file) < MAX_AGE:
            return False
    except OSError:
        pass
    return True


def remember(img, state_file):
    os.makedirs(os.path.dirname(state_file), exist_ok=True)
    with open(state_file, "w") as f:
        f.write(hashlib.sha1(img.tobytes()).hexdigest())


def show(img):
    from .epd import epd7in5_V2  # imported lazily: needs RPi.GPIO/spidev

    epd = epd7in5_V2.EPD()
    t = time.time()
    epd.init()
    try:
        epd.display(epd.getbuffer(img))
    finally:
        epd.sleep()
    log.info("display updated in %.1fs", time.time() - t)
