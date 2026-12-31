---
{
  "slug": "completed-work-what-is-evidenced-and-what-is-not",
  "title": "What counts as evidence that work was done - Provek",
  "h1": "What this instrument holds as evidence that work was done, and what it does not",
  "description": "What Provek holds as evidence that agent work was done: four evidence classes, six named absences, two checkable criteria, and one test-network receipt check.",
  "keys": [],
  "addresses": [
    {
      "ref": "the Method page",
      "file": "web/src/pages/Method.tsx",
      "anchor": "What it does not measure",
      "url": "/method/"
    },
    {
      "ref": "src/abs_profile/evidence.py",
      "file": "src/abs_profile/evidence.py",
      "anchor": "SCORABLE = frozenset"
    },
    {
      "ref": "src/witness/witness.py",
      "file": "src/witness/witness.py",
      "anchor": "SUPPORTED_CRITERIA = frozenset"
    },
    {
      "ref": "the Evidence Witness",
      "file": "integrations/genlayer-witness/README.md",
      "anchor": "## 7. Why this is not part of Provek scoring",
      "url": "/witness/"
    },
    {
      "ref": "the receipt attestation",
      "file": "integrations/genlayer-apibase-attest/README.md",
      "anchor": "## v0 limits"
    },
    {
      "ref": "SPEC §4",
      "file": "SPEC.md",
      "anchor": "## 4. Phase 3",
      "url": "/phase-2/"
    }
  ],
  "figures": [],
  "faq": [],
  "provenance": {
    "plan_model": "claude-sonnet-5-5",
    "prose_model": "claude-haiku-5-5",
    "generated_at": "2026-11-30",
    "topics_sha256": "ce4cd9ea5b0bd78e16c1a8f6eb5455a32900960b72bf0be5ac4f35012188bc22",
    "generator_sha256": "7655254318c459babc3fa77e6583aa0de0218158c72585d752ac84a4ef41ee29",
    "plan_sha256": "62b166bef9a2e3d0ef44b1ced38b97f2ff6bf9c1ecfbf8628507be5dd23c71d6"
  },
  "lifecycle": {
    "status": "current",
    "corrections": []
  },
  "keys_absent_reason": "nothing_on_topic_in_base",
  "keys_absent_detail": "The keyword base holds no row whose subject is what counts as evidence that work was completed. The nearest rows are about auditing an AI system ('ai agent audit process', 'how to audit agentic ai': nothing_qualified) and about verifying AI output or a licence ('how to verify ai', 'verify agent': unreadable). None carries measured demand, and each names a different subject; putting one in this note's title would promise an audit procedure the note says this instrument does not perform.",
  "figures_absent_reason": "nothing_to_measure",
  "figures_absent_detail": "This note states which kinds of evidence the instrument reads and which it does not. It reports no quantity measured across subjects, and a figure drawn to fill the slot would be decoration - forbidden by D-07."
}
---

Evidence of completed work is graded by what it costs to forge. The subject's own report never enters the score. An absent reading is one of six named states, never zero. A single result is checked only on joint request, for two machine-checkable criteria. A paid call's receipt is compared with the chain by a test-network contract, which attests payment, not service. Witnessing commissioned work is specified but not built. The passport reads a business over an evidence window, not one agent run.

## Evidence is graded by the cost of forging it

Every piece of evidence the passport holds carries the cost of forging it, and the [Method page](/method/) sorts evidence into four classes by that cost. A `self_reported` item is the subject's own account, given for free, so forging it costs 0. A `platform_observed` item is seen by the platform, but one line of configuration can change what the platform records, so it is not proven; forging it costs 1. A `third_party_attested` item requires collusion with a third party, which costs 2. A `cryptographically_bound` item requires compromising a key, which costs 3.

The subject's own report never enters the score. It lives in a separate branch of the passport (ABI-14-2), so a self-report can sit beside the score without being added to it. The evidence taxonomy gives the reason: a score that mixed the classes into one number would say the same thing about a self-report as it says about a cryptographic signature. Mixing classes inside one number without disclosing the mix is therefore forbidden.

SCORABLE is exactly the last three classes: `platform_observed`, `third_party_attested` and `cryptographically_bound`. Each of them has a forgery cost of at least 1, and the score is built only from them. The ordering describes who could forge a record and at what cost, not whether any particular record is true.

The grading has a limit that the Method page states for the passport as a whole. The passport reads operations of a business over an evidence window; it is not an audit of a single agent run. Its score also does not measure decision quality, profitability, whether the autonomy is desirable, or reliability and accountability.

## A missing reading is one of six named states, never a zero

An empty field in a passport can mean six different things, and the instrument keeps them apart. Each absence is a named state, and none is written as a zero. A zero would say that something was measured and found to be nothing. Each named state says something narrower about the check that produced the gap.

The six states are:

- `nothing_qualified`: the check ran across candidates and none qualified.
- `check_did_not_run`: the check never ran.
- `unreadable`: the check ran and the source refused to answer.
- `no_evidence_in_window`: the check ran, the apparatus exists, and the window held no evidence of this class. A later window may not be empty.
- `apparatus_absent`: the check ran and read an empty result because the subject has no such apparatus at all.
- `not_declared`: the subject's own declaration was read and said nothing there.

These distinctions matter most where two states look alike from outside. `no_evidence_in_window` and `apparatus_absent` both end in an empty result, but the first says the apparatus exists and the window was quiet, while the second says the subject has no such apparatus. Collapsing them would mistake a quiet window for a missing system, or the reverse.

Beside these six sits a trap that is not a state of its own. If the wrong source is asked, an endpoint that cannot see the quantity answers with an empty list. That empty list looks like one of the states above, but it records a question put to the wrong place, not a fact about the subject.

A missing measurement is not a violation. A verifier that suspended a subject for its own blindness would be punishing someone for its own failure, so an absent reading is never read as a breach.

## What the passport reads, and what the score leaves out

The passport reads operations of a business over an evidence window; it is not an audit of a single agent run. The [Method page](/method/) makes the same boundary concrete in its list of what the score does not measure: decision quality, profitability, whether the autonomy is desirable, and reliability, together with whether anyone is accountable. The caveat governs everything that follows, so it is stated before any mechanism is described.

Accordingly, the score says nothing about whether a given decision was sound, whether the business earned from it, whether the autonomy it grants ought to exist, or whether the system can be relied on and who answers for it. A window of clean operations and a window with failures are both read as facts about that window, not as verdicts on the agent's judgment in any one run.

Consequence for the subject of this note: the mechanisms described below add evidence and checks to the passport, but none of them turns the score into a statement about the quality of one run. Each answers a narrower question about a window or a single criterion, and each is read only at that scope.

## A single result is checked only by joint request, for two criteria

A WitnessRecord is the narrowest claim this instrument publishes about a piece of work. It is a machine-checkable acceptance criterion, run once and only by joint request of a customer and a subject. The project never starts such a check on its own initiative, because the rule A-9 allows active checks only when someone with standing has asked.

Once written, a record is permanent and immutable, and it is never recomputed. It says what the check found at the moment it ran, against the world as it stood then. A later reading does not replace it, so a record is a dated fact rather than a live field.

A criterion that no machine can check is not accepted, and no record is created for it. `run_witness` raises for anything outside `SUPPORTED_CRITERIA` and does not return a record carrying an invented third result. A record that exists is a claim that a machine checked something, so nothing weaker is published about a criterion that no machine could evaluate.

The set holds two criteria. `url_reachable` asks whether a URL answers, and `artifact_hash` asks whether an artefact at a URL matches a declared sha256. [SPEC §4](/phase-2/) names a third example, a test command with a deterministic exit, and that one is deliberately not implemented. Running an externally named command is arbitrary code execution on the host, triggered by a request from outside it, and that decision was not taken in this version.

[Evidence Witness](/witness/) is `ProvekEvidenceWitness`, a GenLayer Intelligent Contract written for exactly those two criteria. It writes a PASS/FAIL record only after GenLayer's leader/validator consensus has agreed on it. Three records were written on 2026-10-28 and read back that day with `get_result`.

It was deployed on GenLayer Testnet Bradbury Phase 2, chain id `4221`, at `0x99C23e1794ed35b429161fBEB00967D0c81DC491`. That is a test network, not a production chain. As of 2026-12-22 the network runs a newer consensus deployment that does not know this contract, so the page shows the three records as a saved copy and no new check can be requested.

Two caveats apply. The contract was deployed on a test network and takes no part in Provek's scoring. It is isolated from `src/` and `scripts/`, which an AST-scan test checks under ADR-0012, and no bridge to WitnessRecord exists yet.

The [Method page](/method/) states the scope plainly: the passport reads operations of a business over an evidence window, and it is not an audit of a single agent run. A PASS or FAIL from this contract is a result about one criterion at one moment.

Every check is requested by a single fixed operator address, set once at construction. There is no permissionless mode, so no one other than that address can point the contract at an arbitrary subject.

## A paid call's receipt is compared with the chain, which attests payment and not service

`ApibaseReceiptAttest` is the receipt attestation contract. It reads one public JSON receipt that APIbase publishes for a paid tool call, asks a configured Base JSON-RPC node for the transaction that receipt names, and records one of three results: `PASS`, `FAIL` or `NOT_FOUND`. Validators attest that the receipt matches the USDC transfer on Base. GenLayer's consensus replaces the word of a single process with several independent fetches of the same evidence.

The contract was deployed on the GenLayer test network on 2026-10-28, and the GEN it used is test GEN only. One real APIbase receipt was attested there. As of 2026-12-22 the newer consensus deployment does not know this contract either, so that record is kept as a saved copy in the integration's deployment record.

Version 0 is narrow. It accepts one rail, `x402-base`, and refuses an MPP/Tempo receipt as an unsupported rail. It attests billed calls only, so a receipt with `billed: false` is refused. It checks one asset, USDC, at the address configured for each chain. Receipts are fetched, not signed. The contract trusts neither the receipt nor the chain alone and checks that they agree, so a receipt APIbase never published is not readable.

A `PASS` establishes one thing: the payment the receipt claims is the payment recorded on the chain. The contract has no LLM, never makes a paid call and never spends anything. It does not judge the response the tool returned. It attests payment, not service.

Two caveats bound the result. The contract was deployed on a test network with test GEN, not on a production chain. It takes no part in Provek's scoring and shares no code with `src/`.

## Witnessing commissioned work is specified and not built

The specification defines a third phase, in which a customer commissions work from a verified agent and the project witnesses the fact of performance. None of it is in service, and no application for it is being taken. It is written down anyway, because what a specification forbids the project to build is a fact about the product today: [phase three, and why it is not running](/phase-2/).

Set against this phase, the instrument is narrower. The passport reads a business's operations over an evidence window, not a single agent run, and it holds classed evidence in which self-reported entries never enter the score. It holds two single-result checks, a URL answer test and an artefact hash test, each run once by joint request of a customer and a subject. It holds one payment comparison, on a test network and outside the score, which attests that a receipt matches a chain transfer and not that service was delivered. It holds no witnessed performance of commissioned work.

Classed evidence, the six named absences, the exclusion of self-report and the payment comparison describe what the instrument can say today. The performance of commissioned work is not among them, and no part of the current instrument witnesses it.
