# Provek

[![gates](https://github.com/whiteknightonhorse/provek/actions/workflows/gates.yml/badge.svg)](https://github.com/whiteknightonhorse/provek/actions/workflows/gates.yml)
[![codeql](https://github.com/whiteknightonhorse/provek/actions/workflows/codeql.yml/badge.svg)](https://github.com/whiteknightonhorse/provek/actions/workflows/codeql.yml)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/whiteknightonhorse/provek/badge)](https://scorecard.dev/viewer/?uri=github.com/whiteknightonhorse/provek)

Each badge is a live run, not a picture — [what they assert](#what-the-badges-assert) is below.

**What it is.** A verification layer for businesses operated by AI agents. It measures, per
business operation, how much of a company runs without a human — and publishes the evidence
behind every number, including what could not be measured.

**Why.** Anyone can write "AI-powered" on a landing page; nobody can tell that apart from a
business machines actually run. Provek is an [ERC-8004](https://eips.ethereum.org/EIPS/eip-8004)
validator: the standard supplies identity and transport, the methodology is ours and is public, so
any third party can recompute a verdict from the same inputs — every read is anonymous and
credential-free.

**What it does.**

- Issues a machine-readable **passport** per subject: an `L0`–`L5` level per operation (never one
  number per company), evidence classed by forgery cost, and a self-declared accountability block
  that never enters the score.
- **Absence is a state, not a zero**: an unmeasured value carries its own reason
  (`check_did_not_run` is not `nothing_qualified` is not `unreadable`), never collapsed to zero.
- **Order channel.** A verified subject can declare where customers order from it. We probe that
  address ourselves before showing anything. The "Order" link appears only when the passport is
  `verified` **and** the declared address is `https` **and** our last anonymous check reached it —
  any one of those failing removes the link and shows the reason instead. How to get one:
  [provek.dev/method/#the-order-link](https://provek.dev/method/#the-order-link).
- Publishes a [registry](https://provek.dev/registry/) of verdicts; a verdict expires and lapses to
  `stale` on its own. Corrections are published in full, not quietly fixed — see the
  [corrections log](https://provek.dev/registry/corrections/).
- Takes [applications](https://provek.dev/apply/) — free, public repositories only (the operator's own private repositories are listed as unreadable, not measured), read-only
  unless a signed mandate says otherwise.

A later phase (a verified agent commissioning and witnessing paid work) is specified and not
built; [why](https://provek.dev/phase-2/) explains the boundary.

## What a verdict looks like

Below is `passport.verified.operations`, taken from
[`/data/passports/git_whiteknightonhorse_APIbase.json`](https://provek.dev/data/passports/git_whiteknightonhorse_APIbase.json) —
the complete array, extracted from that subtree and re-serialised with `json.dumps(..., indent=2)`.
It is one subtree of a passport, not a whole one: the rest carries `self_reported`,
`accountability` and provenance at `passport.*`, and coverage at `passport.verified.coverage`.
`tests/test_readme_fragment_is_verbatim.py` fails the build if this stops being an emitted
passport's operations array, entire and in order.

```json
[
  {
    "operation": "development_initiation",
    "level": "L3",
    "measured": true,
    "confidence": "inferred",
    "limiters_applied": [
      "O1:mixed_classes->inferred"
    ]
  },
  {
    "operation": "deployment",
    "level": "check_did_not_run",
    "measured": false,
    "confidence": null,
    "limiters_applied": []
  },
  {
    "operation": "treasury_control",
    "level": "check_did_not_run",
    "measured": false,
    "confidence": null,
    "limiters_applied": []
  }
]
```

Three things here are the whole product — two quoted above, and the third,
`"verifier_affiliation": "same_owner"`, one level up at `passport.verifier_affiliation`:

| | |
|---|---|
| `"level": "check_did_not_run"` | **Absence is a state, never a zero.** A verdict always says which reason applies; a zero would mean "measured, and fully non-autonomous", a different claim about the world. |
| `"confidence": "inferred"` | The published number is never stronger than the measurement behind it. |
| `"verifier_affiliation": "same_owner"` | Every record discloses whether the verifier and the subject share an owner — re-derived at each re-measure, not a label set once and trusted forever. The verifier's own GitHub owners are listed in `data/operator_owners.json`. |

## How it's built

Data flows left to right:

```
collector  ->  scorer  ->  passport  ->  registry  ->  web
src/collector  src/verify  src/passport  src/registry  web/ (Preact, prerendered)
anonymous      determin-   verified /    status rows,   static pages + a few
public reads,  istic code, self-reported valid_until    Cloudflare Functions
secrets        no LLM in   kept as                      (intake, badge, brief)
redacted       any verdict separate branches
```

`scripts/cohort.py` is the production emitter; `scripts/push.sh` is the only door outward and runs
every gate (secrets, scope, laws, language, lint, build, tests) before any push.

## Run it

The pipeline reads public sources with no credential at all, so any reader can recompute a verdict
— not only whoever holds a token.

```bash
git clone https://github.com/whiteknightonhorse/provek && cd provek
(cd web && npm ci && npm run build)                  # part of the suite judges the emitted site, not only the code
python3 -m pip install --upgrade pip                 # a stock pip mis-resolves pytest-cov's own
                                                       # coverage[toml] pin against our hash-pinned set
python3 -m pip install -r requirements/ci-tests.txt  # pinned test deps (PyYAML etc.), same set CI uses
python3 -m pytest -q                                 # the suite prints its own count
python3 scripts/cohort.py                            # re-emits public/registry + public/passports
```

## GenLayer Evidence Witness — the web page

**What it does.** A web page, [https://provek.dev/witness/](https://provek.dev/witness/), for the
GenLayer Intelligent Contract described in this repository's witness integration
(`integrations/genlayer-witness/`). In its live mode a visitor could look up the records the contract holds for a
subject, request a new check, and watch that request go through GenLayer consensus until it was
`FINALIZED` and a `PASS` or `FAIL` record existed; since 2026-12-22 the live mode is off and the page shows three saved records (see "State, 2026-12-22" below). Two criteria exist: `url_reachable` (does the URL
answer) and `artifact_hash` (do the exact bytes at the URL hash to a declared sha256). It is not
Provek's own WitnessRecord pages under `/w/`; the nav and every heading say "GenLayer Evidence
Witness" so the two are never confused.

| | |
|---|---|
| Page | https://provek.dev/witness/ |
| Contract | `0x99C23e1794ed35b429161fBEB00967D0c81DC491` |
| Explorer | https://scan.bradbury.genlayer.com/address/0x99C23e1794ed35b429161fBEB00967D0c81DC491 |
| Network | GenLayer testnet Bradbury Phase 2 (chain 4221), RPC `https://rpc-bradbury.genlayer.com` (redeployed 2026-10-28 after GenLayer reset the testnet on 2026-10-24; the pre-reset record is kept in `deployment.json`, `previous_deployments`). As of 2026-12-22 that RPC name no longer resolves and the page shows saved records only. |
| Client library | `genlayer-js` 2.0.0-rc.3, an exact pin in `web/package.json` and `web/package-lock.json` |

**State, 2026-12-22: the live mode below is switched off** (`CHAIN_STATE.live` in `web/src/witnessChainConfig.js`). The page shows the three records of 2026-10-28 as a saved copy, `GET /api/witness-submit` reports `enabled: false` with the reason, and `POST` answers `503`. The measurements are in [`integrations/genlayer-witness/deploy/README.md`](integrations/genlayer-witness/deploy/README.md), "State, 2026-12-22".

**Design of the live mode (off since 2026-12-22): reads went straight to the chain, writes went through an operator relay.**

- *Reads* (look-up, supported criteria, transaction tracking) run in the visitor's browser against
  the Bradbury RPC, which allows browser origins, so no Provek server sits in between and nothing on
  the page is a stored copy: every record shown is an RPC answer received in that session.
- *Writes* need a relay. The contract's `witness(...)` accepts only the operator as caller
  (`only the operator may request a witness check`), so a visitor's wallet cannot submit. The page's
  "Request a check" form therefore posts to `/api/witness-submit` (a Cloudflare Pages Function,
  `web/functions/api/witness-submit.js`), which validates the request exactly as the contract does
  (a bad request is a `400` naming the field, never a wasted transaction), applies rate limits,
  signs with the operator key held as the Pages secret `GL_OPERATOR_KEY` (every v0.6 write carries one fixed fee object, the one that finalized
  the D2 writes, because the SDK's fee estimate fails on Phase 2; if the operator wallet, read with `eth_getBalance`, holds less
  test GEN than its deposit, the answer is a `503` and nothing is sent; `GET` reports `funded` and `fee_quote`), and answers `202` with
  `{tx_hash, explorer_url, track_url}`. The page then opens `/witness/?tx=<hash>` and follows the
  lifecycle by reading the chain. The relay only signs and sends; the verdict is produced by GenLayer
  validators, each fetching the evidence URL on its own, and is read back from the chain.
- *Limits*: 3 requests per client per hour and 50 per UTC day for the whole service (`429` with
  `Retry-After`). Counters live in the KV binding `WITNESS_RL`; they hold counts only, never a request
  body, and the client key is a keyed hash of the address under a per-day message, never the address.
  KV has no atomic increment, so the daily cap is exact to within a few simultaneous requests.
- *Machine-readable description*: every route the site serves, with its status codes and body fields, is in https://provek.dev/openapi.json (OpenAPI 3.1, generated by `web/openapi.mjs`, held to the Function tree by `tests/test_openapi_matches_the_functions.py`, D-83).
- *Failure modes*: no secret (or a malformed one) means `GET /api/witness-submit` reports
  `{"enabled": false, ...}`, `POST` answers `503`, and the page shows "submissions temporarily
  disabled" while the read path keeps working in the live mode. An upstream failure is a `502` carrying the upstream
  message with any key material removed. The key is never logged and never present in a response.

**How a reviewer reproduced the whole workflow while the live mode was on** (no wallet needed). Since 2026-12-22 these steps cannot be followed: the page offers no look-up and no form.

1. Open https://provek.dev/witness/. The supported criteria are read live from the contract.
2. Under "Look up records for a subject" the subject `git:whiteknightonhorse/provek` is pre-filled;
   the records it lists were written by earlier checks.
3. Under "Request a check" choose `url_reachable`, enter `https://provek.dev/` and submit. The page
   moves to `/witness/?tx=<hash>`.
4. Watch the observed lifecycle (for example `PENDING`, `PROPOSING`, `COMMITTING`, `REVEALING`,
   `ACCEPTED`) until `FINALIZED`. A just-submitted hash may show "not indexed yet" for up to a minute.
5. The matching record appears with `PASS`, its observation, evidence digest and a link to the
   transaction in the explorer.
6. For a `FAIL`: request `artifact_hash` for `https://provek.dev/` with an expected digest of 64
   zeros. The validators fetch the bytes, compute the real sha256, find it differs from the
   declaration, and the record reads `FAIL` with the digest they computed.
7. `UNDETERMINED` is a possible honest outcome (validators could not agree, typically because the
   URL was unavailable to them); the page says so and claims no record.

**Tests** (from the Provek repository root; no network, no real key):

```bash
(cd web && npm ci && npm run build)
python3 -m pytest tests/test_witness_relay.py tests/test_witness_page.py -q
./scripts/push.sh --gates-only
```

`tests/test_witness_relay.py` runs the relay under Node with a mocked `genlayer-js` client and a
fake key. It compares the relay's URL rules, case by case, with the contract's own `_validate_url`,
and asserts that the key appears in no response, header, log line or stored value.

**Deployment notes.**

- Create a KV namespace and put its id in the `WITNESS_RL` entry of `web/wrangler.toml` (the
  committed id is a placeholder).
- Set the secret `GL_OPERATOR_KEY` (hex private key of the contract's operator) on the Pages project
  from standard input, never on a command line, and never commit it.
- In the live mode, after deploying, `GET https://provek.dev/api/witness-submit` must report `enabled: true` and an
  `operator` address equal to the contract's `get_operator()`.
- The Workers runtime is not exercised by the tests; the first live submission after a deploy is the
  runtime check.

## APIbase Receipt Attest — deployed on Bradbury Phase 2 on 2026-10-28

`ApibaseReceiptAttest` (`integrations/genlayer-apibase-attest/`) was deployed on the GenLayer test network on 2026-10-28, test GEN only. One real
APIbase receipt was attested there. As of 2026-12-22 the network's current consensus deployment does not know this address, so the record below is a saved copy; see `integrations/genlayer-apibase-attest/deploy/DEPLOYMENT.md`, "State, 2026-12-22".

| | |
|---|---|
| Contract | `0x1bD4C0EBC9b365905d4EBC84b944d861499afe6E` |
| Explorer | https://explorer-bradbury.genlayer.com/address/0x1bD4C0EBC9b365905d4EBC84b944d861499afe6E |
| Page | https://apibase.pro/attest/ (APIbase's page for this contract; APIbase moves it to this address when its promotion goes live) |
| Network | GenLayer testnet Bradbury Phase 2 (chain 4221), RPC `https://rpc-bradbury.genlayer.com`; deployed 2026-10-28 from commit `11474b4` after GenLayer reset the testnet on 2026-10-24 (the earlier deployment died with the reset; its entry is kept in `integrations/genlayer-apibase-attest/deploy/deployment.json`, `previous_deployments`) |
| Rail configured | `set_chain("8453", ...)`: Base mainnet, `https://mainnet.base.org`, USDC `0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913` |

Records, as of 2026-10-28 (read back that day with `list_by_receipt` and `get_attestation`; every field and transaction in
`integrations/genlayer-apibase-attest/deploy/deployment.json` and `evidence/MEASURED-019-*`, the deploy and the write in `evidence/MEASURED-017-*`):

| result | receipt id | observation | attested at (UTC) |
|---|---|---|---|
| PASS | `9dbc77f9fd66bcb8714cd064f5681005` (`myvariant.search`, 1000 atomic USDC) | `payment_matches` | 2026-10-28T09:30:52Z |

Not measured: a live `FAIL` or `NOT_FOUND` record (none was requested), and a studionet integration run for this contract.
The deployment record is `integrations/genlayer-apibase-attest/deploy/DEPLOYMENT.md`.

## APIbase dispute contracts — deployed on Bradbury Phase 2 on 2026-11-09

`ApibaseReceiptDispute` and `ApibasePaymentDispute` (`integrations/genlayer-apibase-attest/`) were deployed on the GenLayer test
network, test GEN only, from commit `9055f93` on 2026-11-09, with the refund policy `2026-11-09.1` (re-pinned 2026-11-09). 3 disputes as of 2026-11-16, all end-to-end tests by the team with its own wallets: two RELEASE and one REFUND (`paid_without_receipt`, on a 0.50 USDC transfer the team staged for this test), which APIbase booked in its refund ledger and did not pay out because the payer is a team wallet (`integrations/genlayer-apibase-attest/deploy/DEPLOYMENT.md`). As of 2026-12-22 the network's current consensus deployment does not know either address (the same State paragraph).

| Contract | Address | Explorer | Configured |
|---|---|---|---|
| `ApibaseReceiptDispute` | `0xe4e75ac47bf8350Ff705a552b7453Cf7726eF893` | https://explorer-bradbury.genlayer.com/address/0xe4e75ac47bf8350Ff705a552b7453Cf7726eF893 | `set_policy("2026-11-09.1", ...)` |
| `ApibasePaymentDispute` | `0x34e8335b70546fb37c9f2c06d472208b13b8f168` | https://explorer-bradbury.genlayer.com/address/0x34e8335b70546fb37c9f2c06d472208b13b8f168 | `set_policy`, and `set_chain("8453", ...)` with payee `0x50EbDa9dA5dC19c302Ca059d7B9E06e264936480` |

Record: `integrations/genlayer-apibase-attest/deploy/DEPLOYMENT.md`; transcripts `evidence/MEASURED-021-*`, `-022-*`, `-024-*` to `-026-*` and `-028-*` to `-031-*`.

## Where the rest is

- [`SPEC.md`](SPEC.md) — what each screen and rule must be
- [`DECISIONS.md`](DECISIONS.md) and [`docs/adr/`](docs/adr/) — every ratified decision, mistakes kept
- [`enforced_by.yaml`](enforced_by.yaml) — each load-bearing rule, with the gate and test that arm it
- [`evidence/`](evidence/) — kept runs, **including failing ones** (`RED-001`, `RED-002`,
  `TAINTED-SUDO-CORPUS`) — deleting the evidence of a violation would be a second one
- [`docs/WHY_GET_VERIFIED.md`](docs/WHY_GET_VERIFIED.md) — what verification offers a subject

## What the badges assert

| badge | who runs it | what green means |
|---|---|---|
| `gates` | us, on GitHub Actions | the ratchets, the full test suite at ≥70% coverage, lint, and the secret scan all passed on this commit |
| `codeql` | GitHub's CodeQL engine | the analysis **completed** on both Python and TypeScript — not that it found nothing |
| OpenSSF Scorecard | the OpenSSF, from their own copy | supply-chain posture, scored and published by them, not by us |

`gates` is us grading our own homework; the other two are here because their queries and rubric are
not ours.

## Licence

Methodology prose (the ladder, the evidence taxonomy, `SPEC.md`, `DECISIONS.md`, `docs/`, this
file): **[CC BY 4.0](LICENSE-CC-BY-4.0)**. Code, schemas, tests (`src/`, `tests/`, `scripts/`,
`web/`): **[Apache-2.0](LICENSE-APACHE-2.0)**. Not licensed, deliberately: the accumulated evidence
corpus and the issuer's reputation — they do not travel with the text. See [`LICENSE`](LICENSE).
