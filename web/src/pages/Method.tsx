/** The methodology is published in full - it is an asset, not a vulnerability (decision A-8).
 * Publishing it invites optimisation against it, which is the price of being reproducible. */

import { Facts, Page, Strip } from "../components/Chrome";

/** The copy-paste block for "Getting the link" below - `service` (schema 1.1.0, `src/collector/
 *  declaration.py::_service_from_block`), the same shape apibase.pro actually ships at
 *  github.com/whiteknightonhorse/APIbase/blob/main/provek.json. Kept generic here rather than
 *  reusing apibase.pro's own values: this is a template for a DIFFERENT project to fill in, and
 *  apibase.pro's own offering text describes apibase.pro, not a placeholder. */
const SERVICE_TEMPLATE = [
  "{",
  '  "provek_declaration": "1.1.0",',
  '  "service": {',
  '    "order_url": "https://yourproject.example/order",',
  '    "offering": "one line: what a buyer gets",',
  '    "pricing_url": "https://yourproject.example/pricing"',
  "  }",
  "}",
];

const LADDER: Array<[string, string]> = [
  ["L0", "A human performs the operation; the agent drafts or advises."],
  ["L1", "The agent performs it; a human approves each instance."],
  ["L2", "The agent performs it; a human approves by exception."],
  ["L3", "The agent performs and decides; a human may intervene but routinely does not."],
  ["L4", "Intervention requires a privileged path, and that path is recorded."],
  ["L5", "No human control path exists for this operation."],
];

export default function Method() {
  return (
    <Page>
      <div className="max-w-[46rem]">
        <h1 className="text-2xl font-semibold tracking-tight">Method</h1>
        <p className="mt-2 text-sm text-[var(--color-ink-2)]">
          Published as far as it is ratified; what is measured but not yet published as a rule is listed under Open items below. A verdict that only we can reproduce would be a brand, not a standard.
        </p>

        {/* THE ONLY REFERENCE to the provenance corpus, and it sits here rather than at the foot of
            the page because the claim it backs is made in the sentence directly above it. A page
            that asserts "published in full" and puts the link four screens below has made the
            reader hunt for the evidence - which is the shape this product exists to reject.

            Still one sentence of prose and still no nav entry (ADR-0009): a nav item would make the
            corpus a component OF this surface, which is integration rather than separation, and
            DESIGN.md rule 4 forbids the retrofit independently. A test over the emitted site
            asserts this stays the only occurrence. */}
        <div className="mt-5">
          <Strip tone="info">
            <strong>Everything here is open, including our own workings.</strong> The methodology,
            the scorer, every gate and every decision live at{" "}
            <a
              href="https://github.com/whiteknightonhorse/provek"
              className="text-[var(--color-accent)] hover:underline"
            >
              github.com/whiteknightonhorse/provek
            </a>
            : the method text under CC BY 4.0 and the code under Apache-2.0 (
            <a
              href="https://github.com/whiteknightonhorse/provek/blob/main/LICENSE"
              className="text-[var(--color-accent)] hover:underline"
            >
              LICENSE
            </a>
            ), so every published rule can be recomputed from the same inputs. The
            operating documents that produced this instrument are recorded separately at{" "}
            <a
              href="https://github.com/whiteknightonhorse/provek-method"
              className="text-[var(--color-accent)] hover:underline"
            >
              provek-method
            </a>{" "}
            &mdash; provenance, not instruction. Following them has no effect on any verdict: the
            score is computed from measured operations, and the use of a method is not one of them.
          </Strip>
        </div>

        <h2 className="mt-8 text-lg font-semibold">The ladder</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Assigned per operation, never to a company as a whole. A company can be L4 in deployment
          and L0 in pricing.
        </p>
        <div className="mt-3 bg-[var(--color-paper)] border border-[var(--color-line)] px-5 py-1">
          <Facts rows={LADDER} />
        </div>

        {/* THE WINDOW WAS A NUMBER IN `provenance` BEFORE IT WAS A RULE ANYONE COULD READ (Fable,
            2026-08-31). Every passport already states `evidence_window_days`, but nowhere on this
            page did the number decide anything in the reader's eyes - it looked like a footnote
            about how the evidence was gathered, not like the input that the author-count rungs are
            computed against. It is EVIDENCE_WINDOW_DAYS in src/collector/github.py, and it decides
            how many distinct authors a subject shows before the ladder ever looks at signatures. */}
        <h2 className="mt-8 text-lg font-semibold">The evidence window</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Author counts are read over a rolling 30-day window, not over the repository's whole
          history. A subject with one author in the last 30 days and twelve before that is read as
          one author &mdash; the window is what "distinct authors" means throughout this
          methodology, and every passport states the exact window it used as <code>evidence_window</code>{" "}
          (start and end). Reproduce: <code>{"PROVEK_UNTIL=<issued_at> python3 scripts/cohort.py"}</code>{" "}
          reads that window again exactly, subject to GitHub's own history.
          A passport that read at least one commit in the window also records the commit the reading
          was taken at, as <code>head_sha</code>. A git commit id is computed from that commit and
          from every commit before it, so a later reader who finds that commit still in the history
          of the default branch knows that no commit read then was removed or changed, and a reader
          who does not find it knows the branch is not the one that was read. A passport whose window
          held no commit records no such id, and no passport states how many commits its window
          held. Workflow runs have no such id; for them a passport states counts only.
        </p>

        <h2 className="mt-8 text-lg font-semibold">What it does not measure</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          A passport reads a subject&rsquo;s operations over an evidence window; it is not an audit
          of a single agent run.
        </p>
        <ul className="mt-2 text-sm text-[var(--color-ink-2)] list-disc pl-5 space-y-1">
          <li>decision quality</li>
          <li>profitability</li>
          <li>whether the autonomy is desirable</li>
          <li>reliability, and whether anyone is accountable</li>
        </ul>

        {/* THE DENOMINATOR IS THE PART THAT WAS MISSING (Fable, 2026-08-31). A visitor who sees
            "60" or "80" on the registry with no formula in reach reads it against an unstated
            denominator of 100, the way a school mark or a credit score would be read. The true
            denominator is 5 points per MEASURED operation - unmeasured operations drop out of the
            sum on both sides rather than counting as zero, which is the same "absence is not a
            zero" rule this page states elsewhere applied to the one number visitors are most
            likely to skim past. */}
        <h2 className="mt-8 text-lg font-semibold">The projection</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          The 0-100 number on the registry is: sum the ladder value of every MEASURED operation,
          divide by 5 times the count of operations that were measured, multiply by 100. Operations
          with no measurement do not enter the sum or the count &mdash; they are absent, not zero.
          A subject with exactly one measured operation, scored L3, projects to 60: 3 &divide; (5
          &times; 1) &times; 100. A second measured operation would change the denominator, and
          therefore the number, even if its own level changed nothing else.
        </p>

        <h2 className="mt-8 text-lg font-semibold">Evidence classes</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Every piece of evidence carries the cost of forging it. Mixing classes inside one number
          without disclosing the mix is forbidden &mdash; otherwise a score would say the same thing
          about a self-report as about a cryptographic signature.
        </p>
        <div className="mt-3 bg-[var(--color-paper)] border border-[var(--color-line)] px-5 py-1">
          <Facts
            rows={[
              ["self_reported", "the subject, for free — never enters the score"],
              ["platform_observed", "observed by the platform, forgeable by one line of configuration, not proven"],
              ["third_party_attested", "requires collusion with a third party"],
              ["cryptographically_bound", "requires compromising a key"],
            ]}
          />
        </div>

        <h2 className="mt-8 text-lg font-semibold">Not measured is a state, not a zero</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Six absences are distinguished and never collapsed. <code className="font-mono">nothing_qualified</code>:
          the check ran across candidates and none qualified. <code className="font-mono">check_did_not_run</code>:
          the check never ran. <code className="font-mono">unreadable</code>: the check ran and the source
          refused to answer. <code className="font-mono">no_evidence_in_window</code>: the check ran, the
          apparatus exists, and the evidence window held no evidence of this class &mdash; a later
          window may not be empty. <code className="font-mono">apparatus_absent</code>: the check ran and
          read an empty result because the subject has no such apparatus at all. <code className="font-mono">not_declared</code>:
          the subject&rsquo;s own declaration was read and said nothing there. Beside them sits a trap, not a
          state: the wrong source was asked, so an endpoint that cannot see the quantity answered with an
          empty list. The trap has a form in time as well: a source whose kept history starts after the start
          of the window cannot show that the earlier part was empty. No state names that case today, and a
          passport states the start and end of the window it read, not the date the history of the source
          starts. A missing measurement is not a
          violation, and a verifier that suspended a subject for its own blindness would be
          punishing someone for its own failure.
        </p>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Each absence has a party who can close it. <code className="font-mono">nothing_qualified</code>:
          the subject, because the check read what exists and none of it counted.{" "}
          <code className="font-mono">check_did_not_run</code>: Provek, because the collector is not built
          or was not run. <code className="font-mono">unreadable</code>: whoever holds the source, and the
          next run asks again. <code className="font-mono">no_evidence_in_window</code>: the subject, by its
          own activity, and every run reads the window again.{" "}
          <code className="font-mono">apparatus_absent</code>: the subject alone, by building the apparatus;
          no later read closes it. <code className="font-mono">not_declared</code>: the subject, by stating
          the field in its own declaration.
        </p>

        {/* THE ENTRANCE RETURNED WITH THE FIRST NOTE, which is the condition the comment that
            stood here set for it. A capture survived `notes_gen.py`'s own `measure()` on
            2026-08-24, so `prerender.mjs` emits the route and this sentence no longer points at a
            404 - the state `tests/test_notes_entrance.py` holds in both directions.

            THE WORDING STATES NO COUNT, and that is the whole care taken here. The sentence this
            replaces claimed in the present tense that a body of writing existed while zero notes
            were captured, which is L-16 and the defect this product sells the detection of. The
            obvious repair - "one note is published so far" - swaps one unbacked claim for another
            that nothing measures: it goes stale the moment a second note lands and no gate would
            go red over it (L-7, L-13). So the prose points at the index and lets the index do the
            counting, which is the only copy of that number that cannot drift from the artefact. */}

        {/* THE GAP THIS CLOSES (Fable, 2026-08-31). `github` is listed as `inspected` on every
            passport that could read it, and GitHub separately exposes a Deployments API - over a
            hundred records, readable anonymously - that this project has never queried. Leaving
            that unsaid let `inspected: [github]` imply more than it meant: the channel was
            inspected for commits and authorship, not for deployment history. The honest fix costs
            nothing to build: the `deployment` operation is declared in `coverage.out_of_reach`
            with the reason "collector not implemented", the same place `server`, `treasury` and
            `database` already say why they are unreached. */}
        <h2 className="mt-8 text-lg font-semibold">What "deployment" means on a passport today</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          The <code className="font-mono">github</code> channel is inspected for commits and authorship only. No collector queries
          deployment history, not even GitHub's own Deployments records, which are public.
          Every passport now states this plainly, in <code className="font-mono">coverage.out_of_reach</code>, with the reason
          "collector not implemented": a declared absence of collection, never a probe that
          ran and found nothing.
        </p>

        <h2 className="mt-8 text-lg font-semibold">Notes on the method</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Parts of the methodology carry more argument than this page has room for, and those are
          written up separately, one note to a topic. The index lists what has been captured and
          nothing else, so it is also the record of how much of the method has been written down:{" "}
          <a href="/method/notes/" className="text-[var(--color-accent)] hover:underline">
            notes on the method
          </a>
          .
        </p>

        {/* The only route to the phase-2/3 page, and it is here rather than on the landing on
            purpose. The landing's argument is built to hold at zero funders - that is the whole
            point of it - so dangling a future third side there as a reason to apply would
            reintroduce the dependency the specification deliberately removed. On the methodology
            page the same page reads as what it is: a part of the specification that is written
            down and not built - RENUMBERED, specification revision 1.4: this paragraph now
            describes phase THREE, not phase two - phase two (the Provider Catalog, "The Order
            link" above) ships today. */}
        <h2 className="mt-8 text-lg font-semibold">What is specified and not built</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          The specification also defines a third phase, in which a customer commissions work from a
          verified agent and we witness the fact of performance. None of it is in service and no
          application for it is being taken. It is written down here anyway, because what a
          specification forbids us to build is a fact about the product today:{" "}
          <a href="/phase-2/" className="text-[var(--color-accent)] hover:underline">
            phase three, and why it is not running
          </a>
          .
        </p>


        {/* THE PREDICATE, PUBLISHED AS A RULE (specification 4.2-bis point 3) - not a stylistic
            choice, a boundary Fable stated directly: the "Order" link is a fact about a passport,
            never an editorial judgement, so what it asserts and what it does not are written down
            here in the same place the ladder and the projection are. The predicate itself lives in
            `orderLinkUrl` (`web/src/types.ts`), called identically by the registry, the landing
            page's registry rail and the passport page - this section describes what running it
            means, it does not re-implement it. */}
        <h2 id="the-order-link" className="mt-8 text-lg font-semibold">The Order link</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          A subject gets an outward &ldquo;Order&rdquo; link when, at the moment the page was last
          generated, all three hold at once: the passport is <code>verified</code> (not{" "}
          <code>stale</code>, not <code>unverified</code>, not <code>in_progress</code>); the
          subject has declared an <code>https</code> order-intake URL; and the most recent anonymous
          GET against that URL succeeded. Any one of the three failing removes the link and shows
          the reason instead &mdash; there is no partial or provisional Order link.
        </p>
        <p className="mt-2 text-sm text-[var(--color-ink-2)]">
          <strong>What it asserts:</strong> that a page exists at the declared address and answered
          an anonymous reader at last check, and that the passport behind the button had not lapsed
          when the check ran.
        </p>
        <p className="mt-2 text-sm text-[var(--color-ink-2)]">
          <strong>What it does not assert:</strong> that the subject will fulfil an order, that any
          price or term shown at that address is accurate, that a transaction there is safe, that
          the address is reachable at the exact moment you click it rather than at the last
          re-measure, or that this project is a party to anything that happens after the link is
          followed. The incubator holds no funds, is not a party to the order, and does not witness
          its outcome unless both sides later request a{" "}
          <a href="/phase-2/" className="text-[var(--color-accent)] hover:underline">
            WitnessRecord
          </a>
          .
        </p>

        {/* THE HOW, NOT ONLY THE WHAT. The paragraphs above state the rule; this states the steps -
            requested directly, and kept to a template plus what each field does because a project
            handing this to its own agent needs something to copy, not a second essay. Mirrors the
            real declaration apibase.pro ships (linked below), reduced to what THIS button reads:
            `accountability` is a sibling block (D-46) that no part of `orderLinkUrl` inspects. */}
        <h3 className="mt-6 text-base font-semibold">Getting the link</h3>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Add a <code>provek.json</code> to your repository&rsquo;s root with a{" "}
          <code>service</code> block. Copy this, hand it to your own agent, and have it fill in{" "}
          <code>order_url</code> and <code>pricing_url</code> (both URLs) and <code>offering</code>{" "}
          (one line of text):
        </p>
        <div className="mt-3 overflow-x-auto bg-[var(--color-paper)] border border-[var(--color-line)] p-4">
          <pre className="font-mono text-xs leading-relaxed whitespace-pre">
            {SERVICE_TEMPLATE.join("\n")}
          </pre>
        </div>
        <p className="mt-3 text-sm text-[var(--color-ink-2)]">
          <code>order_url</code> is the only required field. It must be <code>https</code> and must
          resolve to a public address (not internal, private or loopback). We check this both
          when we read the declaration and every time we probe it. <code>offering</code>,{" "}
          <code>pricing_url</code> and <code>terms_url</code> are optional.
        </p>
        <p className="mt-2 text-sm text-[var(--color-ink-2)]">
          The file alone does not produce a button. As stated above, all three conditions must hold
          at once: the passport <code>verified</code>, the URL declared, and our own anonymous GET
          against it having last succeeded &mdash; we go to the address ourselves, we do not take
          the file&rsquo;s word for it. Not yet checked is not a partial button; it is no button.
        </p>
        <p className="mt-2 text-sm text-[var(--color-ink-2)]">
          A working example: <code>service</code> is one block inside the fuller declaration{" "}
          <a
            href="https://github.com/whiteknightonhorse/APIbase/blob/main/provek.json"
            className="text-[var(--color-accent)] hover:underline"
          >
            apibase.pro publishes
          </a>
          .
        </p>

        {/* WHY THIS LIST EXISTS AT ALL (Fable, 2026-08-31). "Declared holds the door, undeclared
            does not" - the L4 defect this page's other additions respond to was exactly an
            undeclared rule change nobody could have caught by reading this page, because the page
            said nothing for the change to contradict. Naming what is NOT yet published here is
            cheaper than the alternative, which is a reader discovering the gap by finding a
            surprising verdict, the way this one was found. */}
        <h2 className="mt-8 text-lg font-semibold">Rules as coded</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          One function, <code className="font-mono">development_initiation_level</code> in{" "}
          <code className="font-mono">src/abs_profile/ladder.py</code>, assigns the level of development
          initiation for the registry and for a single verification alike. Its rules, with the numbers:
        </p>
        <ul className="mt-2 text-sm text-[var(--color-ink-2)] list-disc pl-5 space-y-1">
          <li>Window: commits are read over the last 30 days.</li>
          <li>Closure: if every non-bot commit in the window was attributed to an identity by the platform
            or by a signature, the window is closed and the author count is a count. Otherwise it is a
            lower bound and the level is L2.</li>
          <li>L3: a closed window and at most 2 attributed identities.</li>
          <li>L4: a closed window, a sole identity, and at least 90 % of commits signed. If the signed
            share could not be measured, L4 is withheld and L3 stands.</li>
          <li>L2: no evidence above L2. It is the floor. The instrument reads identities only, so it
            cannot tell L0 or L1 from L2; no rule here assigns L0 or L1.</li>
          <li>L5 is unreachable: no rule assigns it.</li>
          <li>O1: an operation justified by this weak mixed signal alone is marked inferred.</li>
          <li>O2: a runtime trace is a workflow run started by <code className="font-mono">schedule</code> inside
            the window; without one the level is capped at L2.</li>
          <li>O3: implemented in the scorer, not exercised in production: no subject declares a level.</li>
          <li>Boundary: more than 1 000 commits in the window leave the window open, and the level is L2.</li>
        </ul>

        <h2 className="mt-8 text-lg font-semibold">Open items</h2>
        <p className="mt-1 text-sm text-[var(--color-ink-2)]">
          Measured or coded today, and not yet published here as a rule of the method:
        </p>
        <ul className="mt-2 text-sm text-[var(--color-ink-2)] list-disc pl-5 space-y-1">
          <li>the denominator <code className="font-mono">signed_commit_share</code> is a share OF &mdash; which commits are counted
            in it</li>
          <li>the <code className="font-mono">unlinked_*</code> measures and <code className="font-mono">control_map_cap</code></li>
        </ul>

      </div>
    </Page>
  );
}
