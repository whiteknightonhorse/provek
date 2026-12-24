"""T-F4 - the door runs every gate the arbiter can fail on (LAW-DOOR-MATCHES-ARBITER).

`.github/workflows/gates.yml` opens with "THE SAME GATES AS scripts/push.sh". That sentence has
now been false twice. The first time cost four red runs on `main` (5-8, bedb764..9deafa6): CI ran
`ruff`, the door never had, so a commit satisfied every check a human sees before pushing and
failed one nobody runs until after. It was fixed by adding ruff to the door - which fixes the
INSTANCE and leaves the mechanism, because the thing that kept the drift invisible was the header
claiming the two lists were identical while nothing compared them. A rule written in more than one
place survives its own repeal (L-2), and here the two copies were a workflow and a shell script.

This file is the comparison. Every step in `gates.yml` that can turn `main` red must name a
counterpart at the door, or be listed as deliberately CI-only with a reason. Both directions are
checked, so a step added to CI and forgotten at the door is a red build, and so is a table row
describing a step that no longer exists.

WHAT THIS IS NOT. It compares a declared correspondence, not semantics: it can see that the door
runs `pytest` with `--cov-fail-under=70` because CI does, and it cannot see that the two run the
same tests against the same tree. The table below is the claim; these assertions keep the claim
from drifting away from the two files it describes. That is weaker than proving the gates are
equivalent and much stronger than a sentence in a header.

THE ADVISORY STEP IS THE OTHER HALF. `mypy` runs with its findings suppressed, so it cannot redden
`main` and therefore needs no counterpart at the door TODAY. The promise that it becomes blocking
"once a clean baseline exists" lived in `.github/workflows/README.md` with nothing measuring the
condition and nothing noticing if it were never met - L-7, a rule that lives only in prose, in the
document describing this project's gates. It is armed here instead: the advisory state carries an
expiry, this suite goes red on its own once that date passes, and when the step stops being
advisory the correspondence check above forces mypy through the door in the same commit.

PyYAML is not imported here, and THE REASON PRINTED HERE UNTIL 2026-08-24 HAS LAPSED. It read: the
CI `tests` job installs only pytest and pytest-cov, so importing it would break this check in one
of the two places it most needs to run. That job installs PyYAML as of D-32, which put it in
`requirements/ci-tests.in` so `tests/test_workflows_parse.py` could ask the real parser whether
GitHub can open these files at all - the gap `evidence/RED-031-*` measured. The sentence is
corrected rather than left standing: a stale reason is what makes an arrangement look decided when
it is merely inherited (L-2), and this file is the one that exists to catch two lists claiming to
be one.

What is NOT claimed is that hand-parsing here is now wrong. This file matches STEPS between two
documents and its reader is exercised by fixtures below; rewriting it onto a parser is a change
with its own failure modes and belongs to whoever takes it deliberately, not to the commit that
made it possible. It is recorded as a named deferral rather than done in passing.
`scripts/ratchet_scope.py` keeps the ORIGINAL reason intact and unaffected: the `ratchets` job
installs nothing at all, so a ratchet that imported PyYAML would not run there.

T-S15, ON THE READER ITSELF (class L-31, closed for `ratchet_scope.py` and `ratchet_decisions.py`
by T-S13/D-38 on the same argument). `parse_steps`/`_step_keys` are STILL not rewritten into a
parser - the paragraph above is not overturned, only answered: `_pyyaml_step_identities` below puts
this reader's (job, step) reading beside PyYAML's, on the live workflow and on a fixture this
reader is DOCUMENTED to get wrong (`parse_steps`'s own docstring: "Anchors and aliases are not
followed, so a step defined by an alias reads as absent") - so that documented limit is now a
measured, armed comparison rather than a sentence nobody watches. `executable_lines` is untouched
by this: it reads `scripts/push.sh`, a shell script, and PyYAML has nothing to say about it.
"""
from __future__ import annotations

import importlib.util
import os
import re
import subprocess
import sys
from datetime import date, datetime, timezone
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "gates.yml"
DOOR = ROOT / "scripts" / "push.sh"
WORKFLOW_README = ROOT / ".github" / "workflows" / "README.md"

# The date the advisory state expires. Written ONCE, here, and the assertions below require the two
# documents that state it to state this same value - the pattern `PASSPORT_VALIDITY` uses to keep a
# copied constant honest.
#
# WHY THIS DATE, since a number nobody can derive is the kind that quietly gets moved. It is 56 days
# from 2026-12-16, the day the ruling set the date, and the bound that chose it is L-19's:
# GitHub disables a public repository's `schedule:` after sixty days without repository activity,
# and that schedule is what runs this suite in the world where nobody pushes. A deadline set past
# the sixty would be unreachable by the clock in exactly the state it exists for - an expiry that
# expires only if somebody turns up to watch it. The FIRST deadline, 2026-10-15 (56 days from
# 2026-08-20), fired as designed at the door on 2026-10-16 and stopped the nightly chain; the date
# moved, with a count - see D-65, to 2026-12-14 (56 days from 2026-10-19). The SECOND deadline,
# 2026-12-14, fired at the door on 2026-12-15 and the door stopped every night's push to
# 2026-12-21; the date moved a second time, with a count and two repair cards, see D-89. A further
# move needs a decision of its own and a count below 41.
ADVISORY_UNTIL = date(2027, 2, 10)

# The measured baseline on the day the promise was armed, kept so the next reader can tell a
# baseline that is nearly clean from one that is not: `mypy src --ignore-missing-imports` reported
# 28 errors across 7 files on 2026-08-20, almost all of them `None` flowing into a comparison or an
# attribute access. That is not an incidental backlog - it is invariant 1's own defect class, which
# is the argument for the expiry rather than an indefinite advisory.
BASELINE_2026_08_20 = (28, 7)

# The second reading, taken the day the date was moved: 43 errors in 8 files.
COUNT_2026_10_19 = (43, 8)   # under the pinned mypy==2.4.0, evidence/MEASURED-016

# The third reading, taken on the day the date was moved a second time: 41 errors in 8 files.
COUNT_2026_12_21 = (41, 8)   # under the pinned mypy==2.4.1, evidence/MEASURED-034
COUNT_2026_12_22 = (41, 8)   # under the pinned mypy==2.5.0, evidence/MEASURED-036
COUNT_AFTER_T_MY_04 = (26, 1)   # under the pinned mypy==2.5.0, evidence/MEASURED-038
COUNT_AFTER_T_MY_05 = (8, 1)   # under the pinned mypy==2.5.0, evidence/MEASURED-039

SENTINEL = "ADVISORY-UNTIL:"


class Door:
    """This CI step can fail the build, so the door must run it too.

    `must_appear` is matched against the EXECUTABLE lines of `scripts/push.sh` - see
    `executable_lines`, and the finding that made it necessary.
    """

    def __init__(self, must_appear: str) -> None:
        self.must_appear = must_appear


class Advisory:
    """This CI step cannot fail the build on its findings, and says until when."""

    def __init__(self, until: date) -> None:
        self.until = until


class Capped:
    """This CI step can fail the build on findings above a ceiling, and says until when it stays
    advisory below it. So the door must run it (`must_appear`) AND the sentinel must be held."""

    def __init__(self, until: date, must_appear: str) -> None:
        self.until = until
        self.must_appear = must_appear


# THE CORRESPONDENCE. Keyed by the step's `name:` in gates.yml.
CI_GATES: dict[str, Door | Advisory | Capped] = {
    "scope - every module bound to an ABI requirement": Door("scripts/ratchet_scope.py"),
    "laws - no law without an armed gate and test": Door("scripts/ratchet_decisions.py"),
    "language - the GitHub surface is English only": Door("scripts/ratchet_language.py"),
    # The threshold, not merely the tool. The door ran a bare `pytest` while CI required 70%
    # coverage, so a commit could drop coverage and pass the door - the ruff defect exactly, still
    # open, found by writing this table out.
    "full suite, whole tree": Door("--cov-fail-under=70"),
    # Likewise. CI builds the site; the door never did, so the assertions that read `web/dist`
    # judged whatever build happened to be lying on this host, or skipped when there was none.
    # TWO JOBS NOW CARRY A STEP OF THIS NAME, and one row covers both because the door's single
    # build is the counterpart of each. The `tests` job grew one because
    # `tests/test_emitted_ids_are_unique.py` refuses to call an empty `web/dist` a clean sweep -
    # correctly, since zero pages and zero duplicates are the same green (invariant 1) - and that
    # job never built, so it read `check_did_not_run` and turned `main` red while the door stayed
    # green. `push.sh` builds at step 6 and runs the suite at step 7, so on this host the artefact
    # was simply lying there.
    #
    # That is this file's own blind spot, named rather than papered over: it compares which
    # COMMANDS each side runs, never the STATE each side runs them against. Both sides ran
    # `pytest`; only one of them ran it after a build. A correspondence of commands is not a
    # correspondence of trees - the header has always said so, and this is the first instance to
    # cost a red `main`.
    "build the site": Door("npm run build"),
    "gates that read the emitted artefact": Door("-m pytest"),
    "ruff": Door("-m ruff"),
    "mypy": Capped(ADVISORY_UNTIL, "check_mypy_ceiling.py"),
    "repository secret scan": Door("scripts/secret_scan.sh"),
    # T-63. The marker is the env var that arms tests/test_reproduce_readme.py - it skips by
    # default (see its own docstring: unguarded, it would clone and run the whole suite, itself
    # included, without a floor), so the door must set the same variable CI does or run nothing.
    'reproduce - README\'s "## Run it" block, verbatim, against a fresh clone':
        Door("PROVEK_REPRODUCE_README"),
    # T-GL-04 (D-63). `integrations/genlayer-witness/` needs Python >= 3.12, so this job alone
    # runs on a second, isolated toolchain rather than the 3.10 every other job shares - the door's
    # counterpart is step 9, which reaches into `~/orchestra/glenv-babwp` (T-GLR-04) instead of the
    # interpreter running push.sh itself.
    "pre-populate the direct-mode SDK cache (GenVM v0.6.0-rc10, the babwp runner's bundle)":
        Door("genvm-universal-v0.6.0-rc10.tar.xz"),
    # `genvm-lint check` has no baseline/allowlist flag, so a bare invocation would be permanently
    # red over two confirmed false-positive warnings this project keeps rather than works around
    # (see `integrations/genlayer-witness/README.md`) - `check_genvm_lint.py` is the one place that
    # interpretation lives, run identically by both sides (L-2).
    "genvm-lint - the contract passes the GenVM linter": Door("check_genvm_lint.py"),
    "direct tests - both GenLayer contracts in-process": Door("pytest tests/direct -q"),
    # T-GL-03c-collect (GL-05-harness-import.ruling-1.md). A relative import inside
    # `tests/integration/` can fail before any network call is even attempted (the door's own
    # transcript against studionet: `ImportError` at collection, rc=2) - this step measures exactly
    # that class of defect without touching a network, at the door and in CI alike.
    "integration tests collect cleanly - not run, just imported (T-GL-05 runs them live)":
        Door("pytest --collect-only -q tests/integration"),
}

# Steps that prepare the runner rather than judge the tree. A step whose command IS one of these is
# not a gate; anything else without a table row is a finding.
#
# The whole line must be preparation. This read `first.startswith(...)`, and Fable broke it with
# `pip install bandit && bandit -r src --strict` - a real gate chained behind a real setup command,
# classified as runner preparation and reported as no divergence at all. A prefix test on a line
# that can hold a second command answers a question about the prefix, not about the step.
#
# COMMAND SUBSTITUTION IS A CHAIN TOO. `pip install --quiet $(python scripts/choose_gate.py)` holds
# no `&&`, satisfies every prefix, and runs an arbitrary script whose failure fails the step under
# GitHub's `bash -e`. A predicate that reasons about `&&` is reasoning about tokens; what matters is
# whether a second program can execute on that line. Found by Fable.
SETUP_PREFIXES = ("pip install", "pip3 install", "npm ci", "apt-get")
CHAINS = ("&&", "||", ";", "|", "$(", "`", "<(", ">(", "\n")

# Actions that configure the runner. Anything else arriving as `uses:` is a third-party gate that
# can fail the build - which is how most of them ship - and needs a row like any other.
BENIGN_ACTIONS = ("actions/checkout", "actions/setup-python", "actions/setup-node")


# EVERY WORKFLOW THAT CAN REDDEN `main`, DECLARED - because this file reads exactly one of them.
#
# The law was first written "no check can fail on main that the door did not run", and the checker
# it names reads `gates.yml` alone. Two other workflows trigger on push to main, so the law's text
# was broader than its gate the day it was ratified - the header-outlives-its-list shape this task
# was opened about, in the law closing it. Found by Fable.
#
# The honest scope is narrower and is now what the law says: OUR suite is mirrored at the door;
# third-party analyses are not, because the door cannot run them and pretending otherwise would be
# the same defect again. What this table buys is that an UNDECLARED workflow cannot appear
# unnoticed - the README's own workflow count is prose that nothing counted until this test did.
DECLARED_WORKFLOWS = {
    "gates.yml": "ours: every step is compared against the door, above",
    "codeql.yml": "third-party analysis. It can fail on main and the door does NOT run it - CodeQL "
                  "is not installable here, and its findings go to the Security tab by design.",
    "scorecard.yml": "third-party analysis, same reasoning. Its own header records a run that died "
                     "in setup on an unresolvable ref - a red on main the door cannot see.",
    "dependabot-auto-merge.yml": "does not judge `main` at all - it merges a Dependabot PR after "
                     "watching that PR's own checks with `gh pr checks --watch` (branch-protection "
                     "required checks were tried and reverted the same day: they also gate the "
                     "direct push scripts/push.sh makes, which has no check-run yet on a commit "
                     "that has never been pushed). Declared here because it is a fourth file in "
                     "this directory, not because it can turn `main` red.",
}


def executable_lines(door: str) -> str:
    """`scripts/push.sh` with its comments removed.

    THE MOST DANGEROUS FALSE GREEN THIS FILE HAD, and it was introduced by writing the file. The
    match was a raw substring test against the whole script, and `push.sh` now carries long comments
    naming `npm run build`, `--cov-fail-under=70` and `mypy` - so commenting OUT steps 5, 6 and 7
    left a door that runs no lint, no build, no tests and no coverage floor, and this comparison
    still returned no divergences. Commenting a step out is exactly how one gets disabled "just for
    a moment", and the prose explaining why the step matters is what would have kept vouching for
    it. A gate that reads its own documentation as evidence of compliance is the whole subject of
    this repository, committed inside the check written to end it. Found by Fable.

    STRING LITERALS GO TOO, and that is the same finding one context over. Stripping only `#`
    comments left `echo "5/7 lint skipped today: -m ruff is broken"` vouching for a step it
    announces the absence of - a door running no lint, reported as matching CI, because the excuse
    contained the string being matched. Disabling a step with a printed excuse is at least as
    ordinary as commenting it out. Quoted text is a message to a human, never a command, so it is
    removed before matching. Found by Fable, in the commit that claimed the comment case was fixed.

    Removing quotes FIRST also retires the `#`-inside-a-string truncation this docstring used to
    concede: `echo "step #5"; python3 -m ruff check` keeps its ruff, because the `#` leaves with the
    string that contained it. What remains unhandled is an escaped or nested quote, which can only
    hide text from the match - a false red, the safe direction, and the one deliberately kept.
    """
    out = []
    for raw in door.splitlines():
        if raw.strip().startswith("#"):
            continue
        line = re.sub(r"'[^']*'|\"[^\"]*\"", " ", raw)
        out.append(line.split("#", 1)[0])
    return "\n".join(out)


def _is_pure_setup(run: str) -> bool:
    """Every line of this step's body is runner preparation and nothing else.

    A step with no `name:` cannot be matched to a row, so it is waved through as setup. That makes
    this predicate the hole an unnamed gate would enter by, and it has to hold on two counts: EVERY
    line must be preparation, not just the first, and no line may chain a second command onto one.
    `pip install bandit && bandit -r src --strict` satisfies a `startswith` test and runs a gate.
    """
    lines = [ln.strip() for ln in run.strip().splitlines()]
    lines = [ln for ln in lines if ln and not ln.startswith("#")]
    if not lines:
        return False        # an empty body is unreadable, not preparation
    return all(
        any(ln.startswith(p) for p in SETUP_PREFIXES) and not any(c in ln for c in CHAINS)
        for ln in lines)


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def _step_keys(block: str) -> dict[str, str]:
    """The mapping keys of one step, block scalars included, from an already-dedented block."""
    lines = block.split("\n")
    keys: dict[str, str] = {}
    i = 0
    while i < len(lines):
        raw, s = lines[i], lines[i].strip()
        if _indent(raw) == 0 and s and not s.startswith("#") and ":" in s:
            k, _, v = s.partition(":")
            k, v = k.strip(), v.strip()
            if v in ("|", ">", "|-", ">-", "|+", ">+"):
                body, j = [], i + 1
                while j < len(lines):
                    if not lines[j].strip():
                        body.append("")
                    elif _indent(lines[j]) == 0:
                        break
                    else:
                        body.append(lines[j])
                    j += 1
                keys[k] = "\n".join(body)
                i = j
                continue
            keys[k] = v
        i += 1
    return keys


def parse_steps(text: str) -> list[tuple[str, dict[str, str]]]:
    """(job, step) for every step in a workflow.

    LIMITS, NAMED RATHER THAN LEFT TO BE FOUND. It assumes the two-space nesting this file uses and
    GitHub's own examples emit. Comments are stripped only OUTSIDE block scalars, because `#` is
    meaningful in a shell body. Anchors and aliases are not followed, so a step defined by an alias
    reads as absent - which fails the coverage check below rather than passing it, and that
    direction is the deliberate one. `continue-on-error:` and step-level `if:` are not modelled at
    all, and their mere presence is a hard failure below rather than a silent pass: a construct this
    parser cannot see must not be readable as a gate the door already has.
    """
    lines = text.split("\n")
    steps: list[tuple[str, dict[str, str]]] = []
    in_jobs, job, i = False, None, 0
    while i < len(lines):
        raw, s, ind = lines[i], lines[i].strip(), _indent(lines[i])
        if not s or s.startswith("#"):
            i += 1
            continue
        if ind == 0:
            in_jobs, job = s == "jobs:", None
            i += 1
            continue
        if in_jobs and ind == 2:
            # A TRAILING COMMENT ON A JOB ID USED TO HIDE EVERY STEP UNDER IT. This required the
            # line to END with `:`, so `evil:  # bandit, strict` was not a job header, `job` stayed
            # None, and the `in_jobs and job` guard below skipped the whole job in silence -
            # partial unreadability rendered as clean, which is invariant 1 on this parser itself.
            # Annotating a job id is ordinary YAML. Found by Fable.
            head = s.split("#", 1)[0].strip()
            if head.endswith(":"):
                job = head[:-1].strip()
                i += 1
                continue
        if in_jobs and job and ind == 4 and s.split("#", 1)[0].strip().startswith("uses:"):
            # A WHOLE EXTERNAL WORKFLOW, RUN AS A JOB. `uses:` at job level is a reusable workflow:
            # legal, ordinary, and able to fail `main` on anything it contains. This parser only
            # ever read `- ` items under a job, so the job-level key was never seen and the file
            # reported no divergence at all. The docstring named anchors and `if:` as its limits;
            # this one was not named, and unlike anchors it failed GREEN. Found by Fable.
            steps.append((job, {"__job_uses__": s.split(":", 1)[1].strip()}))
            i += 1
            continue
        if in_jobs and job and s.startswith("- "):
            if s[2:].lstrip().startswith("{"):
                # A FLOW-MAPPING STEP - `- { name: x, run: y }`. Valid YAML, accepted by Actions,
                # and `_step_keys` reads it as one nonsense key with no `run`, so `divergences`
                # dropped it through the same `run is None: continue` that once swallowed
                # `uses:`. Reported as unreadable rather than parsed. Found by Fable.
                steps.append((job, {"__unparsed__": s}))
                i += 1
                continue
            cut = ind + 2
            block, j = [raw[cut:]], i + 1
            while j < len(lines):
                if not lines[j].strip():
                    block.append("")
                elif _indent(lines[j]) <= ind:
                    break
                else:
                    block.append(lines[j][cut:])
                j += 1
            steps.append((job, _step_keys("\n".join(block))))
            i = j
            continue
        i += 1
    return steps


def divergences(workflow: str, door: str) -> list[str]:
    """Every way the two gate lists fail to be the one list they claim to be."""
    problems: list[str] = []
    # THE COMMENTS OF THE DOOR ARE NOT THE DOOR. Every `must_appear` below is matched against the
    # executable lines only, because a step commented out still leaves its prose behind and the
    # prose is what would otherwise vouch for it. See `executable_lines`.
    door = executable_lines(door)
    steps = parse_steps(workflow)
    if not steps:
        # Invariant 1 on this file's own instrument. An empty parse is "could not read the
        # workflow", and reporting it as "no divergences" would be a green built out of silence.
        return ["NO STEPS PARSED from the workflow - that is unreadable, not clean"]

    seen: set[str] = set()
    for job, step in steps:
        if "__job_uses__" in step:
            problems.append(
                f"{job}: the job IS a reusable workflow (`uses: {step['__job_uses__']}`). Every "
                "gate it runs is outside this file and can fail `main`; the door cannot be shown "
                "to match a workflow this comparison never reads.")
            continue
        if "__unparsed__" in step:
            problems.append(
                f"{job}: step `{step['__unparsed__']}` is a flow mapping, which this checker does "
                "not parse - it cannot tell whether that step can fail the build, and unknown is "
                "reported rather than assumed.")
            continue
        for unmodelled in ("continue-on-error", "if"):
            if unmodelled in step:
                problems.append(
                    f"{job}: step '{step.get('name', step.get('run', '?'))}' uses "
                    f"`{unmodelled}:`, which this checker does not model - it cannot tell whether "
                    "that step can fail the build, and unknown is reported rather than assumed")
        uses = step.get("uses")
        if uses is not None:
            # A THIRD-PARTY ACTION IS A GATE THAT CAN REDDEN `main`, and most of them ship exactly
            # to do that. This arm read `if run is None: continue`, so `uses: gitleaks-action` -
            # a step that fails the build on its own findings - was skipped as "not a command" and
            # reported as no divergence. Only the actions that configure the runner are exempt.
            action = uses.split("@", 1)[0].strip()
            if action not in BENIGN_ACTIONS:
                problems.append(
                    f"{job}: step `uses: {uses}`, a third-party action that is not runner "
                    "preparation. It can fail the build while the door knows nothing about it; "
                    "give it a row in CI_GATES or add it to BENIGN_ACTIONS with a reason.")
            continue
        run = step.get("run")
        if run is None:
            continue
        name = step.get("name")
        if name is None:
            if not _is_pure_setup(run):
                first = run.strip().splitlines()[0].strip() if run.strip() else ""
                problems.append(
                    f"{job}: an UNNAMED step runs `{first}`, which is not runner preparation. "
                    "A gate with no name cannot be matched to the door; name it and add a row.")
            continue
        seen.add(name)
        rule = CI_GATES.get(name)
        if rule is None:
            problems.append(
                f"{job}: CI step '{name}' has NO ROW in CI_GATES. It can turn `main` red while "
                "the door knows nothing about it - which is the defect this table exists for.")
        elif isinstance(rule, (Door, Capped)):
            if rule.must_appear not in door:
                problems.append(
                    f"{job}: CI step '{name}' is blocking, but scripts/push.sh does not contain "
                    f"`{rule.must_appear}` - the door checks LESS than the arbiter.")
            if isinstance(rule, Capped) and SENTINEL not in run:
                problems.append(
                    f"{job}: CI step '{name}' is declared advisory below a ceiling, but its body "
                    f"carries no `{SENTINEL}` - an advisory gate with no expiry is a permanent one.")
        elif SENTINEL not in run:
            problems.append(
                f"{job}: CI step '{name}' is declared advisory, but its body carries no "
                f"`{SENTINEL}` - an advisory gate with no expiry is a permanent one.")

    for name in CI_GATES:
        if name not in seen:
            problems.append(
                f"CI_GATES names a step '{name}' that gates.yml no longer has. A stale "
                "correspondence describes gates that are not running.")
    return problems


def _mypy_step() -> dict[str, str]:
    for _job, step in parse_steps(WORKFLOW.read_text(encoding="utf-8")):
        if step.get("name") == "mypy":
            return step
    raise AssertionError("gates.yml has no step named 'mypy'")


# --- the hand-written reader is judged by a real parser too (T-S15, class L-31) -----------------
#
# NOT a rewrite of `parse_steps` - the module docstring says why. This is the comparison D-38
# already used for `ratchet_scope.py` and `ratchet_decisions.py`: put the hand reader's output
# beside PyYAML's and let a divergence fail a test, on the live document and on a fixture the hand
# reader is documented not to cover. The two readers are compared on what `divergences()` actually
# looks at - a step's identity (its `name`, or a marker built from `run`/`uses` when it has none) -
# rather than on every key `_step_keys` happens to carry, because fields like `with:` are read by
# neither reader today and asserting equality on them would be a control for nobody's finding.

def _step_identity(keys: dict[str, object]) -> str:
    """The same identity `divergences()` reasons about, computed from either reader's output.

    A step's `name` if it has one - the only key `CI_GATES` is ever keyed by. Failing that, a
    marker from `uses` (the action name before `@`, so a trailing comment PyYAML strips and
    `_step_keys` does not - see `test_hand_written_parser_matches_pyyaml_on_the_live_workflow` -
    is not read as a divergence) or from `run`'s first line.
    """
    name = keys.get("name")
    if name is not None:
        return str(name)
    uses = keys.get("uses")
    if uses is not None:
        return f"__uses__:{str(uses).split('@', 1)[0].strip()}"
    run = keys.get("run") or ""
    first = str(run).strip().splitlines()[0] if str(run).strip() else ""
    return f"__unnamed_run__:{first}"


def _hand_step_identities(text: str) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for job, step in parse_steps(text):
        if "__job_uses__" in step:
            out.append((job, f"__job_uses__:{step['__job_uses__']}"))
        elif "__unparsed__" in step:
            out.append((job, "__unparsed__"))
        else:
            out.append((job, _step_identity(step)))
    return out


def _pyyaml_step_identities(text: str) -> list[tuple[str, str]]:
    """The real parser's reading of the same document, projected onto the identities above."""
    doc = yaml.safe_load(text)
    jobs = doc.get("jobs") if isinstance(doc, dict) else None
    out: list[tuple[str, str]] = []
    for job, body in (jobs or {}).items():
        if not isinstance(body, dict):
            continue
        if "uses" in body:
            out.append((job, f"__job_uses__:{body['uses']}"))
            continue
        for step in body.get("steps") or []:
            if not isinstance(step, dict):
                out.append((job, "__unparsed__"))
                continue
            keys = {k: step[k] for k in ("name", "run", "uses") if k in step}
            out.append((job, _step_identity(keys)))
    return out


# --- the two lists are one list ----------------------------------------------------------------

def test_every_blocking_ci_gate_is_also_at_the_door():
    """The assertion the header of gates.yml has been making, now measured."""
    assert divergences(WORKFLOW.read_text(encoding="utf-8"),
                       DOOR.read_text(encoding="utf-8")) == []


def test_the_comparison_is_able_to_fail():
    """L-16: present is not armed, and a checker nobody has seen fire is a promise.

    Each control is a divergence that really happened or really could: a blocking step the door
    lacks, a step CI grew that the table never heard of, a row outliving its step, and an advisory
    step with no expiry - which is the exact state this task found `mypy` in.
    """
    def door_gap(problems):
        return [p for p in problems if "checks LESS than the arbiter" in p]

    blocking = "jobs:\n  j:\n    steps:\n      - name: ruff\n        run: ruff check src\n"
    assert door_gap(divergences(blocking, "#!/usr/bin/env bash\npytest\n"))
    # The control for the control: the SAME workflow against a door that does run ruff reports no
    # gap. Without it, an assertion that merely finds a substring passes on a checker that reports
    # every step as missing, and the fire it demonstrates would be indiscriminate rather than real.
    assert not door_gap(divergences(blocking, "python3 -m ruff check src\n"))

    # T-MY-02: a Capped row is Door for `must_appear`. The same workflow against a door without the
    # script fires; against a door that runs it, it does not.
    capped = ("jobs:\n  j:\n    steps:\n      - name: mypy\n        run: |\n"
              "          # ADVISORY-UNTIL: 2026-12-14\n          python scripts/check_mypy_ceiling.py\n")
    assert door_gap(divergences(capped, "python3 -m ruff check src\n"))
    assert not door_gap(divergences(capped, "python3 scripts/check_mypy_ceiling.py\n"))

    untabled = ("jobs:\n  j:\n    steps:\n      - name: a gate nobody told the door about\n"
                "        run: bandit -r src\n")
    assert any("NO ROW in CI_GATES" in p for p in divergences(untabled, DOOR.read_text()))

    assert any("'ruff' that gates.yml no longer has" not in p for p in divergences(blocking, "x"))
    assert any("'mypy' that gates.yml no longer has" in p for p in divergences(blocking, "x"))

    no_expiry = ("jobs:\n  j:\n    steps:\n      - name: mypy\n"
                 "        run: mypy src --ignore-missing-imports || true\n")
    assert any("no expiry" in p for p in divergences(no_expiry, DOOR.read_text()))


def test_a_step_commented_out_at_the_door_is_not_vouched_for_by_its_own_comment():
    """The false green that shipped inside the check written to prevent it.

    `executable_lines` existed, was documented as the fix, and was never called - so the assertion
    below passed on a door whose lint, site and test steps were all commented out, because the long
    comments explaining why those steps matter still contained the strings being matched. The
    helper is only a fix once something fails without it; this is that something.
    """
    door = DOOR.read_text(encoding="utf-8")
    disabled = "\n".join(
        ("# " + ln) if ln.strip().startswith(('echo "5/9', 'echo "6/9', 'echo "7/9')) else ln
        for ln in door.splitlines())
    # The prose survives the commenting-out; that is precisely why the raw substring test passed.
    assert "-m ruff" in disabled and "npm run build" in disabled
    gaps = [p for p in divergences(WORKFLOW.read_text(encoding="utf-8"), disabled)
            if "checks LESS than the arbiter" in p]
    # 4 -> 5 on 2026-08-24. This number moves ONLY together with the NAME of the gap that was
    # added; a bare bump is a gate weakened while wearing the clothes of a fix. Exactly one arrived:
    # `tests: CI step 'build the site'`. The `tests` job (whole-tree suite) did not build the site,
    # so `test_emitted_ids_are_unique` failed in CI against an empty `web/dist` - which that test
    # correctly calls `check_did_not_run` rather than a clean sweep. Excluding it was not available:
    # the whole-tree suite is deliberately BARE. So that job builds too, under the SAME step name as
    # the one in `shipped`, which means the same CI_GATES row and the same door (`npm run build`).
    # The prior four are untouched: tests/cov, shipped/build, shipped/pytest, lint/ruff.
    #
    # 5 -> 4 on 2026-09-04, and the missing one is named rather than silently dropped:
    # `shipped: gates that read the emitted artefact` (`-m pytest`) stopped firing here, not because
    # the door checks less, but because step 8 also gained a `python3 -m pytest` call this same day
    # (T-01: bare `pytest` at the door's step 8 was `command not found` under a cron PATH that lacks
    # `~/.local/bin`, so it was made to call pytest the same way step 7 already does). This test
    # disables steps 5-7 only, and with 7's `-m pytest` gone the substring survives anyway through
    # 8's own, so the "commented-out prose still vouches" scenario this test exists to catch does not
    # occur - 8 is a live, executing line, not a comment. This is the coarse-comparison blind spot the
    # module docstring already names ("compares which COMMANDS each side runs, never the STATE"),
    # now visible from a second angle: two live steps sharing one substring instead of one live step
    # and one dead comment. Confirmed no `main`-facing gate lost coverage from this: `--cov-fail-under
    # =70` (tests/cov) and `-m ruff` (lint) each still appear on exactly the one line this scenario
    # disables, so those two gaps fire exactly as before.
    #
    # STILL 4 ON T-GL-04 (2026-09-28), WHEN THE DENOMINATOR CHANGED BUT THE SET OF DISABLED STEPS
    # DID NOT. Adding the `genlayer` job's step 9 pushed every door label from `N/8` to `N/9`,
    # which is why the literal prefixes matched above moved from `"5/8`/`"6/8`/`"7/8` to
    # `"5/9`/`"6/9`/`"7/9` in the same commit - a bare bump here with the OLD prefixes left standing
    # would have silently stopped disabling anything (no line starts with a string that no longer
    # exists), collapsed `gaps` to empty, and made this assertion fail for a reason unrelated to the
    # scenario it exists to catch. The count itself is unaffected because steps 5-7 (ruff, site,
    # tests/cov) are still the only ones this scenario disables; step 9 (genlayer) is untouched.
    assert len(gaps) == 4, f"a disabled door was reported as matching CI: {gaps}"


def test_a_gate_chained_behind_a_setup_command_is_not_read_as_setup():
    """`pip install bandit && bandit -r src` passes a prefix test and runs a gate."""
    chained = ("jobs:\n  j:\n    steps:\n"
               "      - run: pip install bandit && bandit -r src --strict\n")
    assert any("not runner preparation" in p for p in divergences(chained, DOOR.read_text()))
    # And the control for the control: genuine preparation is still waved through, or the check
    # above would be satisfied by a predicate that simply rejects everything.
    plain = "jobs:\n  j:\n    steps:\n      - run: pip install --quiet pytest pytest-cov\n"
    assert not any("not runner preparation" in p for p in divergences(plain, DOOR.read_text()))


def test_a_third_party_action_is_a_gate_and_not_merely_not_a_command():
    """`uses:` steps were skipped wholesale; most third-party actions fail the build by design."""
    uses = ("jobs:\n  j:\n    steps:\n      - name: gitleaks\n"
            "        uses: gitleaks/gitleaks-action@v2\n")
    assert any("third-party action" in p for p in divergences(uses, DOOR.read_text()))
    benign = "jobs:\n  j:\n    steps:\n      - uses: actions/checkout@v4\n"
    assert not any("third-party action" in p for p in divergences(benign, DOOR.read_text()))


def test_no_workflow_can_appear_without_being_declared():
    """This file reads one workflow; the repository may hold others that redden `main`.

    A fourth workflow file would be invisible to every assertion here while being perfectly able to
    fail the build - and the only thing that counted the workflows was the word "three" in a README.
    """
    found = {p.name for p in (ROOT / ".github" / "workflows").glob("*.yml")}
    assert found == set(DECLARED_WORKFLOWS), (
        f"undeclared: {sorted(found - set(DECLARED_WORKFLOWS))}; "
        f"declared but absent: {sorted(set(DECLARED_WORKFLOWS) - found)}. Every workflow that can "
        "fail `main` is either mirrored at the door or declared here with the reason it is not.")


def test_a_reusable_workflow_job_is_not_invisible():
    """`uses:` at JOB level runs an entire external workflow; the parser only read `- ` steps."""
    reusable = ("jobs:\n  audit:\n"
                "    uses: octo-org/sec/.github/workflows/strict-audit.yml@main\n")
    assert any("reusable workflow" in p for p in divergences(reusable, DOOR.read_text()))


def test_a_flow_mapping_step_is_reported_unreadable_rather_than_skipped():
    flow = "jobs:\n  j:\n    steps:\n      - { name: bandit, run: bandit -r src --strict }\n"
    assert any("flow mapping" in p for p in divergences(flow, DOOR.read_text()))


def test_a_commented_job_id_does_not_hide_the_steps_beneath_it():
    """Partial unreadability rendered as clean is invariant 1 turned on the parser."""
    hidden = ("jobs:\n  evil:   # bandit, strict\n    steps:\n      - name: bandit strict\n"
              "        run: bandit -r src --strict\n")
    assert any("NO ROW in CI_GATES" in p for p in divergences(hidden, DOOR.read_text()))


def test_a_gate_reached_by_command_substitution_is_not_setup():
    subst = ("jobs:\n  j:\n    steps:\n"
             "      - run: pip install --quiet $(python scripts/choose_gate.py)\n")
    assert any("not runner preparation" in p for p in divergences(subst, DOOR.read_text()))


def test_a_printed_excuse_does_not_vouch_for_the_step_it_replaces():
    """The RED-5.1 false green, one string context over: prose moved from a comment into an echo.

    `executable_lines` removed `#` comments, so the fix held for the way a step gets commented out
    and not for the way it gets announced as skipped - and the excuse message contains the very
    string the table matches on. A door running no lint reported as matching CI.
    """
    door = DOOR.read_text(encoding="utf-8")
    # T-GL-04 (2026-09-28): the door's step labels moved from `N/8` to `N/9` (see the matching note
    # on `test_a_step_commented_out_at_the_door_is_not_vouched_for_by_its_own_comment`), so the
    # literal prefix matched here moved with it - the OLD `"5/8` would silently match nothing on
    # the current door and this test would stop exercising the scenario it exists to catch.
    excused = "\n".join(
        'echo "5/9 lint skipped today: -m ruff release is broken"'
        if ln.strip().startswith('echo "5/9') else ln
        for ln in door.splitlines())
    assert "-m ruff" in excused, "the excuse still contains the matched string; that is the trap"
    assert any("'ruff' is blocking" in p for p in divergences(WORKFLOW.read_text(), excused))


def test_removing_string_literals_does_not_hide_a_gate_the_door_really_runs():
    """The control: stripping quotes must not manufacture false reds on the real door."""
    assert divergences(WORKFLOW.read_text(encoding="utf-8"),
                       DOOR.read_text(encoding="utf-8")) == []
    assert "-m ruff" in executable_lines('echo "step #5 lint"; python3 -m ruff check src\n')


def test_an_unreadable_workflow_is_not_reported_as_clean():
    assert divergences("", DOOR.read_text(encoding="utf-8")) == ["NO STEPS PARSED from the "
                                                                 "workflow - that is unreadable, "
                                                                 "not clean"]


def test_a_construct_the_parser_cannot_model_is_a_red_and_not_a_pass():
    swallowed = ("jobs:\n  j:\n    steps:\n      - name: ruff\n        continue-on-error: true\n"
                 "        run: ruff check src\n")
    assert any("does not model" in p for p in divergences(swallowed, DOOR.read_text()))


# --- the hand-written parser is judged by a real parser too (T-S15, class L-31) -----------------

def test_hand_written_parser_matches_pyyaml_on_the_live_workflow():
    """T-S15 (class L-31, closed for the ratchet readers by T-S13/D-38 on the same argument).
    `parse_steps` is a hand-written scanner, not a YAML parser, and a scanner more permissive than
    the machine it stands in for certifies files that machine reads differently - the found
    instance in `enforced_by.yaml` (D-38) is the shape this guards against here, on the document
    every gate in this file is actually judged against.
    """
    text = WORKFLOW.read_text(encoding="utf-8")
    assert _hand_step_identities(text) == _pyyaml_step_identities(text)


def test_the_mypy_step_body_hand_reads_the_same_text_pyyaml_does():
    """The one field a divergence here would actually be dangerous in: `_mypy_step()["run"]` is
    what `test_the_date_is_stated_identically_everywhere_it_is_stated` and the two tests after it
    read the advisory contract out of. `_step_keys`'s block-scalar handling keeps each line's
    indent relative to the STEP rather than to the scalar - two spaces wider than PyYAML's, which
    dedents to the scalar's own margin - so the comparison is made after `textwrap.dedent`, which
    is exactly the transform that difference is. A text divergence beyond that uniform indent would
    survive dedenting and fail this.
    """
    import textwrap
    text = WORKFLOW.read_text(encoding="utf-8")
    hand_body = _mypy_step()["run"]
    doc = yaml.safe_load(text)
    for body in doc["jobs"].values():
        for step in body.get("steps") or []:
            if isinstance(step, dict) and step.get("name") == "mypy":
                pyyaml_body = step["run"]
                break
    assert textwrap.dedent(hand_body) == pyyaml_body


def test_a_step_defined_by_an_alias_is_a_divergence_the_comparison_can_catch():
    """Proves the comparison itself can fail (invariant 5), on the construct `parse_steps`'s own
    docstring already names as unhandled: "Anchors and aliases are not followed, so a step defined
    by an alias reads as absent". PyYAML resolves the alias to the real step; `parse_steps` reads
    only the marker line `- *gate` and finds no `:` in it, so `_step_keys` returns an EMPTY dict
    for that step - not the anchored step's name, nothing. The fixture must actually diverge, or
    this test proves nothing.
    """
    aliased = ("jobs:\n  j:\n    steps:\n      - &gate\n        name: real gate\n"
               "        run: pytest\n      - *gate\n")
    hand = _hand_step_identities(aliased)
    pyyaml = _pyyaml_step_identities(aliased)
    assert hand != pyyaml, "the fixture must actually diverge, or this test proves nothing"
    assert hand == [("j", "real gate"), ("j", "__unnamed_run__:")]
    assert pyyaml == [("j", "real gate"), ("j", "real gate")]


# --- the advisory step carries an expiry, and the expiry is armed -------------------------------

def test_the_mypy_advisory_state_has_not_expired():
    """A TIME BOMB, deliberately, and the reason is the file it is written against.

    `.github/workflows/README.md` carries a section about a dated condition that expired while
    every document went on repeating it, kept as a record because "a stale condition in a CI
    document is how a pipeline comes to be described as dead while it is running". The promise
    about mypy sat four lines above that section with no date and nothing to fire - the same defect
    with the clock removed. This is the clock. The way past it is to make mypy blocking, or to move
    the date deliberately and record why; both are decisions, which is the whole point, and drift
    is not among the options.
    """
    today = datetime.now(timezone.utc).date()
    assert today <= ADVISORY_UNTIL, (
        f"mypy has been advisory past {ADVISORY_UNTIL.isoformat()}. Either it is clean and the "
        "step becomes blocking (and joins scripts/push.sh in the same commit), or the baseline is "
        f"still dirty - it was {BASELINE_2026_08_20[0]} errors in {BASELINE_2026_08_20[1]} files "
        f"on 2026-08-20, {COUNT_2026_10_19[0]} in {COUNT_2026_10_19[1]} on 2026-10-19 and "
        f"{COUNT_2026_12_21[0]} in {COUNT_2026_12_21[1]} on 2026-12-21 - and a "
        "new date is ratified in DECISIONS.md with the count that justifies it. Moving the date silently is the failure this test exists to prevent.")


def test_the_date_is_stated_identically_everywhere_it_is_stated():
    """One date, three copies, and the copies are checked - L-2 in its cheapest form."""
    stamp = ADVISORY_UNTIL.isoformat()
    assert f"{SENTINEL} {stamp}" in _mypy_step()["run"], (
        "the workflow step must carry the expiry it is governed by, so a reader of the step does "
        "not have to know this file exists")
    assert stamp in WORKFLOW_README.read_text(encoding="utf-8"), (
        "the document that makes the promise must state the date the promise expires")


def test_mypy_is_advisory_about_its_findings_and_never_about_whether_it_ran():
    """The interpretation lives in ONE program (L-2), and the step only calls it.

    `mypy ... || true` suppressed the findings, which was intended; it also suppressed mypy failing
    to start, which was not. The four states are now `scripts/check_mypy_ceiling.py`'s, run
    identically by CI and the door; the step must neither re-interpret nor swallow its exit code.
    """
    body = _mypy_step()["run"]
    assert "check_mypy_ceiling.py" in body
    assert SENTINEL in body
    assert "|| true" not in body, "`|| true` cannot tell a clean run from a broken one"
    assert not re.search(r"(?m)^\s*mypy src", body), (
        "a bare `mypy src` re-interprets mypy outside the one program that owns the verdict")


def test_the_clean_baseline_ends_the_advisory_state_rather_than_being_reported_as_success():
    """The condition is armed where it can be measured: the script, with the pinned instrument.

    mypy 2.3.1 sits in the host's `~/.local`, but the pin is 2.4.0, so a local reading from there
    would be a count from a different instrument (L-1). The door's instrument is
    `~/orchestra/lintenv`, a hash-pinned install of requirements/ci-lint.txt, and the script refuses
    any mypy that is not the pin. What is checked HERE is that the script trips on a clean run.
    """
    text = (ROOT / "scripts" / "check_mypy_ceiling.py").read_text(encoding="utf-8")
    assert "mypy is CLEAN" in text and "return 1" in text, (
        "no branch of an advisory step ends the advisory state")
    assert "fully blocking" in text


def _load_ceiling_script():
    spec = importlib.util.spec_from_file_location(
        "check_mypy_ceiling", ROOT / "scripts" / "check_mypy_ceiling.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_the_ceiling_is_keyed_by_the_pinned_mypy():
    mod = _load_ceiling_script()
    pin = mod.pinned_version(ROOT / "requirements" / "ci-lint.txt")
    assert pin in mod.CEILING, (
        f"the mypy pin moved to {pin} and no ceiling is measured under it: measure, add the row "
        "and a COUNT_<date> constant here, same commit (D-65 Decision 3)")
    assert mod.CEILING["2.4.0"] <= COUNT_2026_10_19[0]
    assert mod.CEILING["2.4.1"] <= COUNT_2026_12_21[0]
    assert mod.CEILING["2.5.0"] <= COUNT_2026_12_22[0]
    assert mod.CEILING["2.5.0"] <= COUNT_AFTER_T_MY_04[0]
    assert mod.CEILING["2.5.0"] <= COUNT_AFTER_T_MY_05[0]


STUB_MAIN = """\
import os, sys
if "--version" in sys.argv:
    print("mypy " + os.environ["STUB_VERSION"])
    sys.exit(0)
for _ in range(int(os.environ["STUB_ERRORS"])):
    print("x.py:1: error: e  [misc]")
sys.exit(int(os.environ["STUB_RC"]))
"""


def _run_ceiling(tmp_path, *, pin="2.4.0", version="2.4.0", errors=0, rc=1):
    stub = tmp_path / "stub" / "mypy"
    stub.mkdir(parents=True)
    (stub / "__init__.py").write_text("", encoding="utf-8")
    (stub / "__main__.py").write_text(STUB_MAIN, encoding="utf-8")
    req = tmp_path / "req.txt"
    req.write_text(f"mypy=={pin} \\\n    --hash=sha256:00\n", encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(tmp_path / "stub"), "STUB_VERSION": version,
           "STUB_ERRORS": str(errors), "STUB_RC": str(rc)}
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_mypy_ceiling.py"),
                        "--requirements", str(req)], env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_a_stale_instrument_is_not_measured(tmp_path):
    rc, out = _run_ceiling(tmp_path, version="2.3.1", errors=5)
    assert rc == 2 and "instrument mismatch: running mypy 2.3.1, pin is 2.4.0" in out


def test_a_pin_with_no_ceiling_is_not_measured(tmp_path):
    rc, out = _run_ceiling(tmp_path, pin="9.9.9", version="9.9.9", errors=1)
    assert rc == 2 and "no ceiling is measured under it" in out


def test_mypy_that_did_not_run_is_not_a_clean_baseline(tmp_path):
    rc, out = _run_ceiling(tmp_path, rc=3)
    assert rc == 2 and "DID NOT RUN (exit 3)" in out


def test_a_clean_run_ends_the_advisory_state(tmp_path):
    rc, out = _run_ceiling(tmp_path, errors=0, rc=0)
    assert rc == 1 and "CLEAN" in out


def test_growth_past_the_ceiling_is_red(tmp_path):
    rc, out = _run_ceiling(tmp_path, errors=44, rc=1)
    assert rc == 1 and "backlog grew: 44 > ceiling 43 under mypy 2.4.0 (D-65)" in out


def test_the_count_at_the_ceiling_is_advisory(tmp_path):
    rc, out = _run_ceiling(tmp_path, errors=43, rc=1)
    assert rc == 0 and "mypy: 43 errors - advisory under ceiling 43 (mypy 2.4.0, pinned)" in out


# --- the interpreter of the tests and reproduce jobs is the door's interpreter (T-DEP-03) -------

TEST_JOBS = ("tests", "reproduce")


def ci_test_python(workflow: str) -> set[str]:
    """The `python-version` every job in TEST_JOBS asks setup-python for, read by PyYAML."""
    jobs = yaml.safe_load(workflow)["jobs"]
    found: set[str] = set()
    for name in TEST_JOBS:
        for step in jobs[name]["steps"]:
            if "python-version" in (step.get("with") or {}):
                found.add(str(step["with"]["python-version"]))
    return found


def door_test_python_problems(workflow: str, door: str) -> list[str]:
    """Steps 7 and 8 must run in a hash-pinned venv of the SAME Python minor CI runs them on.

    The door used to run them on whatever `python3` the host had (3.10), which is how CI moving to
    3.12 for Pillow 13 would have left the door judging a different interpreter than the arbiter.
    """
    versions = ci_test_python(workflow)
    if len(versions) != 1:
        return [f"tests/reproduce jobs name {sorted(versions)} Python versions, want exactly one"]
    (ver,) = versions
    code = executable_lines(door)
    problems: list[str] = []
    # The build recipe lives in a comment (it is run by hand, like lintenv's); the guard is code.
    if f"python{ver} -m venv" not in door or (
            "--require-hashes --only-binary=:all:" not in door or "ci-tests.txt" not in door):
        problems.append(f"the door documents no hash-pinned python{ver} venv build from ci-tests.txt")
    if f'!= {ver} ]' not in code:
        problems.append(f"the door does not refuse a test venv that is not Python {ver}")
    for label in ("7/9", "8/9"):
        line = next((ln for ln in door.splitlines() if ln.startswith(f'echo "{label}')), "")
        if "$TESTENV/bin/python" not in line or "python3 -m pytest" in line:
            problems.append(f"door step {label} does not run pytest through the test venv")
    return problems


def test_the_door_runs_the_tests_on_the_python_ci_runs_them_on():
    assert door_test_python_problems(WORKFLOW.read_text(encoding="utf-8"),
                                     DOOR.read_text(encoding="utf-8")) == []


def test_a_door_on_another_python_than_ci_is_a_red():
    wf = WORKFLOW.read_text(encoding="utf-8")
    door = DOOR.read_text(encoding="utf-8")
    # CI's two jobs disagreeing with each other is a red too.
    mixed = wf.replace('python-version: "3.12"', 'python-version: "3.10"', 1)
    assert mixed != wf and any("exactly one" in p for p in door_test_python_problems(mixed, door))
    ver = next(iter(ci_test_python(wf)))
    assert any("refuse" in p for p in door_test_python_problems(wf, door.replace(f'!= {ver} ]', '!= 0 ]')))
    assert any("7/9" in p for p in door_test_python_problems(wf, door.replace("$TESTENV/bin/python", "python3")))


# --- ruff at the door is the pinned ruff, from the lint venv (T-DEP-06) ------------------------

LINT_PY = "~/orchestra/lintenv/bin/python"
LINT_TRIGGERS = ("-m ruff", "check_ruff_pin.py", "check_mypy_ceiling.py")


def door_lint_python_problems(door: str) -> list[str]:
    """Step 5 must run ruff, its pin check and the mypy ceiling through the hash-pinned lint venv.

    The door used to run `python3 -m ruff`, the host's user-site ruff, while CI ran the pin of
    requirements/ci-lint.txt: two versions of one instrument and nothing comparing them.
    """
    problems: list[str] = []
    lines = executable_lines(door).splitlines()
    first_run = None
    for n, ln in enumerate(lines):
        hits = sum(ln.count(t) for t in LINT_TRIGGERS)
        if not hits:
            continue
        first_run = n if first_run is None else first_run
        via_venv = len(re.findall(
            re.escape(LINT_PY) + r" (?:-m ruff|scripts/check_ruff_pin\.py|scripts/check_mypy_ceiling\.py)",
            ln))
        if via_venv != hits:
            problems.append(f"a lint command does not run through {LINT_PY}: `{ln.strip()}`")
    if first_run is None:
        return problems + ["the door runs no ruff, no pin check and no mypy ceiling"]
    refusal = next((n for n, ln in enumerate(lines)
                    if "[ ! -x" in ln and LINT_PY in ln), None)
    if refusal is None or refusal > first_run:
        problems.append("the missing-venv refusal does not precede the first lint command")
    step5 = next((ln for ln in door.splitlines() if ln.startswith('echo "5/9')), "")
    code5 = executable_lines(step5)
    pin, ruff = code5.find("check_ruff_pin.py"), code5.find("-m ruff")
    if ruff < 0:
        problems.append("door step 5/9 does not run ruff")
    elif pin < 0 or pin > ruff:
        problems.append("door step 5/9 does not run check_ruff_pin.py before -m ruff")
    else:
        between = code5[pin:ruff]
        if "&&" in code5 or ";" not in between:
            problems.append("door step 5/9 must join the pin check and ruff with `;`, not `&&`: "
                            "under set -e a failing left side of && does not stop the script")
    return problems


def test_the_door_lints_with_the_pinned_ruff_from_the_lint_venv():
    assert door_lint_python_problems(DOOR.read_text(encoding="utf-8")) == []


def test_a_door_that_lints_with_another_ruff_is_a_red():
    door = DOOR.read_text(encoding="utf-8")
    ruff_call = f"{LINT_PY} -m ruff check"
    pin_call = f"{LINT_PY} scripts/check_ruff_pin.py; "
    assert ruff_call in door and pin_call in door, "the fixtures must find the real lines"
    host = door.replace(ruff_call, "python3 -m ruff check")
    assert any("does not run through" in p for p in door_lint_python_problems(host))
    no_pin = door.replace(pin_call, "")
    assert any("check_ruff_pin.py before" in p for p in door_lint_python_problems(no_pin))
    anded = door.replace(pin_call, f"{LINT_PY} scripts/check_ruff_pin.py && ")
    assert any("not `&&`" in p for p in door_lint_python_problems(anded))
    refusal = "[ ! -x ~/orchestra/lintenv/bin/python ]"
    assert refusal in door
    assert any("refusal" in p for p in door_lint_python_problems(door.replace(refusal, "false")))


RUFF_STUB_MAIN = """\
import os, sys
if os.environ.get("STUB_RC", "0") != "0":
    sys.stderr.write("stub ruff: cannot start\\nsecond line\\n")
    sys.exit(int(os.environ["STUB_RC"]))
print("ruff " + os.environ["STUB_VERSION"])
"""


def _run_pin(tmp_path, *, pins=("0.17.5",), version="0.17.5", rc=0, req=True):
    stub = tmp_path / "stub" / "ruff"
    stub.mkdir(parents=True)
    (stub / "__init__.py").write_text("", encoding="utf-8")
    (stub / "__main__.py").write_text(RUFF_STUB_MAIN, encoding="utf-8")
    path = tmp_path / "req.txt"
    if req:
        path.write_text("".join(f"ruff=={p} \\\n    --hash=sha256:00\n" for p in pins)
                        + "mypy==2.4.1 \\\n    --hash=sha256:00\n", encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(tmp_path / "stub"), "STUB_VERSION": version,
           "STUB_RC": str(rc)}
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_ruff_pin.py"),
                        "--requirements", str(path)], env=env, capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


def test_ruff_at_the_pin_passes(tmp_path):
    rc, out = _run_pin(tmp_path)
    assert rc == 0 and "ruff 0.17.5 is the pin" in out


def test_ruff_not_at_the_pin_is_not_measured_and_names_the_rebuild(tmp_path):
    rc, out = _run_pin(tmp_path, version="0.17.4")
    assert rc == 2
    assert "not_measured: instrument mismatch: running ruff 0.17.4, pin is 0.17.5" in out
    assert "rebuild ~/orchestra/lintenv" in out and "--require-hashes" in out
    assert "requirements/ci-lint.txt" in out


def test_no_ruff_pin_line_is_unreadable(tmp_path):
    rc, out = _run_pin(tmp_path, pins=())
    assert rc == 2 and "not_measured: unreadable -" in out


def test_two_ruff_pin_lines_are_unreadable(tmp_path):
    rc, out = _run_pin(tmp_path, pins=("0.17.5", "0.17.4"))
    assert rc == 2 and "not_measured: unreadable -" in out


def test_a_missing_requirements_file_is_unreadable(tmp_path):
    rc, out = _run_pin(tmp_path, req=False)
    assert rc == 2 and "not_measured: unreadable -" in out


def test_ruff_that_does_not_start_is_check_did_not_run(tmp_path):
    rc, out = _run_pin(tmp_path, rc=3)
    assert rc == 2
    assert "not_measured: check_did_not_run - ruff did not start: 3, stub ruff: cannot start" in out
    assert "second line" not in out
