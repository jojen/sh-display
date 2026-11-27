"""Read single values from the Loxone Miniserver via its HTTP interface.

GET <url><name>/state answers with XML like
<LL control="dev/sps/io/Haustüre/state" value="1" Code="200"/>
"""
import re
from urllib.parse import quote

import requests

TIMEOUT = 5
_VALUE = re.compile(r'value="([^"]*)"')


class Loxone:
    def __init__(self, url, user, password):
        self.url = url
        self.session = requests.Session()
        self.session.auth = (user, password)

    def state(self, name):
        r = self.session.get(self.url + quote(name) + "/state", timeout=TIMEOUT)
        r.raise_for_status()
        r.encoding = "utf-8"  # Miniserver sends UTF-8 without declaring a charset
        m = _VALUE.search(r.text)
        if not m:
            raise ValueError("unexpected Loxone answer for %r: %s" % (name, r.text[:200]))
        return m.group(1)

    def temperature(self, name):
        # Values may carry a unit ("4.3°") depending on the block configuration.
        m = re.search(r"-?\d+(?:[.,]\d+)?", self.state(name))
        if not m:
            raise ValueError("no number in Loxone value for %r" % name)
        return float(m.group(0).replace(",", "."))

    def open_doors(self, doors):
        """doors: list of (loxone name, open value, label). Returns labels of open ones."""
        return [label for name, open_value, label in doors if self.state(name) == open_value]
