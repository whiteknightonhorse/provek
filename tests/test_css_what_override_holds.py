"""T-DEP-18 (PROVEK-80 ruling-3) - the `css-what` override holds, and says when it must go.

`web/package.json` overrides `css-what` to 8.1.0, the version with the fix for GHSA-2xp8-p559-r942,
GHSA-4x64-245j-54h4 and GHSA-9j36-46c5-8qff. The only package that asks for it, `css-select`,
declares a `^6` range, so the override stands outside what the parent accepts and Dependabot does not
maintain it. This file goes red when the override and `web/package-lock.json` disagree, when a second
override appears, and when the parent no longer asks a `^6` range: then the override is removed.

It reads the two files only. Whether the build works under the override is not measured here.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_JSON = ROOT / "web" / "package.json"
PACKAGE_LOCK = ROOT / "web" / "package-lock.json"

OVERRIDES = {"css-what": "8.1.0"}
ENTRY = "node_modules/css-what"
PARENT = "node_modules/css-select"


def override_problems(package: dict, lock: dict) -> list[str]:
    """Every way the override and the lock can stop saying the same thing. Empty means they agree."""
    packages = lock.get("packages")
    if not packages:
        return ["the lock's `packages` map is empty, so nothing was checked"]
    problems = []
    overrides = package.get("overrides")
    if overrides != OVERRIDES:
        problems.append(f"`overrides` is {overrides!r}, not exactly {OVERRIDES!r}")
    wanted = (overrides or {}).get("css-what")
    if wanted is not None:
        if ENTRY not in packages:
            problems.append(f"the lock has no `{ENTRY}` entry: remove the override")
        elif packages[ENTRY].get("version") != wanted:
            problems.append(
                f"the lock's `{ENTRY}` is {packages[ENTRY].get('version')}, the override says {wanted}")
    parents = sorted(k for k, v in packages.items() if "css-what" in v.get("dependencies", {}))
    if parents != [PARENT]:
        problems.append(f"the packages that depend on `css-what` are {parents}, not only `{PARENT}`")
    if PARENT in parents:
        asked = packages[PARENT]["dependencies"]["css-what"]
        if not asked.startswith("^6."):
            problems.append(f"css-select asks css-what {asked}: the parent moved, remove the override")
    return problems


def _real() -> tuple[dict, dict]:
    return (json.loads(PACKAGE_JSON.read_text(encoding="utf-8")),
            json.loads(PACKAGE_LOCK.read_text(encoding="utf-8")))


def _agreeing() -> tuple[dict, dict]:
    """The real files with the override and the locked version set, so that each mutation below is
    the only thing wrong with its copy."""
    package, lock = copy.deepcopy(_real())
    package["overrides"] = dict(OVERRIDES)
    lock["packages"][ENTRY]["version"] = OVERRIDES["css-what"]
    return package, lock


def _only_problem(package: dict, lock: dict) -> str:
    problems = override_problems(package, lock)
    assert len(problems) == 1, problems
    return problems[0]


def test_the_real_tree_overrides_css_what_and_locks_what_it_overrides():
    assert override_problems(*_real()) == []


def test_the_agreeing_copy_the_mutations_start_from_is_green():
    assert override_problems(*_agreeing()) == []


def test_no_override_beside_a_lock_at_the_fixed_version_is_red():
    package, lock = _agreeing()
    del package["overrides"]
    assert "`overrides` is None" in _only_problem(package, lock)


def test_the_override_beside_a_lock_at_the_old_version_is_red():
    package, lock = _agreeing()
    lock["packages"][ENTRY]["version"] = "6.2.2"
    assert "is 6.2.2, the override says 8.1.0" in _only_problem(package, lock)


def test_a_parent_that_asks_for_version_8_is_red():
    package, lock = _agreeing()
    lock["packages"][PARENT]["dependencies"]["css-what"] = "^8.0.0"
    assert "the parent moved, remove the override" in _only_problem(package, lock)


def test_a_second_override_is_red():
    package, lock = _agreeing()
    package["overrides"]["preact"] = "11.3.0"
    assert "not exactly" in _only_problem(package, lock)


def test_an_empty_packages_map_is_red_not_green():
    package, lock = _agreeing()
    lock["packages"] = {}
    assert "nothing was checked" in _only_problem(package, lock)


def test_an_override_for_a_package_the_lock_no_longer_has_is_red():
    package, lock = _agreeing()
    del lock["packages"][ENTRY]
    assert "remove the override" in _only_problem(package, lock)


def test_a_second_package_that_depends_on_css_what_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/other"] = {"dependencies": {"css-what": "^6.1.0"}}
    assert "not only" in _only_problem(package, lock)
