"""A dismissed alert rests on a basis, and this file is where the basis can go red.

Dependabot alerts 105 and 106 (`pillow`, GHSA-rr9w-vmjp-9cg9): the flaw is in `ImageMath`, and the
basis written in docs/ALERT_TRIAGE.md (seventh triage act) is that no Python file of this tree
imports or names that module. The day one does, the basis is gone and the alert is real again.

Read with `ast`, not by text search: a comment or a string that only mentions the word is not a use.
"""
from __future__ import annotations

import ast
import pathlib
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
THIS_FILE = pathlib.Path(__file__).resolve().relative_to(ROOT).as_posix()
CODE_DIRS = ("scripts", "src", "tests", "integrations")
MODULE = "ImageMath"
# The measurement behind the basis found two files that import PIL. Fewer means the reading is not
# looking at the code it was written about, so it cannot say anything about it.
PIL_IMPORTERS_MEASURED = 2


def _tracked_sources() -> dict[str, str]:
    """Path -> source of every tracked `.py` file under CODE_DIRS, this file left out."""
    listed = subprocess.run(["git", "ls-files", "-z", "--", *CODE_DIRS], cwd=str(ROOT),
                            capture_output=True, check=True, timeout=60).stdout.decode("utf-8")
    return {name: (ROOT / name).read_text(encoding="utf-8")
            for name in listed.split("\0") if name.endswith(".py") and name != THIS_FILE}


def _imported_names(node: ast.AST) -> list[str]:
    """The dotted names an import statement brings in; empty for any other node."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if isinstance(node, ast.ImportFrom):
        prefix = "." * node.level + (node.module or "")
        return [f"{prefix}.{alias.name}" for alias in node.names]
    return []


def problems_with_the_imagemath_basis(sources: dict[str, str]) -> list[str]:
    """Why the basis does not hold over `sources`. An empty list means it holds."""
    problems: list[str] = []
    parsed = 0
    pil_importers = 0
    for name, source in sorted(sources.items()):
        try:
            tree = ast.parse(source)
        except (SyntaxError, ValueError) as exc:
            problems.append(f"{name}: unreadable, so it may use {MODULE}: {exc}")
            continue
        parsed += 1
        imports_pil = False
        for node in ast.walk(tree):
            for dotted in _imported_names(node):
                imports_pil = imports_pil or dotted.split(".")[0] == "PIL"
                if MODULE in dotted.split("."):
                    problems.append(f"{name}:{node.lineno}: imports {dotted}")
            if isinstance(node, ast.Attribute) and node.attr == MODULE:
                problems.append(f"{name}:{node.lineno}: names .{MODULE}")
        pil_importers += imports_pil
    if parsed == 0:
        problems.append("zero files parsed: nothing was checked")
    if pil_importers < PIL_IMPORTERS_MEASURED:
        problems.append(f"{pil_importers} file(s) import PIL, the measurement found "
                        f"{PIL_IMPORTERS_MEASURED}: the reading has lost the code it judges")
    return problems


def test_no_file_of_this_tree_imports_or_names_imagemath():
    assert problems_with_the_imagemath_basis(_tracked_sources()) == []


@pytest.mark.parametrize("planted", [
    "from PIL import ImageMath\n",
    "import PIL.ImageMath\n",
    "from PIL.ImageMath import unsafe_eval\n",
    "from PIL import Image\nImage.ImageMath.unsafe_eval('1')\n",
])
def test_a_use_of_imagemath_is_a_problem(planted):
    problems = problems_with_the_imagemath_basis(_tracked_sources() | {"scripts/planted.py": planted})
    assert problems and all(p.startswith("scripts/planted.py:") for p in problems), problems


def test_a_file_that_only_mentions_the_word_is_not_a_use():
    mention = '# ImageMath\nNOTE = "from PIL import ImageMath"\n'
    assert problems_with_the_imagemath_basis(_tracked_sources() | {"scripts/mention.py": mention}) == []


def test_zero_files_parsed_is_a_problem_not_a_clean_reading():
    assert any("zero files parsed" in p for p in problems_with_the_imagemath_basis({}))


def test_fewer_than_two_pil_importers_is_a_problem():
    one = {"scripts/one.py": "from PIL import Image\n", "scripts/none.py": "import json\n"}
    assert any("1 file(s) import PIL" in p for p in problems_with_the_imagemath_basis(one))
