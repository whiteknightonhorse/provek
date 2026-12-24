"""/.well-known/security.txt exists and has not expired.

A TIME BOMB BY DESIGN, like the liveness tests: RFC 9116 requires `Expires`, and a file that
outlived it is worse than none. When this goes red, renew `Expires` (one year ahead) in
web/public/.well-known/security.txt.
"""
from __future__ import annotations

import datetime as dt
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parents[1]
SEC = ROOT / "web" / "public" / ".well-known" / "security.txt"


def _fields() -> dict[str, str]:
    assert SEC.is_file(), "web/public/.well-known/security.txt is missing"
    out = {}
    for line in SEC.read_text(encoding="utf-8").splitlines():
        if ":" in line and not line.startswith("#"):
            k, v = line.split(":", 1)
            out[k.strip()] = v.strip()
    return out


def _contacts() -> list[str]:
    """Every `Contact:` value in file order - RFC 9116 reads the order as preference."""
    return [line.split(":", 1)[1].strip()
            for line in SEC.read_text(encoding="utf-8").splitlines()
            if line.startswith("Contact:")]


def test_required_fields_present():
    f = _fields()
    assert _contacts() == ["https://github.com/whiteknightonhorse/provek/security/advisories/new",
                           "mailto:support@provek.dev"]
    assert f["Canonical"] == "https://provek.dev/.well-known/security.txt"
    assert "SECURITY.md" in f["Policy"]


def test_expires_parses_and_is_in_the_future():
    expires = dt.datetime.fromisoformat(_fields()["Expires"].replace("Z", "+00:00"))
    assert expires > dt.datetime.now(dt.timezone.utc), f"security.txt expired {expires}"


def test_one_address_on_every_surface():
    texts = {p.name: p.read_text(encoding="utf-8")
             for p in (ROOT / "SECURITY.md", SEC, ROOT / "provek.json")}
    for name, text in texts.items():
        found = set(re.findall(r"[A-Za-z0-9._+-]+@provek\.dev", text))
        assert found == {"support@provek.dev"}, f"{name} names {sorted(found)}"
    # Whitespace is folded so that a line wrap cannot hide or split a sentence.
    policy = " ".join(texts["SECURITY.md"].split())
    assert "There is no second channel published today" not in policy
    assert "No email address" not in policy
    assert re.search(r"on \d{4}-\d{2}-\d{2} arrived", policy), "no dated proof of receipt"
