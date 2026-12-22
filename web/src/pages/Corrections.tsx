/** The corrections log, in full. All eight corrections this project has ever published, byte-for-byte.
 *
 * WHY THIS PAGE EXISTS (the corrections-log step of the phase-2 plan). `/registry/` used to carry both errata in full,
 * as two `<Strip>` blocks above the table - honest, and increasingly not what a reader who has
 * already seen them wants above the table every time. Moving the text here is not editing it: a
 * corrections log that silently reworded what it corrects would be the exact defect this project
 * exists to catch, one level up. So the two erratum bodies below are the ORIGINAL text, unchanged,
 * and `tests/test_registry_corrections.py` holds them to that byte-for-byte, against a fixture
 * captured from the commit that moved them here.
 *
 * THE 2026-08-25 ERRATUM CARRIES A RESOLUTION, ADDED BESIDE IT, NEVER INSIDE IT (D-28's own rule,
 * applied here). Its original text says the registry "is being re-measured" and that corrected
 * verdicts "will be re-issued" - true in the present tense on 2026-08-25, false by the time this
 * page was written: the re-measure completed, every live passport has carried profile 1.1.0 (the
 * time-windowed reading) since, and the corrected verdicts ARE the ones on `/registry/` today.
 * Editing the original sentence to the past tense would erase the fact that a promise was made in
 * public before it was kept; appending a dated resolution beside it keeps both facts on the page.
 *
 * THE 2026-09-03 ERRATUM (AUD-001, Fable's cross-repository sweep) is published rather than
 * quietly folded into the intake fix it describes - D-28's rule again, this time for a stored fact
 * about a row rather than a stale sentence about a process. See D-54 in DECISIONS.md for the full
 * incident.
 */

import { Page, Strip } from "../components/Chrome";

export default function Corrections() {
  return (
    <Page>
      <div className="max-w-[46rem]">
        <nav className="text-xs text-[var(--color-ink-3)] mb-3">
          <a href="/registry/" className="text-[var(--color-accent)] hover:underline">Registry</a>
          <span className="mx-1.5">›</span>
          <span>Corrections</span>
        </nav>

        <h1 className="text-2xl font-semibold tracking-tight">All corrections</h1>
        <p className="mt-2 text-sm text-[var(--color-ink-2)]">
          Every erratum this project has published, in full and unabridged. Eight exist today.
        </p>

        {/* THE MOVE, NAMED. A reader who bookmarked or quoted the original location on `/registry/`
            should find the same words here, not a summary standing in for them. */}
        <p className="mt-3 text-xs text-[var(--color-ink-3)]">
          We first published the first two corrections below directly on the registry page.
          We moved them to this page on 2026-09-02, unabridged, when we gave the registry itself
          a single compact line pointing here instead of carrying the full text of every correction
          it has ever needed. We published the third directly here, at the address this page has
          carried since that move. We added the fourth on 2026-10-23, for a change made on 2026-09-01
          that had no notice of its own. We added the fifth on 2026-10-26, for a subject withdrawn
          from the registry because its project no longer exists. We added the sixth on 2026-10-26, for a
          method note that stated two live author counts the registry did not show.
          We added the seventh on 2026-11-18, for a change of 2026-11-12 that had no notice of its own.
          We added the eighth on 2026-12-22, for a method note that stated a registry count the registry
          did not show.
        </p>

        <div className="mt-6 space-y-4">
          <div>
            <Strip tone="warn">
              <strong>Erratum, 2026-08-25.</strong> Every passport issued under profile 1.0.0 states an
              evidence window of 30 days. The collector read the last 50 commits by count instead, and
              never looked at a date. The whole registry is being re-measured against the window that
              was published; corrected verdicts will be re-issued together, in whichever direction each
              one moves, and the superseded documents will stay readable rather than disappear.
            </Strip>
            {/* THE RESOLUTION - beside the erratum, never inside it (D-28). */}
            <div className="mt-2 pl-4 border-l-2 border-[var(--color-line-2)]">
              <p className="text-xs text-[var(--color-ink-3)]">
                <strong className="text-[var(--color-ink-2)]">Resolved, 2026-08-25 into 2026-09-02.</strong>{" "}
                The re-measure above completed the same day we announced it. Every passport on the
                registry has carried profile 1.1.0 - the time-windowed reading this erratum promised -
                since; the phrase &ldquo;is being re-measured&rdquo; in the paragraph above described a
                state that no longer holds by the time a reader sees it, and we leave it as we wrote it
                rather than quietly editing it to agree with what happened afterward.
              </p>
            </div>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Erratum, 2026-08-31.</strong> A defect in the rule, not the data: the cohort
              granted L4 to a sole author without checking the signature share the published
              methodology requires for that rung. The rule now matches what is published; APIbase, the
              one passport the defect affected, moved from L4 to L3 (projection 80 to 60). Nothing here
              disappears &mdash; this notice stays up next to the one it follows.
            </Strip>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Erratum, 2026-09-03.</strong> A defect in the corpus, not the rule that reads
              it: cryptocardhub-public, a repository the operator owns, was admitted to the registry
              on 2026-08-25 marked independent, and no gate ever compared that stored value to the
              owner the repository's own name states. The row read as an independent verification of
              the operator's own project for the length of that error. It now reads same_owner, the
              passport has been re-issued, and a gate added the same day refuses to publish the
              registry if any subject the operator owns carries anything else.
            </Strip>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Correction, 2026-09-01.</strong> APIbase&rsquo;s autonomy projection moved from 60
              to 40 and its development-initiation level from L3 to L2 when it was re-measured that
              day. No defect in the rule or in the earlier data was found: between the two
              measurements the repository&rsquo;s head moved, and the 30-day window then held a commit
              whose author the platform did not attribute to an account (unlinked commit share 0.0 to
              0.009; one unlinked key). Under platform closure &mdash; an author count is a count only
              when every non-bot commit in the window is attributed &mdash; an open identity window
              floors the level at L2. The earlier figure was a true reading of the window it was
              taken from, and is superseded.
            </Strip>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Correction, 2026-10-26.</strong> Subject withdrawn: project retired 2026-10. The
              subject audiobook-shorts-series was removed from the registry, and its passport and
              badge with it, because the project it described no longer exists. Its row read
              unverified with the reason unreadable and carried no verdict, so no verdict changed.
              Git history and copies kept by third parties still hold what was published (D-72).
            </Strip>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Correction, 2026-10-26.</strong> The method note on the autonomy levels said
              that &ldquo;provek stays L3 because a second identity remains&rdquo; and that APIbase
              had a &ldquo;single author&rdquo; and was L3 because its signed share was 0.0. The
              registry showed neither: on 2026-10-23 and again on 2026-10-26, provek had one
              attributed author (signed share 0.302, then 0.283) and APIbase had two (signed share
              0.013, then 0.022). The note has been rewritten with each live number dated, and now
              says what platform attribution does and does not prove: an author address is written
              by the committer, so the count is a lower bound only for a subject that does not forge
              it. No score, threshold or rule changed. Interested party: the operator&rsquo;s own
              subjects; found by an external audit (Opus, 2026-10-24).
            </Strip>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Correction, 2026-11-12.</strong> provek&rsquo;s autonomy projection moved from 60
              to 40 and its development-initiation level from L3 to L2 when it was re-measured that
              day. No defect in the rule or in the earlier data was found. Between the two
              measurements the repository&rsquo;s head moved, and the 30-day window then held one
              commit that the platform did not attribute to an account (unlinked commit share 0.0 to
              0.008; one unlinked key). It is commit c57c779: one of our own task sessions wrote it
              under a name and address typed on the command line instead of the identity this
              repository is configured with. Under platform closure an open identity window floors
              the level at L2. The figure of 40 is a true reading and stands for as long as that
              commit is inside the window; we do not rewrite published history to move it.
              Interested party: the operator&rsquo;s own subject.
            </Strip>
            {/* THE RESOLUTION - beside the erratum, never inside it (D-28). */}
            <div className="mt-2 pl-4 border-l-2 border-[var(--color-line-2)]">
              <p className="text-xs text-[var(--color-ink-3)]">
                <strong className="text-[var(--color-ink-2)]">Resolved, 2026-12-12.</strong>{" "}
                The re-measure of that day read the level L3 and the projection 60 again. Commit
                c57c779 was by then older than the 30-day window, and the window held no commit that
                the platform did not attribute to an account (unlinked commit share 0.0; no unlinked
                key). The commit itself is unchanged and stays in the history. The door a commit
                passes on its way to the repository now refuses one whose author is not the identity
                this repository is configured with. We leave the paragraph above as we wrote it.
              </p>
            </div>
          </div>

          <div>
            <Strip tone="warn">
              <strong>Correction, 2026-12-22.</strong> The method note on the six states of absence
              said that &ldquo;two of three operations on every current subject read
              not_measured&rdquo;. The registry did not show that. At the note&rsquo;s last edit on
              2026-10-26, three of nine subjects had one of three operations measured and six had
              none; on 2026-12-22, five of nine have one and four have none. The sentence
              understated what is absent. The note now gives the count with its date. No score,
              threshold or rule changed. Interested party: the operator&rsquo;s own instrument; found
              by our own read of the registry on 2026-11-25.
            </Strip>
          </div>
        </div>

        <p className="mt-6 text-xs text-[var(--color-ink-3)]">
          Nothing here disappears when we supersede or resolve a correction. A registry whose past
          statements can quietly vanish is not one whose present statements anyone can trust.
        </p>
      </div>
    </Page>
  );
}
