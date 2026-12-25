#!/usr/bin/env python3
"""T-MY-02 - mypy over src/ under the pinned version, blocking: one program on both sides of the door.

CI (gates.yml `mypy` step) and scripts/push.sh run THIS file, each with the interpreter that holds
the hash-pinned install of requirements/ci-lint.txt (CI's `python`, the door's
`~/orchestra/lintenv/bin/python`). The instrument is resolved through `sys.executable`, and its
version is checked against the pin before any result is believed.

  exit 0  mypy ran under the pinned version and is clean
  exit 1  mypy ran under the pinned version and reports errors
  exit 2  not_measured: no single pin, wrong instrument, mypy did not run

The file keeps the name it had while a ceiling existed (T-MY-02); it holds none since D-93.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

_PIN = re.compile(r"^mypy==(\S+)")


def pinned_version(path: Path) -> str | None:
    """The `X` of the single `mypy==X` line, else None (zero or several pins)."""
    found = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        m = _PIN.match(line)
        if m:
            found.append(m.group(1).removesuffix("\\").strip())
    return found[0] if len(found) == 1 else None


def _run(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, "-m", "mypy", *args], capture_output=True, text=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--requirements", type=Path, default=ROOT / "requirements" / "ci-lint.txt",
                    help="for tests only")
    args = ap.parse_args(argv)

    pin = pinned_version(args.requirements)
    if pin is None:
        print("not_measured: no single mypy== pin in requirements/ci-lint.txt")
        return 2

    ver = _run("--version")
    m = re.match(r"mypy (\S+)", ver.stdout)
    running = m.group(1) if m else "unknown"
    if running != pin:
        print(f"instrument mismatch: running mypy {running}, pin is {pin}. Door: rebuild "
              "~/orchestra/lintenv: python3 -m venv ~/orchestra/lintenv && "
              "~/orchestra/lintenv/bin/pip install --quiet --require-hashes --only-binary=:all: "
              "-r requirements/ci-lint.txt. CI: the pin and the install come from the same file "
              "- this cannot happen there.")
        return 2

    res = _run("src", "--ignore-missing-imports", "--no-error-summary")
    out = res.stdout + res.stderr
    print(out, end="" if out.endswith("\n") or not out else "\n")
    rc = res.returncode
    if rc not in (0, 1):  # mypy's own contract: 0 clean, 1 findings, anything else did not run
        print(f"mypy DID NOT RUN (exit {rc}): not_measured, not a clean baseline")
        return 2
    if rc == 0:
        print(f"mypy: clean under mypy {pin} (pinned)")
        return 0
    count = sum(1 for line in out.splitlines() if ": error:" in line)
    print(f"mypy: {count} errors under mypy {pin} - the step is blocking (D-93)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
