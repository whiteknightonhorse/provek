"""T-DEP-20 - the `node-html-parser` override holds, and says when it must go.

`web/package.json` overrides the `node-html-parser` that `vite-prerender-plugin` asks for to 9.0.23.
Its chain (`css-select` 7, `domutils` 4) carries the fix for the domutils advisories
GHSA-pvqx-4ghw-x6gp, GHSA-5pwf-qwq7-cwxj, GHSA-f3vc-4w2g-4762, GHSA-qx47-vpjg-465w,
GHSA-42h4-gpjh-8xhf and GHSA-67qx-9g9r-35qr (fixed in 4.1.0), and keeps `css-what` at 8.1.0 or above,
which fixed GHSA-2xp8-p559-r942, GHSA-4x64-245j-54h4 and GHSA-9j36-46c5-8qff. This file replaces the
guard of the `css-what` override (T-DEP-18). The map holds a second key, `ws`, whose rules are held by
tests/test_ws_override_holds.py (T-DEP-25).

The override stands outside the `^6` range the parent declares, and Dependabot does not maintain it.
Remove it when a `vite-prerender-plugin` release asks a `node-html-parser` range whose chain reaches
domutils at or above 4.1.0 without the override.

It reads the two files only. Whether the build works under the override is not measured here.
"""
from __future__ import annotations

import copy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_JSON = ROOT / "web" / "package.json"
PACKAGE_LOCK = ROOT / "web" / "package-lock.json"

OVERRIDES = {"vite-prerender-plugin": {"node-html-parser": "9.0.23"}, "ws": "8.23.4"}
OVERRIDDEN = "9.0.23"
ENTRY = "node_modules/node-html-parser"
PARENT = "node_modules/vite-prerender-plugin"
FLOORS = {"css-what": (8, 1, 0), "domutils": (4, 1, 0)}


def _version(text: str) -> tuple[int, ...]:
    return tuple(int(part) for part in text.split("."))


def override_problems(package: dict, lock: dict) -> list[str]:
    """Every way the override and the lock can stop saying the same thing. Empty means they agree."""
    packages = lock.get("packages")
    if not packages:
        return ["the lock's `packages` map is empty, so nothing was checked"]
    problems = []
    overrides = package.get("overrides")
    if overrides != OVERRIDES:
        problems.append(f"`overrides` is {overrides!r}, not exactly {OVERRIDES!r}")
    if ENTRY not in packages:
        problems.append(f"the lock has no `{ENTRY}` entry: remove the override")
    elif packages[ENTRY].get("version") != OVERRIDDEN:
        problems.append(
            f"the lock's `{ENTRY}` is {packages[ENTRY].get('version')}, the override says {OVERRIDDEN}")
    parents = sorted(k for k, v in packages.items() if "node-html-parser" in v.get("dependencies", {}))
    if parents != [PARENT]:
        problems.append(f"the packages that depend on `node-html-parser` are {parents}, not only `{PARENT}`")
    if PARENT in parents:
        asked = packages[PARENT]["dependencies"]["node-html-parser"]
        if not asked.startswith("^6."):
            problems.append(
                f"vite-prerender-plugin asks node-html-parser {asked}: the parent moved, remove the override")
    for name, floor in FLOORS.items():
        top = f"node_modules/{name}"
        if top not in packages:
            problems.append(f"the lock has no `{top}` entry, so its version was not checked")
        elif _version(packages[top]["version"]) < floor:
            wanted = ".".join(map(str, floor))
            problems.append(f"the lock's `{name}` is {packages[top]['version']}, below {wanted}")
        copies = sorted(k for k in packages if k.endswith(f"/{top}"))
        if copies:
            problems.append(f"a second copy of `{name}` is in the lock: {copies}")
    return problems


def _real() -> tuple[dict, dict]:
    return (json.loads(PACKAGE_JSON.read_text(encoding="utf-8")),
            json.loads(PACKAGE_LOCK.read_text(encoding="utf-8")))


def _agreeing() -> tuple[dict, dict]:
    """The real files with the override and the locked versions set, so that each mutation below is
    the only thing wrong with its copy."""
    package, lock = copy.deepcopy(_real())
    package["overrides"] = copy.deepcopy(OVERRIDES)
    lock["packages"][ENTRY]["version"] = OVERRIDDEN
    for name, floor in FLOORS.items():
        lock["packages"][f"node_modules/{name}"]["version"] = ".".join(map(str, floor))
    return package, lock


def _only_problem(package: dict, lock: dict) -> str:
    problems = override_problems(package, lock)
    assert len(problems) == 1, problems
    return problems[0]


def test_the_real_tree_overrides_node_html_parser_and_locks_the_fixed_chain():
    assert override_problems(*_real()) == []


def test_the_agreeing_copy_the_mutations_start_from_is_green():
    assert override_problems(*_agreeing()) == []


def test_no_override_is_red():
    package, lock = _agreeing()
    del package["overrides"]
    assert "`overrides` is None" in _only_problem(package, lock)


def test_a_second_override_is_red():
    package, lock = _agreeing()
    package["overrides"]["preact"] = "11.3.0"
    assert "not exactly" in _only_problem(package, lock)


def test_the_map_without_the_ws_key_is_red():
    package, lock = _agreeing()
    del package["overrides"]["ws"]
    assert "not exactly" in _only_problem(package, lock)


def test_the_css_what_override_coming_back_is_red():
    package, lock = _agreeing()
    package["overrides"]["css-what"] = "8.1.0"
    assert "not exactly" in _only_problem(package, lock)


def test_the_override_beside_a_lock_at_the_old_version_is_red():
    package, lock = _agreeing()
    lock["packages"][ENTRY]["version"] = "6.1.13"
    assert "is 6.1.13, the override says 9.0.23" in _only_problem(package, lock)


def test_an_override_for_a_package_the_lock_no_longer_has_is_red():
    package, lock = _agreeing()
    del lock["packages"][ENTRY]
    assert "remove the override" in _only_problem(package, lock)


def test_a_second_package_that_depends_on_node_html_parser_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/other"] = {"dependencies": {"node-html-parser": "^6.1.0"}}
    assert "not only" in _only_problem(package, lock)


def test_a_parent_that_asks_for_version_9_is_red():
    package, lock = _agreeing()
    lock["packages"][PARENT]["dependencies"]["node-html-parser"] = "^9.0.0"
    assert "the parent moved, remove the override" in _only_problem(package, lock)


def test_css_what_below_the_fix_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/css-what"]["version"] = "6.2.2"
    assert "`css-what` is 6.2.2, below 8.1.0" in _only_problem(package, lock)


def test_domutils_below_the_fix_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/domutils"]["version"] = "4.0.2"
    assert "`domutils` is 4.0.2, below 4.1.0" in _only_problem(package, lock)


def test_versions_are_compared_as_numbers_not_as_strings():
    package, lock = _agreeing()
    lock["packages"]["node_modules/css-what"]["version"] = "10.0.0"
    lock["packages"]["node_modules/domutils"]["version"] = "4.10.0"
    assert override_problems(package, lock) == []


def test_a_second_copy_of_css_what_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/other/node_modules/css-what"] = {"version": "6.2.2"}
    assert "second copy of `css-what`" in _only_problem(package, lock)


def test_a_second_copy_of_domutils_is_red():
    package, lock = _agreeing()
    lock["packages"]["node_modules/other/node_modules/domutils"] = {"version": "3.2.2"}
    assert "second copy of `domutils`" in _only_problem(package, lock)


def test_an_empty_packages_map_is_red_not_green():
    package, lock = _agreeing()
    lock["packages"] = {}
    assert "nothing was checked" in _only_problem(package, lock)
