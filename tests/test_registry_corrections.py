"""The corrections log (phase-2 plan): the first two errata this project ever published moved
from `/registry/` to `/registry/corrections/`, byte-for-byte, and a third (AUD-001, D-54) was
published directly at that address - `/registry/` itself carries exactly one compact line pointing
there, never the full text of any correction again.

WHY THIS IS A FIXTURE TEST, NOT A DIFF AGAINST GIT HISTORY. The two expected texts below are
captured directly from `web/src/pages/Registry.tsx` as it stood BEFORE this task moved them - the
same discipline `tests/test_phase_two_promises_nothing.py` and `tests/test_ratchet_phase3_note.py`
already hold their own migrated/duplicated text to. A test that diffed against a git ref would stop
meaning anything the day that ref is pruned; a literal fixture means the same thing forever, and a
future editor who reworks the wording on the corrections page has to convince THIS test, not merely
convince themselves that nothing important changed.

Checked over the EMITTED HTML, not the `.tsx` source - what a reader receives is the thing that has
to hold (L-3), and `web/markdown.mjs`'s auto-derived `.md` sibling is checked too, since "prerender,
no JS" was the point of putting this content on its own page at all.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
CORRECTIONS_PAGE = ROOT / "web" / "dist" / "registry" / "corrections" / "index.html"
CORRECTIONS_MD = ROOT / "web" / "dist" / "registry" / "corrections" / "index.md"
REGISTRY_PAGE = ROOT / "web" / "dist" / "registry" / "index.html"

# Captured verbatim from `web/src/pages/Registry.tsx` before this task moved them off that page -
# see the module docstring for why a literal fixture is used rather than a diff against history.
EXPECTED_25AUG = (
    "Erratum, 2026-08-25. Every passport issued under profile 1.0.0 states an evidence window of "
    "30 days. The collector read the last 50 commits by count instead, and never looked at a date. "
    "The whole registry is being re-measured against the window that was published; corrected "
    "verdicts will be re-issued together, in whichever direction each one moves, and the "
    "superseded documents will stay readable rather than disappear."
)
EXPECTED_31AUG = (
    "Erratum, 2026-08-31. A defect in the rule, not the data: the cohort granted L4 to a sole "
    "author without checking the signature share the published methodology requires for that "
    "rung. The rule now matches what is published; APIbase, the one passport the defect affected, "
    "moved from L4 to L3 (projection 80 to 60). Nothing here disappears — this notice stays "
    "up next to the one it follows."
)
# Captured verbatim from `web/src/pages/Corrections.tsx` (AUD-001, D-54) - the third erratum this
# project has published, and the first to be published directly on this page rather than moved
# here from `/registry/`.
EXPECTED_03SEP = (
    "Erratum, 2026-09-03. A defect in the corpus, not the rule that reads it: "
    "cryptocardhub-public, a repository the operator owns, was admitted to the registry on "
    "2026-08-25 marked independent, and no gate ever compared that stored value to the owner the "
    "repository's own name states. The row read as an independent verification of the operator's "
    "own project for the length of that error. It now reads same_owner, the passport has been "
    "re-issued, and a gate added the same day refuses to publish the registry if any subject the "
    "operator owns carries anything else."
)

# The fourth entry (T-WB-02): a change of record for 2026-09-01 (commit b0a5d66, re-measure of
# APIbase, 60 to 40) that was never given a notice. Facts are the passport diff of that commit:
# head 1eeeccb -> 5ef9826, identity_window_closed true -> false, unlinked_commit_share 0.0 -> 0.009,
# unlinked_key_count 0 -> 1, development_initiation L3 -> L2.
EXPECTED_01SEP = (
    "Correction, 2026-09-01. APIbase\u2019s autonomy projection moved from 60 to 40 and its "
    "development-initiation level from L3 to L2 when it was re-measured that day. No defect in the "
    "rule or in the earlier data was found: between the two measurements the repository\u2019s head "
    "moved, and the 30-day window then held a commit whose author the platform did not attribute to "
    "an account (unlinked commit share 0.0 to 0.009; one unlinked key). Under platform closure "
    "\u2014 an author count is a count only when every non-bot commit in the window is attributed "
    "\u2014 an open identity window floors the level at L2. The earlier figure was a true reading of "
    "the window it was taken from, and is superseded."
)

# The fifth entry (T-0540): the retired subject's withdrawal, by the D-72 path.
EXPECTED_26OCT = (
    "Correction, 2026-10-26. Subject withdrawn: project retired 2026-10. The subject "
    "audiobook-shorts-series was removed from the registry, and its passport and badge with it, "
    "because the project it described no longer exists. Its row read unverified with the reason "
    "unreadable and carried no verdict, so no verdict changed. Git history and copies kept by third "
    "parties still hold what was published (D-72)."
)

# The sixth entry (T-0569): the method note that quoted live author counts the registry did not show.
# Values from the committed passports at b8698b3 (2026-10-23) and 47f9846 (2026-10-26).
EXPECTED_26OCT_NOTE = (
    "Correction, 2026-10-26. The method note on the autonomy levels said that \u201cprovek stays L3 "
    "because a second identity remains\u201d and that APIbase had a \u201csingle author\u201d and was L3 "
    "because its signed share was 0.0. The registry showed neither: on 2026-10-23 and again on "
    "2026-10-26, provek had one attributed author (signed share 0.302, then 0.283) and APIbase had "
    "two (signed share 0.013, then 0.022). The note has been rewritten with each live number dated, "
    "and now says what platform attribution does and does not prove: an author address is written by "
    "the committer, so the count is a lower bound only for a subject that does not forge it. No "
    "score, threshold or rule changed. Interested party: the operator\u2019s own subjects; found by an "
    "external audit (Opus, 2026-10-24)."
)

# The seventh entry (T-MS-04): why provek moved from 60 to 40 on 2026-11-12. Facts: the passport
# diff 51d04e6..80ac842 (L3 -> L2, unlinked commit share 0.0 -> 0.008, one unlinked key) and the
# author line of commit c57c779. The claim of a missing verified signature is left out: the
# platform API was unreadable (HTTP 403) when this entry was written.
EXPECTED_12NOV = (
    "Correction, 2026-11-12. provek\u2019s autonomy projection moved from 60 to 40 and its "
    "development-initiation level from L3 to L2 when it was re-measured that day. No defect in the "
    "rule or in the earlier data was found. Between the two measurements the repository\u2019s head "
    "moved, and the 30-day window then held one commit that the platform did not attribute to an "
    "account (unlinked commit share 0.0 to 0.008; one unlinked key). It is commit c57c779: one of "
    "our own task sessions wrote it under a name and address typed on the command line instead of "
    "the identity this repository is configured with. Under platform closure an open identity "
    "window floors the level at L2. The figure of 40 is a true reading and stands for as long as "
    "that commit is inside the window; we do not rewrite published history to move it. Interested "
    "party: the operator\u2019s own subject."
)

# The resolution beside the seventh entry (T-MS-09). Facts: the passport diff 3e32317..f02ec68
# (projection 40 -> 60, L2 -> L3, unlinked commit share 0.016 -> 0.0, unlinked key count 1 -> 0)
# and the commit time of c57c779, which by then was outside the 30-day window.
EXPECTED_12NOV_RESOLVED = (
    "Resolved, 2026-12-12. The re-measure of that day read the level L3 and the projection 60 "
    "again. Commit c57c779 was by then older than the 30-day window, and the window held no "
    "commit that the platform did not attribute to an account (unlinked commit share 0.0; no "
    "unlinked key). The commit itself is unchanged and stays in the history. The door a commit "
    "passes on its way to the repository now refuses one whose author is not the identity this "
    "repository is configured with. We leave the paragraph above as we wrote it."
)

# The eighth entry (T-MS-10): the absence note said two of three operations on every current
# subject read not_measured. Counts from the passports at 94d9006 (2026-10-26: three of nine with
# one operation measured, six with none) and at 6502142 (2026-12-22: five and four).
EXPECTED_EIGHTH = (
    "Correction, 2026-12-22. The method note on the six states of absence said that \u201ctwo of "
    "three operations on every current subject read not_measured\u201d. The registry did not show "
    "that. At the note\u2019s last edit on 2026-10-26, three of nine subjects had one of three "
    "operations measured and six had none; on 2026-12-22, five of nine have one and four have "
    "none. The sentence understated what is absent. The note now gives the count with its date. No "
    "score, threshold or rule changed. Interested party: the operator\u2019s own instrument; found "
    "by our own read of the registry on 2026-11-25."
)

emitted = pytest.mark.skipif(not CORRECTIONS_PAGE.exists(), reason="site not built in this checkout")


def _main_text(html_path: Path) -> str:
    html = html_path.read_text(encoding="utf-8")
    body = html.split('<script type="application/json" id="provek-bootstrap"', 1)[0]
    m = re.search(r"<main\b.*?</main>", body, re.S)
    assert m, f"{html_path} has no <main>"
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", m.group(0))).strip()


@emitted
def test_all_eight_corrections_are_preserved_byte_for_byte_on_the_corrections_page():
    text = _main_text(CORRECTIONS_PAGE)
    assert EXPECTED_25AUG in text, "the 2026-08-25 erratum's text drifted from what was moved here"
    assert EXPECTED_31AUG in text, "the 2026-08-31 erratum's text drifted from what was moved here"
    assert EXPECTED_03SEP in text, "the 2026-09-03 erratum's text drifted from what was published"
    assert EXPECTED_01SEP in text, "the 2026-09-01 correction's text drifted from what was published"
    assert EXPECTED_26OCT in text, "the 2026-10-26 correction's text drifted from what was published"
    assert EXPECTED_26OCT_NOTE in text, "the 2026-10-26 note correction's text drifted from what was published"
    assert EXPECTED_12NOV in text, "the 2026-11-12 correction's text drifted from what was published"
    assert EXPECTED_EIGHTH in text, "the eighth correction's text drifted from what was published"


@pytest.mark.skipif(not CORRECTIONS_MD.exists(), reason="markdown sibling not built in this checkout")
def test_all_eight_corrections_survive_into_the_no_js_markdown_sibling():
    """"prerender, no JS" is the whole point of moving this content to its own page - the markdown
    twin `web/markdown.mjs` derives from every page is what proves a reader (or a crawler) with no
    JavaScript still gets the exact same words."""
    # `**bold**` is the one markdown syntax either fixture's own text would collide with (the
    # converter wraps `<strong>Erratum, ...</strong>` as `**Erratum, ...**`) - stripped the same
    # way `_main_text` strips HTML tags for the sibling page, so both comparisons judge the WORDS.
    text = re.sub(r"\s+", " ", CORRECTIONS_MD.read_text(encoding="utf-8").replace("**", "")).strip()
    assert EXPECTED_25AUG in text
    assert EXPECTED_31AUG in text
    assert EXPECTED_03SEP in text
    assert EXPECTED_01SEP in text
    assert EXPECTED_26OCT in text
    assert EXPECTED_26OCT_NOTE in text
    assert EXPECTED_12NOV in text
    assert EXPECTED_EIGHTH in text


@emitted
def test_the_full_erratum_text_no_longer_lives_on_the_registry_page():
    """The move is real, not a copy: the full bodies leave `/registry/` entirely once they have an
    address of their own - reproducing them in both places would be LAW #ONE-PLACE's own defect,
    applied to prose instead of code."""
    text = _main_text(REGISTRY_PAGE)
    assert EXPECTED_25AUG not in text
    assert EXPECTED_31AUG not in text
    assert EXPECTED_03SEP not in text
    assert EXPECTED_01SEP not in text
    assert EXPECTED_26OCT not in text
    assert EXPECTED_26OCT_NOTE not in text
    assert EXPECTED_12NOV not in text
    assert EXPECTED_EIGHTH not in text
    assert "will be re-issued together" not in text
    assert "signature share the published" not in text
    assert "verification of the operator's own project" not in text


@emitted
def test_registry_carries_exactly_one_correction_line():
    text = _main_text(REGISTRY_PAGE)
    assert text.count("Erratum, 2026-08-25.") == 0
    assert text.count("Erratum, 2026-08-31.") == 0
    assert text.count("Erratum, 2026-09-03.") == 0
    assert text.count("Correction, 2026-09-01.") == 0
    assert text.count("Eight corrections are on record for this registry.") == 1
    assert text.count("All corrections (8)") == 1
    links = re.findall(r'<a\b[^>]*href="([^"]+)"[^>]*>\s*All corrections',
                       REGISTRY_PAGE.read_text(encoding="utf-8"))
    assert links == ["/registry/corrections/"]


@emitted
def test_the_seventh_correction_carries_its_resolution_beside_it():
    """D-28: the resolution stands after the entry it resolves, never inside it, on the page and in
    its markdown sibling, and only there."""
    page = _main_text(CORRECTIONS_PAGE)
    md = re.sub(r"\s+", " ", CORRECTIONS_MD.read_text(encoding="utf-8").replace("**", "")).strip()
    for text in (page, md):
        assert EXPECTED_12NOV_RESOLVED in text
        start = text.index(EXPECTED_12NOV_RESOLVED)
        assert text.index(EXPECTED_12NOV) + len(EXPECTED_12NOV) <= start
        assert start < text.index("Nothing here disappears when we supersede")
    assert EXPECTED_12NOV_RESOLVED not in _main_text(REGISTRY_PAGE)


def test_the_route_is_wired_and_prerendered():
    app = (ROOT / "web" / "src" / "App.tsx").read_text(encoding="utf-8")
    assert 'if (route === "/registry/corrections/") return <Corrections />;' in app
    prerender = (ROOT / "web" / "prerender.mjs").read_text(encoding="utf-8")
    assert '"/registry/corrections/"' in prerender
    verify = (ROOT / "scripts" / "verify_live.sh").read_text(encoding="utf-8")
    assert "/registry/corrections/:200" in verify, (
        "the door's own live-address check does not cover the new page - a deploy could ship a "
        "404 here and every other check would still read green")


def test_MUTATION_a_reworded_erratum_would_be_CAUGHT():
    """Control: a paraphrase that preserves the MEANING but not the WORDS must still fail - the
    whole point of a byte-for-byte fixture over a "says roughly the same thing" check."""
    reworded = EXPECTED_25AUG.replace("re-measured", "recomputed")
    assert reworded not in EXPECTED_25AUG
    assert EXPECTED_25AUG not in reworded


def test_MUTATION_a_silently_softened_09sep_erratum_would_be_CAUGHT():
    """Same control, for AUD-001's own erratum: a rewrite that quietly drops "independent
    verification of the operator's own project" for something gentler must still fail the
    byte-for-byte check above."""
    softened = EXPECTED_03SEP.replace(
        "read as an independent verification of the operator's own project",
        "carried the wrong label")
    assert softened not in EXPECTED_03SEP
    assert EXPECTED_03SEP not in softened
