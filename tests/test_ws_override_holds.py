"""T-DEP-25 - the `ws` override holds, and says when it must go.

`web/package.json` overrides `ws` to 8.23.4. `viem` asks `8.23.1` exactly, so no version it accepts
carries the fix for GHSA-rx28-c24h-x234 and GHSA-w7p6-25gg-jppr (fixed in 8.23.2), or for
GHSA-25qv-j4h4-x525 and GHSA-8862-65x6-997w (fixed in 8.23.4).

The override stands outside the version the parent declares, and Dependabot does not maintain it.
Remove it when `viem` itself asks for `ws` 8.23.4 or above.

This file does not judge the other keys of `overrides`: the whole map is held by
tests/test_node_html_parser_override_holds.py. It reads the two files only. Whether the build works
under the override is not measured here.
"""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_JSON = ROOT / "web" / "package.json"
PACKAGE_LOCK = ROOT / "web" / "package-lock.json"

OVERRIDDEN = "8.23.4"
ENTRY = "node_modules/ws"
PARENT = "node_modules/viem"


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def override_problems(package: dict, lock: dict) -> list[str]:
    """Every way the override and the lock can stop saying the same thing. Empty means they agree."""
    packages = lock.get("packages")
    if not packages:
        return ["the lock's `packages` map is empty, so nothing was checked"]
    problems = []
    override = (package.get("overrides") or {}).get("ws")
    if override != OVERRIDDEN:
        problems.append(f"`overrides` says `ws` is {override!r}, not exactly {OVERRIDDEN!r}")
    if ENTRY not in packages:
        problems.append(f"the lock has no `{ENTRY}` entry: remove the override")
    elif packages[ENTRY].get("version") != OVERRIDDEN:
        problems.append(
            f"the lock's `{ENTRY}` is {packages[ENTRY].get('version')}, the override says {OVERRIDDEN}")
    copies = sorted(k for k in packages if k.endswith(f"/{ENTRY}"))
    if copies:
        problems.append(f"a second copy of `ws` is in the lock: {copies}")
    parents = sorted(k for k, v in packages.items() if "ws" in v.get("dependencies", {}))
    if parents != [PARENT]:
        problems.append(f"the packages that depend on `ws` are {parents}, not only `{PARENT}`")
    if PARENT in parents:
        asked = packages[PARENT]["dependencies"]["ws"]
        if not re.fullmatch(r"\d+\.\d+\.\d+", asked):
            problems.append(f"viem asks ws {asked}, which is not a plain x.y.z: read it by hand")
        elif _version(asked) >= _version(OVERRIDDEN):
            problems.append(f"viem asks ws {asked}: the parent moved, remove the override")
    return problems


def _real() -> tuple[dict, dict]:
    return (json.loads(PACKAGE_JSON.read_text(encoding="utf-8")),
            json.loads(PACKAGE_LOCK.read_text(encoding="utf-8")))


def _agreeing() -> tuple[dict, dict]:
    """The real files with the override, the locked version and the asked version set, so that each
    mutation below is the only thing wrong with its copy."""
    package, lock = copy.deepcopy(_real())
    package.setdefault("overrides", {})["ws"] = OVERRIDDEN
    lock["packages"][ENTRY]["version"] = OVERRIDDEN
    lock["packages"][PARENT]["dependencies"]["ws"] = "8.23.1"
    return package, lock


def _only_problem(package: dict, lock: dict) -> str:
    problems = override_problems(package, lock)
    assert len(problems) == 1, problems
    return problems[0]


def _viem_asks(asked: str) -> tuple[dict, dict]:
    package, lock = _agreeing()
    lock["packages"][PARENT]["dependencies"]["ws"] = asked
    return package, lock


def test_the_real_tree_overrides_ws_and_locks_the_fixed_version():
    assert override_problems(*_real()) == []


def test_the_agreeing_copy_the_mutations_start_from_is_green():
    assert override_problems(*_agreeing()) == []


def test_no_ws_override_is_red():
    package, lock = _agreeing()
    del package["overrides"]["ws"]
    assert "`ws` is None" in _only_problem(package, lock)


def test_the_override_beside_a_lock_at_the_old_version_is_red():
    package, lock = _agreeing()
    lock["packages"][ENTRY]["version"] = "8.23.1"
    assert "is 8.23.1, the override says 8.23.4" in _only_problem(package, lock)


def test_an_override_for_a_package_the_lock_no_longer_has_is_red():
    package, lock = _agreeing()
    del lock["packages"][ENTRY]
    assert "remove the override" in _only_problem(package, lock)


def test_a_second_copy_of_ws_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/other/node_modules/ws"] = {"version": "8.23.1"}
    assert "second copy of `ws`" in _only_problem(package, lock)


def test_a_second_package_that_depends_on_ws_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/other"] = {"dependencies": {"ws": "^8.0.0"}}
    assert "not only" in _only_problem(package, lock)


def test_a_parent_that_asks_for_a_range_is_red():
    assert "read it by hand" in _only_problem(*_viem_asks("^8.23.0"))


def test_a_parent_that_asks_for_the_overridden_version_is_red():
    assert "the parent moved, remove the override" in _only_problem(*_viem_asks("8.23.4"))


def test_versions_are_compared_as_numbers_not_as_strings():
    assert "the parent moved, remove the override" in _only_problem(*_viem_asks("8.100.0"))


def test_a_parent_that_still_asks_below_the_override_is_green():
    assert override_problems(*_viem_asks("8.23.2")) == []


def test_an_empty_packages_map_is_red_not_green():
    package, lock = _agreeing()
    lock["packages"] = {}
    assert "nothing was checked" in _only_problem(package, lock)
