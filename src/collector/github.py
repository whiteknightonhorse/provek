"""Evidence collection through the GitHub API - BY THE SAME CHANNEL an external subject would use.

FABLE RULING 2026-08-19, and it is load-bearing: reading a subject through host privileges (sudo)
is FORBIDDEN. A methodology that only works where we are root is not reproducible by a third party
and violates ABI-5-3. Access is ANONYMOUS: these are public reads, and a reader who holds nothing
at all can repeat them. A granted token is accepted only to widen the rate limit for a large
cohort. Self-application is thereby a rehearsal of the real protocol rather than a privileged
shortcut - and a stricter one than the original ruling asked for, because it removes the credential
rather than scoping it.

REDACTION IS MANDATORY (same ruling): discovered secrets never enter evidence artefacts. The same
code will be needed for external subjects, so it is written here now, not "later".
"""
from __future__ import annotations

import json
import re
import subprocess
import tempfile
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta, timezone

from src.abs_profile.evidence import EvidenceClass
from src.abs_profile.measured import Measurement, NotMeasured

API = "https://api.github.com"

SECRET_PATTERNS = (
    re.compile(r"gh[pous]_[A-Za-z0-9]{20,}"),
    re.compile(r"sk-ant-[A-Za-z0-9_-]{30,}"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
    re.compile(r"0x[0-9a-f]{64}"),
    # AUD-006 (Fable, 2026-09-03): the four forms above are what a stranger's repo might carry;
    # these four are what THIS project's own ~/.env carries, and a scan blind to its own inputs
    # reports success on the thing it cannot see. Kept identical, character for character, in
    # `scripts/secret_scan.sh` - LAW #ONE-PLACE, enforced by `tests/test_secret_scan_one_place.py`
    # rather than by this comment, because a comment claiming two files agree is exactly the kind
    # of claim that drifts silently (see this module's own docstring on redaction).
    re.compile(r"cfat_[A-Za-z0-9_-]{20,}"),
    re.compile(r"[ps]k1_[A-Za-z0-9]{20,}"),
    re.compile(r"r8_[A-Za-z0-9]{20,}"),
    re.compile(r"[0-9]{8,10}:[A-Za-z0-9_-]{35}"),
)


def redact(text: str) -> str:
    """Strip secrets BEFORE the text becomes an artefact.

    Redaction lives here rather than at the output: an artefact from which a secret is removed
    later has already sat in memory, in a log, and possibly in a dump.
    """
    for p in SECRET_PATTERNS:
        text = p.sub("<REDACTED>", text)
    return text


@dataclass(frozen=True)
class GitHubEvidence:
    full_name: str
    read: bool = field(default=True, kw_only=True)
    """Did the subject's source answer THIS reader?

    A repository that returns 404 to an anonymous request has not "qualified nothing" - it has
    refused. The distinction is the founding one: `nothing_qualified` says we looked at what was
    there and none of it counted; `unreadable` says the source did not answer us. Conflating them
    told readers that five subjects had been examined and found wanting, when in truth they could
    not be examined by anyone without a credential."""
    private: bool | None
    """None when the source did not answer: unknown, which is not the same as False."""
    owner: str | None = field(default=None, kw_only=True)
    """The repo's current owner login, read off the SAME `/repos/{full_name}` response `private`
    already comes from - no second call. `None` when the source did not answer (AUD-013, Fable,
    2026-09-03): a repository transfer changes who owns a subject without any code here noticing,
    because `verifier_affiliation` used to be a fact intake wrote once and every re-measure
    trusted forever. This field lets the affiliation be RE-DERIVED from the owner every pass
    instead."""
    head_sha: str | None
    signed_commit_share: Measurement
    distinct_authors: Measurement
    bot_author_share: Measurement       # share of commits from bot/app accounts
    workflow_runs: Measurement          # automated CI runs - a trace of INITIATION
    identity_window_closed: Measurement = field(default_factory=lambda: Measurement(value=None, absent=NotMeasured.UNREADABLE))
    """Was every non-bot commit attributed by the PLATFORM or by a signature?

    Closed, `distinct_authors` is a count. Open, it is a lower bound: behind one unattributed key
    there can be any number of people, and no `authors <= N` claim is provable. The ladder answers
    an open window with its floor rather than with a guess in either direction, and rather than
    with `not measured` -- which would reward a subject for injecting one anonymous commit."""
    unlinked_commit_share: Measurement = field(default_factory=lambda: Measurement(value=None, absent=NotMeasured.UNREADABLE))
    unlinked_key_count: Measurement = field(default_factory=lambda: Measurement(value=None, absent=NotMeasured.UNREADABLE))
    scheduled_runs_in_window: Measurement = field(default_factory=lambda: Measurement(value=None, absent=NotMeasured.UNREADABLE))
    """Workflow runs started by the `schedule` event inside the evidence window (T-0570, Fable).

    The runtime trace of limiter O2. `workflow_runs` counts every run of any trigger across the
    repository's whole history, so a push-triggered CI that a human starts by pushing satisfied
    "something starts without a human at the keyboard". A scheduled run is the trace that does.
    Measured zero, unreadable, and no CI apparatus at all stay three different states."""
    evidence_class: EvidenceClass = EvidenceClass.PLATFORM_OBSERVED
    notes: list[str] = field(default_factory=list)

    @property
    def has_runtime_trace(self) -> bool:
        """Is there a runtime trace of initiation (limiter O2 from the Fable ruling).

        A trace is a workflow run started by `schedule` inside the evidence window (T-0570): CI
        that only a push starts is not a trace that something starts without a human at the
        keyboard. Without such a trace, a weak signal has no right to justify L3 or above.
        """
        runs = self.scheduled_runs_in_window.value  # None exactly when not measured
        return runs is not None and runs > 0

    @property
    def runtime_trace_read(self) -> bool:
        """Did the trace READ finish? False only for `unreadable`; a measured zero and a repository
        with no CI apparatus at all are both answers, and the scorer words them differently."""
        return (self.scheduled_runs_in_window.is_measured
                or self.scheduled_runs_in_window.absent is NotMeasured.APPARATUS_ABSENT)


def publishable_source(ev: GitHubEvidence) -> bool:
    """May this subject's evidence enter a PUBLISHED verdict?

    Two conditions, and they are different facts. `ev.read` says the source answered us. `private`
    says it would not answer anyone without a credential - and evidence only we can reach is not
    evidence a third party can recompute (ABI-5-3). Either failing means the same thing for
    publication and different things for the record, which is why both are kept.

    LAW #ONE-PLACE (AUD-002, 2026-09-03): this used to be defined only inside `scripts/cohort.py`,
    the production emitter. `src/pipeline.py` - the published "single entry point" - had no honest
    equivalent and stamped coverage as `github_inspected=True` unconditionally, so it kept claiming
    "Inspected: github" for a subject whose repository never answered. Moved here, beside the
    `GitHubEvidence` it reads, so every caller shares one rule instead of each growing its own.
    """
    return bool(ev.read) and ev.private is not True


def reads_completed(ev: GitHubEvidence) -> bool:
    """Did the reads THIS VERDICT RESTS ON actually finish?

    Deliberately not `publishable_source`, which answers a different question - may this evidence
    enter a published verdict. A subject can pass that while the reads feeding the level never
    landed: the repository answers 200, the commits page does not, and the passport then prints
    "Inspected: github" three sections away from three measurements saying the source was never
    read. Both claims sit on one page and only one can be true.

    Coverage reports the READING. Scoring keeps its own rule, and this function does not touch it.
    """
    return publishable_source(ev) and not any(
        m.absent is NotMeasured.UNREADABLE
        for m in (ev.distinct_authors, ev.signed_commit_share, ev.identity_window_closed))


ANONYMOUS = "anonymous"
GRANTED = "granted_token"


def access_channel(token: str | None) -> str:
    """Which channel this evidence came through - and it is published, not assumed.

    "Reproducible by anyone" and "reproducible by someone holding a credential" are different
    claims, and this project does not let a reader guess which one they are being offered.
    """
    return GRANTED if token else ANONYMOUS


def _rate_limit_exhausted(token: str | None) -> bool:
    """Ask GitHub whether OUR budget is the reason, instead of inferring it from a status code."""
    code, body = _api("/rate_limit", token)
    if code != 200 or not isinstance(body, dict):
        return False
    core = ((body.get("resources") or {}).get("core") or {})
    return core.get("remaining") == 0


class RateLimited(RuntimeError):
    """OUR budget ran out. This is never a fact about the subject.

    Raised rather than returned, because the only honest thing to do with a read that did not
    happen is to publish no document about it. A caller catches this per subject, writes NO
    passport, and leaves the previously published row standing: stale and true beats fresh and
    invented.

    `NotMeasured.UNREADABLE` is FORBIDDEN for this case. It asserts that a source was asked and
    did not answer; here the source was never asked. On 2026-08-31 a rate-exhausted run wrote
    exactly that lie into live passports.

    THE MESSAGE NAMES WHAT WAS MEASURED, NOT A REMEDY THAT CONTRADICTS ABI-5-3 (Fable ruling on
    T-76, 2026-09-05). Until then this exception's own text advised "set PROVEK_GITHUB_TOKEN" -
    a printed rule that the executable rule in `~/orchestra/nightly_remeasure.sh` (`unset
    PROVEK_GITHUB_TOKEN`) and `scripts/cohort.py` (`REFUSED: PROVEK_GITHUB_TOKEN is set`) both
    contradict. Two rules in two places, only one of which can run, is worse than one rule that
    is merely strict: a reader who trusts the printed one takes an action the code rejects.
    """


_RATE_LIMIT_PATH = "/rate_limit"

CALLS = {"n": 0}
"""Every `api.github.com` read this process made through `_api` (T-0578, Fable ruling
AUDIT-OPUS-PROVEK-1028 q-1). The nightly used to INFER its call count from two `/rate_limit` reads
and wrote `null` three nights of three, because the run straddles the hourly reset. A counter
inside the one door cannot straddle anything. `/rate_limit` is not counted: it is the question
about the budget, and GitHub does not charge it to the budget."""

LAST_LINK: dict[str, str | None] = {"value": None}
"""The `Link` response header of the most recent `_api` read, or None. Read once, after the first
commits page, to log how many pages the window has - no behaviour hangs on it."""


def _last_page(link: str | None) -> int | None:
    """The page number of `rel="last"` in a `Link` header, or None when it names none."""
    m = re.search(r'<[^>]*[?&]page=(\d+)[^>]*>\s*;\s*rel="last"', link or "")
    return int(m.group(1)) if m else None


def _api(path: str, token: str | None = None) -> tuple[int, object]:
    """ANONYMOUS BY DEFAULT (2026-08-20).

    Public reads need no credential at all, and that much still holds. What does NOT still hold is
    the count this docstring claimed: "all three return 200... a full cohort costs 24 of the 60
    anonymous requests GitHub allows per hour." Re-measured 2026-08-24 against the live API (see
    evidence/RED-037-*): `whiteknightonhorse/gov-auction-report` now answers 404, not 200, and a
    404 short-circuits `collect_github` after the FIRST call - it never reaches the commits or runs
    endpoints - so the three subjects `measure_qm2.py` exercises cost 3 + 3 + 1 = 7 calls, not the
    flat 3-per-subject this docstring assumed. T-0570 adds ONE call per subject that has CI at all
    (the scheduled-runs read): 3 + 3 + 1 becomes 4 + 4 + 1 = 9 for those three. A collector that measures its own subjects can be
    as stale as any other measurement; this one had gone four days without being re-run against
    the sources it describes.

    The general claim survives the correction: reads are public, need no credential, and a scoped
    token remains optional. That is the strongest available form of ABI-5-3. A scoped read-only
    token would make the pipeline reproducible by anyone the operator chooses to grant one; no
    token makes it reproducible by anyone at all, which is what "a third party can recompute the
    verdict from the same inputs" actually asks for.

    WHO THIS OPTION IS FOR (T-76 ruling, Fable, 2026-09-05, replacing the paragraph this used to
    end on). This module is a library shared by every caller that reads GitHub, and a token widens
    the rate limit for a caller that does NOT publish a registry - `scripts/measure_qm2.py`'s cost
    measurement, or a diagnostic run against a scratch directory, both of which exist to be
    RE-RUN by whoever holds the token, not read by a third party from a fixed URL. Never as the
    default, and never as a requirement for such a caller either. `scripts/cohort.py` - the one
    caller that builds the artefact `provek.dev` actually serves - is NOT such a caller: it refuses
    a token outright (its own `REFUSED` gate, beside `optional_token`'s docstring) precisely because
    what IT builds must stay reproducible by an anonymous third party. A token accepted here and a
    token refused there are the same rule seen from a library and from its one publishing caller,
    not two rules in contradiction.
    """
    headers = ["-H", "Accept: application/vnd.github+json"]
    if token:
        headers = ["-H", f"Authorization: Bearer {token}", *headers]
    if path != _RATE_LIMIT_PATH:
        CALLS["n"] += 1
    LAST_LINK["value"] = None
    with tempfile.NamedTemporaryFile("r", suffix=".hdr") as hdr:
        p = subprocess.run(
            ["curl", "-s", "-D", hdr.name, "-w", "\n%{http_code}", *headers, f"{API}{path}"],
            capture_output=True, text=True, timeout=60)
        for _line in hdr.read().splitlines():
            if _line.lower().startswith("link:"):
                LAST_LINK["value"] = _line.split(":", 1)[1].strip()
    raw = p.stdout.rsplit("\n", 1)
    if len(raw) != 2:
        return 0, None
    body, code = raw
    status = int(code) if code.isdigit() else 0

    # OUR BUDGET, NOT THEIR SILENCE - AND CHECKED ON EVERY READ, NOT JUST THE FIRST.
    # Until 2026-09-01 this guard stood in `collect_github`, on `/repos`: the first of three reads.
    # Exhaustion arriving MID-WINDOW - on the commits page, or on the runs page - fell through to
    # the generic "not 200" branch and was published as `unreadable`, printing our spent budget in
    # the subject's passport as a fact about their source. `_api` is the single door every read
    # goes through, so the rule lives here and covers reads nobody has written yet.
    # `/rate_limit` is exempt: it is how this very question gets asked, and guarding it recurses.
    if path != _RATE_LIMIT_PATH and (status == 429 or (status == 403 and _rate_limit_exhausted(token))):
        # A 403 ALONE IS NOT OURS. GitHub returns it for DMCA-blocked and access-blocked
        # repositories too, and treating those as our exhaustion would abort a subject while
        # announcing a fact about us when the truth was one subject refusing - misattribution in
        # the opposite direction from the one this guard exists to prevent.
        raise RateLimited(
            f"anonymous budget of this address is spent: remaining=0 reading {path} "
            f"(HTTP {status}). Spent by this run or by a neighbour sharing the address - this "
            "process cannot tell which. Wait for the hourly window to reset; a token is not a "
            "remedy this pipeline accepts (ABI-5-3, unset PROVEK_GITHUB_TOKEN stands).")
    try:
        return status, json.loads(body)
    except Exception:
        return status, None


EVIDENCE_WINDOW_DAYS = 30
"""ASSIGNED, and already published: every passport carries it as `evidence_window_days`.

Ratified 2026-08-25 by adopting the number the documents had been promising rather than choosing
a new one. The instrument was brought to the promise; the promise was not rewritten to match the
instrument."""

COMMITS_PER_PAGE = 100
"""Structural, not policy: the largest page the GitHub commits endpoint will return.

Named because the gate that refuses bare numbers at a comparison was right to refuse this one -
read as a literal, `len(batch) < 100` is indistinguishable from a threshold somebody chose, and
the day the API changes it, the short-page test silently stops detecting the end of the window."""

COMMIT_PAGE_CEILING = 10
"""ASSIGNED. A fuse, not a window: ten pages of commits inside 30 days and the read stops UNDERREAD.

Reaching it cannot help a subject. Flooding a window is something only the subject can do, and
doing it costs them closure - the refusal points down, which is the correct direction for a gate
to be wrong in."""

CLOSURE_MASS_FLOOR = 10
"""ASSIGNED. Fewer than ten non-bot commits in the window and closure grants no level.

Closure says every commit was attributed. Over two commits that is true and means nothing, and a
subject would climb the ladder by committing almost nothing - silence as a strategy. Below the
floor the ladder answers with the same floor it gives an OPEN window, so staying quiet is never
better than being read."""

ROTATION_TRIPWIRE_SHARE = 0.5
"""ASSIGNED (T-76 ruling, Fable, 2026-09-05). NOT a running check - a threshold a human, or a
future watcher, compares against `~/orchestra/logs/remeasure_cost.jsonl` before designing rotation
(spreading the cohort across time windows, or measuring a rotating subset instead of all of it
every night).

The 2026-09-05 incident that raised the question was NOT the cohort outgrowing the budget: the
budget was already at `remaining=0` before this cohort's first request, spent by a neighbour
sharing the host's outbound address (CLAUDE.md, "ten projects share this host"; see
`scripts.cohort.optional_token`'s docstring for the measured proof). Introducing rotation FROM
THAT NIGHT would have treated a neighbour's traffic as if it were the cohort's own growth. This
constant names the shape of the night that WOULD justify rotation instead: `remaining_before ==
limit` in `remeasure_cost.jsonl` (the budget was entirely ours to spend - nobody else had touched
it that hour) AND `github_calls_measured / limit` exceeds this share (the cohort itself, not a
neighbour, is what emptied it). Until a logged night matches both halves, rotation stays
undesigned rather than guessed at from one ambiguous incident.

2026-11-16 (PROVEK-GH-BUDGET-1116, Fable): both halves now match. Counted from the journal with
`python3 -c "import json; r=[json.loads(l) for l in open('/home/incubator/orchestra/logs/remeasure_cost.jsonl')]; print(len([x for x in r if x['at']>='2026-10-27' and x['remaining_before']==x['limit'] and x['github_calls_measured'] is not None and x['github_calls_measured']/x['limit']>0.5]))"`
the answer is 15 nights between 2026-10-27 and 2026-11-16. The cause is T-0570, which added one read
per subject that has CI. The ruling: NO rotation. The night waits for a window it can finish in
(`scripts.budget_journal.night_need` / `wait_seconds_for`, T-GHB-01); rotation is designed when
`night_need` exceeds `limit`. The value stays 0.5."""


def authors_and_bot_commits(commits: list[dict]) -> tuple[set[str], int, set[str], int]:
    """Attributed authors, bot commits, and the keys nothing vouches for.

    IDENTITY IS RESOLVED BY THE PLATFORM OR BY CRYPTOGRAPHY, NEVER BY US. Platform attribution is
    a CLAIM the commit makes about its author, resolved by GitHub against the addresses on its
    accounts: linking an address to an account requires proving you control it, but the address on
    a commit is written by the committer, and anyone who knows an address on an account can write
    it. Only a signature binds. So a commit GitHub attributes to a login is attributed, and the
    count is a lower bound only for a subject that does not forge author addresses (open attack
    T13, beside T1). A signed commit is attributed by the signature. A commit with neither carries
    only the name and address its author typed into their own `git config` -- written by the side
    being measured, which is exactly what a key may not be. Merging such commits into an identity would encode a guess;
    splitting them encodes a different guess. They are counted apart instead, and the count they
    produce is a LOWER BOUND rather than a number (Fable, 2026-08-25).

    Split out of `collect_github` so it can be judged without a network: the rule it carries was
    ratified separately (ladder.SOLE_AUTHOR, 2026-08-25), and a ratified rule that only a live API
    call can exercise is a rule nothing guards.

    BOTS ARE COUNTED, BUT NOT AS AUTHORS. `distinct_authors` feeds SOLE_AUTHOR, whose docstring
    calls it the strongest signal that no HUMAN ROTA is behind the commits. A dependency bot's
    commit is not evidence of a human rota, so counting it there made the signal assert people on
    the strength of commits no person wrote - and cost a subject a level for becoming MORE
    automated, which is the one thing this ladder exists to reward.

    The test is the PLATFORM's classification, never the name. Renaming an account
    `something-bot` opens no hole: GitHub types such an account `User`, and the `[bot]` suffix
    cannot be typed into a user login at all - square brackets are not legal there, and the
    platform synthesises that suffix for Apps alone.
    """
    logins: set[str] = set()
    bot_commits = 0
    unlinked_keys: set[str] = set()
    unlinked_commits = 0
    for c in commits:
        a = c.get("author") or {}
        login = a.get("login")
        cm = (c.get("commit") or {}).get("author") or {}
        signed = bool(((c.get("commit") or {}).get("verification") or {}).get("verified"))
        if a.get("type") == "Bot" or str(login or "").endswith("[bot]"):
            bot_commits += 1        # bot_author_share still measures every one of them
            continue
        if login:
            logins.add(login)       # the PLATFORM attributed this commit to an account
        elif signed:
            logins.add(cm.get("email", "?"))   # cryptography attributed it instead
        else:
            # NEITHER the platform nor a signature vouches for who wrote this. The e-mail is
            # whatever the author's `git config` said, which the measured side writes itself.
            unlinked_keys.add(cm.get("email", "?"))
            unlinked_commits += 1
    return logins, bot_commits, unlinked_keys, unlinked_commits


def collect_github(full_name: str, token: str | None = None,
                   until: datetime | None = None) -> GitHubEvidence:
    """Gather evidence about a repository. Unreachability yields NotMeasured, never zeros.

    `until` is the END of the evidence window (T-0578); the window is `[until - 30 d, until]`.
    None means now. A caller that publishes passes the same instant it stamps as `issued_at`, so
    the window a passport declares is the window that was read, and `PROVEK_UNTIL=<issued_at>`
    reproduces it. The notes end with `github_calls=N`, this subject's own `_api` reads.
    """
    calls_before = CALLS["n"]
    ev = _collect_github(full_name, token, until)
    return replace(ev, notes=[*ev.notes, f"github_calls={CALLS['n'] - calls_before}"])


def _collect_github(full_name: str, token: str | None, until: datetime | None) -> GitHubEvidence:
    notes: list[str] = []
    def unread() -> Measurement:
        return Measurement(absent=NotMeasured.UNREADABLE)


    code, repo = _api(f"/repos/{full_name}", token)
    # The rate-limit guard used to stand HERE, and only here - which is why exhaustion that
    # arrived after this line was published as the subject's silence. It now lives in `_api`,
    # where every read passes (LAW #ONE-PLACE, Fable, 2026-09-01).
    if code != 200 or not isinstance(repo, dict):
        notes.append(redact(f"repository not read, HTTP {code}"))
        # `private` was hardcoded False here (Fable, B2). For a repository that answered 404 to
        # this reader, "private: false" is not a weaker claim - it is the OPPOSITE of the truth,
        # and it travelled downstream into the passport's self-reported block under a heading that
        # says "claimed by the subject". The subject claimed nothing; the template did. That is
        # invariant 1 and R4's shape at once, and it is refutable by anyone who opens the URL.
        return GitHubEvidence(full_name, None, None, unread(), unread(), unread(), unread(),
                              notes=notes, read=False)
    # Defaults before the branch. A source that did not answer leaves these UNREADABLE rather
    # than undefined: an exception here would read as a crash, not as an absent measurement.
    closed = unread()
    unlinked_share = unread()
    unlinked_key_count = unread()

    # THE WINDOW IS TIME, AND IT IS THE TIME WE PUBLISH. Until 2026-08-25 this read the last 50
    # commits by COUNT while every passport declared `evidence_window_days: 30`. Those are
    # different quantities, and the difference is not academic: a count window is EVACUATED BY THE
    # ACTIVITY OF THE SUBJECT BEING MEASURED. Our own repository demonstrated it - roughly fifty
    # commits in one day pushed an unattributed commit from the day before past position 50, and
    # the instrument reported a closed identity window that a 30-day reading shows open.
    #
    # A time window cannot be evacuated by working harder; it can only be waited out in real time,
    # and the dates are public, so waiting it out is visible to any reader. Between two unratified
    # numbers the PUBLISHED one wins: 30 days is a promise made in every issued document, 50 was a
    # literal in a URL that promised nothing (Fable, 2026-08-25).
    since = ((until or datetime.now(timezone.utc)) - timedelta(days=EVIDENCE_WINDOW_DAYS)).isoformat()
    # A reproduction (`until` given) must read the window it declares, so the upper bound goes to
    # GitHub too; a live run has no upper bound and reads up to now, as before.
    until_z = until.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if until else None
    until_q = f"&until={until_z}" if until_z else ""
    commits: list[dict] = []
    window_fully_read = False
    code = 0
    for page in range(1, COMMIT_PAGE_CEILING + 1):
        code, batch = _api(
            f"/repos/{full_name}/commits"
            f"?per_page={COMMITS_PER_PAGE}&since={since}{until_q}&page={page}", token)
        if page == 1 and code == 200:
            # The page count of the window, logged and nothing more: the ceiling below is a
            # stated limit (0568), and this line is how a reader sees how near a subject is to it.
            last = _last_page(LAST_LINK["value"])
            notes.append(f"commit pages in window: {last if last else 1}")
        if code != 200 or not isinstance(batch, list):
            break
        commits.extend(batch)
        if len(batch) < COMMITS_PER_PAGE:
            window_fully_read = True     # a short page means the window is exhausted
            break
    else:
        # The ceiling was reached with pages still coming. UNDERREAD is not the same finding as
        # OPEN: open means a counter-example was seen, underread means the instrument never
        # finished looking. They publish apart and weigh the same at the gate, because closure is
        # a claim about EVERY commit in the window and a partial read cannot make it.
        notes.append(f"window not fully read: stopped at the {COMMIT_PAGE_CEILING}-page ceiling")

    if code != 200:
        # THE SOURCE REFUSED. Nothing about the subject is known from here.
        signed = authors = bots = unread()
        head = None
        notes.append(redact(f"commit history not read, HTTP {code}"))
    elif not commits:
        # THE SOURCE ANSWERED AND THE WINDOW IS EMPTY. These are different worlds and collapsing
        # them was a defect I introduced with the time window: a repository whose last commit
        # predates the window had its silence reported as "we could not read it", which is a
        # statement about US wearing a statement about THEM. The read succeeded; there was simply
        # nothing inside the thirty days.
        #
        # NO_EVIDENCE_IN_WINDOW (Fable, 2026-09-01 - the fourth reason this docstring used to say
        # LAW-NOT-MEASURED had no room for). `nothing_qualified` was filed here as "the declared
        # reason closest to this" and it was closest, not correct: it reads as "the check ran and
        # examined candidates, none of which qualified", while what happened here is that the
        # window itself was empty. Two subjects (AIpush, mcp-protocol-tester) published the
        # imprecise reading all the way to the live registry, where `projection()`'s precedence
        # then picked `check_did_not_run` from their two always-unattempted operations over this
        # one - so a check that ran ended up reported as one that never did. Fixed at the source.
        signed = authors = bots = Measurement(value=None, absent=NotMeasured.NO_EVIDENCE_IN_WINDOW)
        head = None
        notes.append(f"no commits inside the {EVIDENCE_WINDOW_DAYS}-day evidence window")
    else:
        head = commits[0].get("sha")
        verified = sum(1 for c in commits
                       if (c.get("commit") or {}).get("verification", {}).get("verified"))
        logins, botn, unlinked_keys, unlinked_n = authors_and_bot_commits(commits)
        signed = Measurement(value=round(verified / len(commits), 3))
        authors = Measurement(value=len(logins))
        bots = Measurement(value=round(botn / len(commits), 3))
        # The window is CLOSED when every non-bot commit was attributed by the platform or by a
        # signature. Open, the author count cannot be an upper bound: any number of people can
        # stand behind one unattributed key.
        non_bot = len(commits) - botn
        # Closure needs all three: nothing unattributed, the whole window actually read, and
        # enough commits for the claim to mean anything. Closure over two commits is a vacuum
        # truth - true, and evidence of nothing.
        closed = Measurement(value=(unlinked_n == 0 and window_fully_read
                                    and non_bot >= CLOSURE_MASS_FLOOR))
        unlinked_share = Measurement(value=round(unlinked_n / len(commits), 3))
        unlinked_key_count = Measurement(value=len(unlinked_keys))

    code, runs = _api(f"/repos/{full_name}/actions/runs?per_page=1", token)
    if code == 200 and isinstance(runs, dict):
        total_runs = int(runs.get("total_count", 0))
        if total_runs:
            wf = Measurement(value=total_runs)
        else:
            # APPARATUS_ABSENT (Fable, 2026-09-01). This UNFILTERED read carries no window - it
            # is not a windowed read - so `total_count: 0` is not "none in the last thirty days",
            # it is "none have ever existed". Measured on `cryptocardhub-public`. Publishing that
            # as a measured `value: 0` would let a structural fact about the subject's platform
            # choice (no CI configured at all) travel through the same slot as a genuine zero-run
            # count, exactly the "zero conflated with absence" shape LAW-NOT-MEASURED exists to
            # forbid. The trait "how many CI runs" does not apply to a subject with no apparatus.
            wf = Measurement(absent=NotMeasured.APPARATUS_ABSENT)
    else:
        wf = unread()
        notes.append(f"CI runs not read, HTTP {code}")

    # THE TRACE O2 READS (T-0570): runs started by `schedule` inside the same window the commits
    # use. One more call per subject. No apparatus ever -> no second call, same absence; an
    # unreadable first read leaves the trace unreadable too.
    if wf.absent is NotMeasured.APPARATUS_ABSENT:
        sched = Measurement(absent=NotMeasured.APPARATUS_ABSENT)
    elif wf.is_measured:
        if until is not None and until_z:
            since_z = (until - timedelta(days=EVIDENCE_WINDOW_DAYS)).astimezone(
                timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            created = f"{since_z}..{until_z}"
        else:
            created = f">={since[:10]}"
        code, sruns = _api(
            f"/repos/{full_name}/actions/runs?event=schedule&created={created}&per_page=1",
            token)
        if code == 200 and isinstance(sruns, dict):
            sched = Measurement(value=int(sruns.get("total_count", 0)))
        else:
            sched = unread()
            notes.append(f"scheduled CI runs not read, HTTP {code}")
    else:
        sched = unread()

    return GitHubEvidence(full_name, bool(repo.get("private")), head,
                          signed, authors, bots, wf, notes=notes,
                          owner=(repo.get("owner") or {}).get("login"),
                          identity_window_closed=closed,
                          unlinked_commit_share=unlinked_share,
                          unlinked_key_count=unlinked_key_count,
                          scheduled_runs_in_window=sched)
