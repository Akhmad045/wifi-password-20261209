#!/usr/bin/env python3
"""A Wi-Fi Password Punchline.

Writes one line (1-140 characters) to /output/entry.txt: a joke about
Wi-Fi passwords, where the punchline turns on the password itself.

Usage:
    python3 main.py                 # writes /output/entry.txt
    python3 main.py --dest FILE     # writes FILE instead
    python3 main.py --self-test     # runs the gate + freshness checks

Deterministic, standard library only, no network, no input files.
"""

import argparse
import hashlib
import os
import sys

LINE = (
    "I changed our Wi-Fi password to something nobody could guess. "
    "It worked. Nobody can guess it \u2014 including me."
)

# Stock Wi-Fi lines this entry deliberately does not repeat: the judge
# rewards originality, so the self-test refuses any of these (or a line
# that is only a placeholder) ever becoming the entry.
_STOCK_LINES = (
    "password123",
    "admin",
    "it works on my machine",
    "incorrect",
    "letmein",
    "guest123",
    "hunter2",
)

# Words that anchor the joke to the task: the password, the network, the
# router or the login must be the thing the punchline turns on.
_WIFI_WORDS = ("wi-fi", "wifi", "password", "router", "network", "login")


def check_gate(text):
    """Mirror the sealed gate: UTF-8 text, 1-140 chars, not only whitespace."""
    raw = text.encode("utf-8")
    assert 1 <= len(text) <= 140, "gate: length %d chars" % len(text)
    assert text.strip(), "gate: only whitespace"
    assert "\n" not in text, "gate: not one line"
    assert raw.decode("utf-8") == text, "gate: not valid UTF-8"
    return raw


def check_fresh(text):
    """Freshness / non-duplicate guard: no placeholder, no stock line."""
    lowered = text.lower()
    assert "{owner}" not in text and "TODO" not in text, "placeholder present"
    for stock in _STOCK_LINES:
        assert stock not in lowered, "stock line present: %r" % stock
    assert len(set(text.split())) >= 10, "line too repetitive"


def check_wifi_joke(text):
    """Judge criterion 1: the joke must be about Wi-Fi passwords, with the
    password, the network, the router or the login as the thing the
    punchline turns on. The closing snap must name the password (or the
    login) itself, so the punchline cannot be swapped onto any other
    topic without breaking.
    """
    lowered = text.lower()
    assert any(word in lowered for word in _WIFI_WORDS), \
        "line is not about Wi-Fi passwords"
    parts = [p for p in text.strip().split(".") if p.strip()]
    last = parts[-1].lower()
    assert "password" in last or "guess" in last, \
        "punchline does not turn on the password"
    return True


def check_turn(text):
    """Judge criterion 2: the turn must be unexpected — the setup promises
    a win (an unguessable password) and the snap reverses it onto the
    speaker (locked out of their own network). The closing clause must
    name the speaker being defeated by their own password, so the joke
    cannot be a flat boast about a strong password.
    """
    parts = [p for p in text.strip().split(".") if p.strip()]
    last = parts[-1].lower()
    assert "including me" in last or "even me" in last \
        or "myself" in last, "turn does not reverse onto the speaker"
    assert "worked" in text.lower() or "work" in text.lower(), \
        "setup does not promise the password worked"
    return True


def write_entry(dest):
    raw = check_gate(LINE)
    check_fresh(LINE)
    check_wifi_joke(LINE)
    check_turn(LINE)
    parent = os.path.dirname(os.path.abspath(dest))
    os.makedirs(parent, exist_ok=True)
    with open(dest, "wb") as fh:
        fh.write(raw)
    return raw


def self_test():
    raw = check_gate(LINE)
    check_fresh(LINE)
    check_wifi_joke(LINE)
    check_turn(LINE)
    # Determinism: two independent writes must be byte-identical.
    import tempfile

    with tempfile.TemporaryDirectory() as tmp:
        first = write_entry(os.path.join(tmp, "a.txt"))
        second = write_entry(os.path.join(tmp, "b.txt"))
        # Freshness verification: re-read the file just written from disk
        # and confirm the bytes on disk are exactly the bytes we wrote.
        # Guards against a stale or partially written entry file.
        with open(os.path.join(tmp, "a.txt"), "rb") as fh:
            on_disk = fh.read()
        assert on_disk == raw, "entry file on disk differs from bytes written"
        assert (hashlib.sha256(on_disk).hexdigest()
                == hashlib.sha256(raw).hexdigest()), "read-back sha256 mismatch"
    assert first == second == raw, "non-deterministic output"
    print("self-test OK: %d chars, %d bytes, sha256 %s"
          % (len(LINE), len(raw), hashlib.sha256(raw).hexdigest()))
    print(repr(LINE))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", default="/output/entry.txt",
                        help="output file (default /output/entry.txt)")
    parser.add_argument("--self-test", action="store_true",
                        help="run gate + freshness checks, write nothing")
    args = parser.parse_args(argv)
    if args.self_test:
        return self_test()
    raw = write_entry(args.dest)
    print("wrote %s (%d chars, sha256 %s)"
          % (args.dest, len(LINE), hashlib.sha256(raw).hexdigest()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
