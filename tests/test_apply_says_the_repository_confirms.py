"""T-IN-13 - every surface says the repository confirms a request, and none says the form collects
the owner's consent.

THE DEFECT. `auth.md` and `openapi.json` said a request "needs the repository owner's consent, given
inside the form". The form's only box is about product updates (D-71), so no such consent was ever
asked for, and the success page said nothing further was required. The proof is the repository's own:
the file `.provek-request` holding the request's code (D-92).

These are assertions over the rendered text, comments stripped. That intake actually waits for the
file is held in ~/orchestra, outside this repository.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "web" / "src" / "pages"


def _text(path: Path) -> str:
    """What a reader sees: comments, tags and `{" "}` gone, whitespace folded."""
    s = path.read_text(encoding="utf-8")
    s = re.sub(r"\{/\*.*?\*/\}", " ", s, flags=re.S)
    s = re.sub(r"/\*.*?\*/", " ", s, flags=re.S)
    s = re.sub(r"(?m)^\s*//[^\n]*", "", s)
    s = s.replace('{" "}', " ")
    s = re.sub(r"</?[A-Za-z][^<>]*>", "", s)
    s = s.replace("&rsquo;", "'").replace("&mdash;", "-")
    return re.sub(r"\s+", " ", s)


FORM_PARAGRAPH = (
    "After you send this form you get a confirmation code. Nothing is measured and nothing is "
    "published until the repository itself shows that code: a file named .provek-request at the root "
    "of the default branch, with the code on a line of its own. We cannot tell who fills in a form, "
    "so the repository answers for itself. We look about once an hour for 14 days; a request still "
    "unconfirmed then is closed, and you can send it again. A repository already in the registry "
    "needs no code."
)
SUCCESS_BLOCK = (
    "Confirm from the repository. Put this code on a line of its own in a file named .provek-request "
    "at the root of the default branch:",
    "Until we read it there, nothing is measured or published. We look about once an hour for 14 "
    "days. Once the request is confirmed you may delete the file.",
)


def test_the_form_says_before_sending_what_the_repository_must_show():
    assert FORM_PARAGRAPH in _text(PAGES / "Apply.tsx")


def test_the_success_page_asks_for_the_one_step():
    text = _text(PAGES / "Apply.tsx")
    for part in SUCCESS_BLOCK:
        assert part in text, part
    assert text.count("One step is left, and it is in the repository.") == 2
    assert "After the repository confirms, the run is automatic" in text
    assert "Nothing further is required" not in text


def test_the_status_page_names_the_two_new_refusals():
    text = _text(PAGES / "ApplyStatus.tsx")
    for sentence in (
        "The repository did not show the confirmation code within 14 days, so the request was closed "
        "and nothing was measured. Send the request again when the repository can confirm it.",
        "This repository was withdrawn from the registry, so a new request is not admitted "
        "automatically. The operator decides whether it is listed again.",
    ):
        assert sentence in text, sentence
    assert "Put this code on a line of its own in a file named .provek-request" in text


def test_the_served_files_name_the_file_and_not_a_consent():
    for name in ("auth.md", "openapi.json"):
        served = (ROOT / "web" / "public" / name).read_text(encoding="utf-8")
        assert ".provek-request" in served, name
        assert "owner's consent" not in served, name


def test_the_offer_document_says_how_nobody_unasked_is_verified():
    doc = (ROOT / "docs" / "WHY_GET_VERIFIED.md").read_text(encoding="utf-8")
    assert (
        "We never verify anyone who did not ask: a request through the form is measured only after "
        "the repository itself confirms it (docs/INTAKE_OPERATIONS.md, \"The repository confirms a "
        "request\")."
    ) in " ".join(doc.split())
