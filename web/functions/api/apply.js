/**
 * Intake. The one action this site asks a visitor to take, and until 2026-08-20 it did nothing.
 *
 * WHAT IT REPLACED. `onSubmit` was `preventDefault` and nothing else: measured with fetch, XHR and
 * sendBeacon all instrumented, pressing the button produced zero requests, no confirmation and no
 * error. A visitor filled in their repository and their address, pressed the only button on the
 * page, and could not tell "received" from "discarded". Worse, both fields are `required`, so the
 * visitor who left them empty got browser feedback while the one who filled them in correctly got
 * silence — the better they behaved, the less they learned.
 *
 * WHY IT MATTERS BEYOND COURTESY. Specification 1.5 starts the go/no-go clock from the first ten
 * mandate offers made, and 4.6 requires the offer to exist before the clock starts. A dead form
 * does not merely fail an applicant; it destroys the measurement the operator's decision runs on.
 *
 * WHAT "RECEIVED" MAY CLAIM. Fable's ruling: "received" asserts that someone has taken
 * responsibility for reading it, and is honest only if the submission lands somewhere a human
 * actually looks. The durable write alone does not confer that. So the record goes to KV AND a
 * notice goes to the operator's ops channel, and the reply says what actually happens next — a
 * human decision, not a service level. No "we will respond within N days": nothing on our side has
 * promised a clock, so the page may not either.
 */

const MAX = 2000;
// The longest string each field's regex could ever accept, so a longer one is refused outright.
// Repository: "https://github.com/" (19) + owner (39) + "/" (1) + name (100) + trailing "/" (1) = 160.
// (The brief's 7 + 11 + 39 + 1 + 100 + 1 sums to 159 and drops the "/" after the host, which would
// refuse the longest valid URL by one character.)
export const REPO_MAX = 19 + 39 + 1 + 100 + 1;
export const CONTACT_MAX = 254;

/** The file at the root of the default branch in which a repository shows a request's
 *  `confirm_code` (D-92). The status endpoint imports it from here. */
export const CONFIRM_PATH = ".provek-request";

function bad(reason, status = 400) {
  return Response.json({ ok: false, error: reason }, { status });
}

// VALIDATE BEFORE TRUNCATING. This used to `slice(0, MAX)` and the regex ran on the slice, so a
// 2100-character URL was stored as its first 2000 characters (record 9d6d3dbb…, QA-1023 D-1): a
// value the applicant never sent, accepted as the one they did. Trimming whitespace stays - a
// trimmed URL is the one meant - but an over-length value is `null`, never a prefix of itself.
// `""` is still the answer for a missing or non-string field, so "absent" and "too long" differ.
function clean(v, max = MAX) {
  if (typeof v !== "string") return "";
  const t = v.trim();
  return t.length > max ? null : t;
}

// THE CONSENT TEXT LIVES HERE AND NOWHERE ELSE THAT DECIDES.
//
// A record of consent is worth exactly what it can later prove: WHO agreed, WHEN, and TO WHAT
// WORDS. The third is the one systems lose. So the wording is a constant on the server and the
// stored record quotes THIS string - never the one in the request body. A client that could name
// its own consent text could manufacture a record of somebody agreeing to something they never
// saw, and the record would look identical to a real one.
//
// The page shows the same sentence to the visitor, because the words someone agrees to have to be
// on the screen where they agree. Two copies of one sentence is a rule written twice, so
// tests/test_consent_text_is_one_sentence.py compares them and goes red on drift - the same gate
// shape the README fragment uses, for the same reason.
//
// The version is bumped whenever the WORDING changes, because a stored `updates-1.0.0` has to keep
// meaning one specific paragraph forever. Old records keep their old version and stay readable;
// they are not migrated, since what somebody agreed to cannot be edited afterwards.
// 1.1.0 (D-71): the box became optional and unticked by default, so the sentence is an offer
// ("Also send me ... Optional.") rather than an agreement that the request depended on.
export const CONSENT_VERSION = "updates-1.1.0";
export const CONSENT_TEXT =
  "Also send me product updates about Provek at this address: new features, and changes to how " +
  "verification works. Optional. Not shared with anyone else; you can ask us to stop at any time.";

export async function onRequestPost({ request, env }) {
  // `request.json()` ignores the content-type, so a cross-origin `text/plain` POST - which a
  // browser sends with no preflight - wrote a record (QA-1023 D-5). Refused BEFORE the body is read.
  const type = request.headers.get("content-type") || "";
  if (!type.toLowerCase().startsWith("application/json"))
    return bad("Send JSON (content-type: application/json).", 415);

  let body;
  try {
    body = await request.json();
  } catch {
    return bad("The request body could not be read.");
  }
  // A body of `null` parsed fine and then threw on `body.website` - a Cloudflare 1101 instead of a
  // sentence (QA-1023 D-4). An array or a scalar would have done the same or read as empty fields.
  if (!(body && typeof body === "object" && !Array.isArray(body)))
    return bad("The request body could not be read.");

  // Honeypot. A field no human sees and no human fills. Turnstile is deliberately not here yet:
  // it is added if real spam arrives, not in anticipation of it, and it is cookieless when it is.
  // A per-IP limit (5 POSTs per 10 s, block 10 s) has run at the Cloudflare edge since 2026-10-23.
  // It is not in this code because the edge can count per address and this Function cannot (KV
  // cannot count honestly); Turnstile still waits for real spam (S-2).
  if (clean(body.website) !== "") return Response.json({ ok: true, id: "ignored" });

  const repo = clean(body.repo, REPO_MAX);
  const contact = clean(body.contact, CONTACT_MAX);

  // TWO FIELDS, BECAUSE THEY ARE TWO FACTS (D-23, and the previous version of this comment asked
  // for exactly this change).
  //
  // D-21 withdrew the probing mandate from the intake while no prober existed, and did it here
  // rather than only on the form, because a curl POST could otherwise grant an active mandate over
  // a live system and have it stored durably and announced to the operator as though somebody had
  // agreed to it. The form is not the security boundary (L-2). What the withdrawal left behind was
  // a single `mandate` field holding the POLICY APPLIED, so "asked for active, refused" and "asked
  // for passive" were indistinguishable in KV - invariant 1, named in this comment at the time and
  // deferred until the value could differ. T-2.12 built the prober, so it can differ now.
  //
  // WHAT EACH FIELD MEANS, AND THE SECOND ONE IS STILL A CONSTANT. `mandate_requested` is the
  // applicant's own answer and grants nothing. `mandate_applied` is what we may actually do, and
  // it is `passive` for every submission without exception: a mandate is a legal object and not a
  // checkbox (src/mandate/mandate.py), so no HTTP request can produce one. An active mandate
  // begins with a signed document naming permitted actions, a rate ceiling, what must not be
  // affected, liability, an abort condition and how it is revoked - a form cannot collect that and
  // is not asked to. Recording the request is what lets the operator start that exchange.
  const requested = clean(body.mandate);
  if (requested !== "passive" && requested !== "active")
    // NOT COERCED TO A DEFAULT, and that is the whole point of the pair. Guessing what an
    // unrecognised value meant would put our assumption in the field that records the applicant's
    // own answer, which is the collapse the two fields exist to end. The form always sends one of
    // the two, so only a hand-built client reaches this line, and it gets told why.
    return bad('The mandate field must be "passive" or "active" - it is what you are asking for, ' +
               "and we will not guess it on your behalf.");
  const mandate_requested = requested;
  const mandate_applied = "passive";

  // `null` (over length) fails both checks below. Owner is GitHub's own shape (1-39 characters,
  // no leading or trailing hyphen); the name keeps `.` because a repository may be called `a.b`,
  // but `..` never - `../..` matched the old `[\w.-]+` and is a path, not a repository.
  if (repo === null || repo === "" || repo.includes("..") ||
      !/^https:\/\/github\.com\/[A-Za-z0-9](?:[A-Za-z0-9-]{0,37}[A-Za-z0-9])?\/[A-Za-z0-9_.-]{1,100}\/?$/.test(repo))
    return bad("That does not look like a public GitHub repository URL.");
  // The old pattern took anything without `@` or whitespace, so `<b>@x.y` was a stored address.
  // Local part is the usual mailbox characters, the domain is dotted labels.
  if (contact === null || !/^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+$/.test(contact))
    return bad("That does not look like an address we could reply to.");

  // CONSENT IS A BOOLEAN THE APPLICANT ANSWERS, AND IT IS NOT A CONDITION OF THE REQUEST (D-71).
  // The address is needed to run and answer the request, so it is stored whatever this says; what
  // the tick adds is permission to write to it about something else. Bundling the two made every
  // stored `consent: true` a consequence of the button being enabled, which is evidence of nothing.
  // Not coerced: a string "true" or a missing field is a client we did not understand, and a
  // guessed answer in this field would be the collapse the field exists to prevent. The check is
  // here and not only on the form for the reason D-21 gave: a curl POST walks past the form.
  if (body.consent !== true && body.consent !== false)
    return bad("The updates field must be true or false - it is your answer to an optional " +
               "question, and we will not guess it on your behalf.");
  const consent = body.consent;
  // The version is the applicant's claim about WHICH wording was on screen, and a mismatch means
  // they were shown a page older than the one we serve. Refused rather than accepted-and-
  // relabelled: silently recording agreement to today's words for somebody who read yesterday's is
  // the precise defect this field exists to prevent. Checked only for a `true`: a `false` agrees
  // to nothing, so there is no wording to have been shown stale.
  if (consent && clean(body.consent_version) !== CONSENT_VERSION)
    return bad("This page is out of date - please reload it and submit again. (The consent wording " +
               "has changed, and we will not record agreement to words you were not shown.)");

  // T-SG-14 (`~/taskloop/briefs/SG-00-ruling-1.md` §SG-14): "a page and an application flag" -
  // `/challenge/`'s own link is the only place that ever sends this, and it is an allowlist of
  // one value rather than whatever string a client sends, for the same reason `mandate` above is
  // not coerced to a default: a value this endpoint did not itself define should never reach a
  // durable record as though it meant something. `null` (not "direct", not "") is the ordinary
  // case - every submission before this task, and every one from the plain form today.
  const origin = body.origin === "challenge" ? "challenge" : null;

  const id = crypto.randomUUID();
  const received_at = new Date().toISOString();
  // WHAT THE REPOSITORY IS ASKED TO SHOW (D-92). 16 random bytes, never the id and never derived
  // from it: the id reads the request's state, and this value is meant to become public.
  const code = Array.from(crypto.getRandomValues(new Uint8Array(16)),
                          (b) => b.toString(16).padStart(2, "0")).join("");
  const record = {
    id, confirm_code: code, received_at, repo, contact, mandate_requested, mandate_applied, origin,
    // Recorded because it is a fact about the submission, and because a verifier that keeps no
    // provenance for its own intake is asking for a trust it does not extend.
    source_country: request.headers.get("cf-ipcountry") || null,
    // WHAT MAKES THIS EVIDENCE RATHER THAN A FLAG. `consent_text` is the server constant, so the
    // record carries the words themselves and stays readable after the wording changes.
    // `user_agent` and the country above are the "from where" half; `consent_at` is deliberately
    // its own timestamp rather than a reuse of `received_at`, because they are different claims
    // even when they are one second apart.
    // An unticked box is stored as `consent: false` with the other three `null` - a measured
    // absence of an agreement, not a default and not a missing key (D-71).
    consent,
    consent_at: consent ? new Date().toISOString() : null,
    consent_version: consent ? CONSENT_VERSION : null,
    consent_text: consent ? CONSENT_TEXT : null,
    user_agent: request.headers.get("user-agent") || null,
  };

  if (!env.INTAKE) return bad("Intake storage is not configured on this deployment.", 503);
  const key = `request:${received_at}:${id}`;
  // Written BEFORE the notice, so a submission survives a failed announcement. The outcome is
  // written back after, because a record that does not carry whether anyone was told gives a
  // sweep nothing to key on - and an unwatched durable record is "received" drifting back
  // towards "discarded", which is this project's founding defect in its operational form.
  await env.INTAKE.put(key, JSON.stringify({ ...record, delivered: null }));
  // The read capability (T-IN-03, D-69): `GET /api/apply/<id>` finds the record through this key.
  // A DIFFERENT KEY from `key`, so the one-write-per-second same-key limit does not reach it. A
  // failure here is caught like the write-back below: the record is already durable, and the
  // applicant is still answered - what they lose is the status page, not the submission.
  try {
    await env.INTAKE.put(`request-id:${id}`, key);
  } catch {
    // No index, so the status page will say "no such request" for this id until the operator's
    // sweep rebuilds it. The submission itself is unaffected.
  }

  // The notice. If this fails the submission is already durable, so the visitor is not told the
  // request was lost - but the claim we may make about it changes, and the response says which.
  let delivered = false;
  if (env.TELEGRAM_BOT_TOKEN && env.TELEGRAM_CHAT_ID) {
    try {
      const text =
        `[provek] verification request\n` +
        // BOTH VALUES, because the notice is the only one of the two records a human reads in
        // time to act. An applicant asking for active probing is the one submission that needs a
        // reply the operator has to compose - a signed mandate - and a message showing only the
        // applied policy would show `passive` for every request forever and hide exactly that.
        `repo: ${repo}\ncontact: ${contact}\n` +
        `mandate requested: ${mandate_requested}, applied: ${mandate_applied}\n` +
        `updates: ${consent ? "yes" : "no"}\nid: ${id}` +
        // T-SG-14: only ever appended, never a fourth line reading "origin: none" for the ordinary
        // case - a human watching this channel every day should not be asked to parse a constant.
        (origin ? `\norigin: ${origin}` : "");
      const r = await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, {
        method: "POST",
        headers: { "content-type": "application/json" },
        body: JSON.stringify({ chat_id: env.TELEGRAM_CHAT_ID, text, disable_web_page_preview: true }),
      });
      delivered = r.ok;
    } catch {
      delivered = false;
    }
  }

  // THE WRITE-BACK IS THE ONLY STEP THAT RUNS AFTER THE SUBMISSION IS ALREADY DURABLE, AND IT WAS
  // THE ONLY UNCAUGHT ONE. Every other failure in this handler happens before the first `put`, so
  // the 500 it produces makes the form's sentence - "Not recorded ... Nothing was saved" - true.
  // A throw HERE produced the same 500 and therefore the same sentence, about a record that was
  // written eight lines above and a notice that may already have reached the operator. The form
  // was accurate on every path but the one where it was telling somebody their submission was lost
  // while it sat in KV. So the failure is caught and the answer is the true one: the request is
  // recorded, and `delivered` is the delivery outcome that was actually measured.
  //
  // NOT A RARE PATH. Workers KV documents one write per second to the same key and rejects the
  // second with a 429; this is the second write to `key` inside one invocation, separated by at
  // most a Telegram round trip and, with no Telegram credentials configured, by nothing at all.
  // On the documented behaviour the failure is ordinary rather than exceptional
  // (docs/INTAKE_OPERATIONS.md, which measured the limit and predicted this).
  //
  // AND THE RESPONSE IS DELIBERATELY THE SAME ONE THE SUCCESS PATH SENDS. The applicant has two
  // facts to be told - the request is recorded, and whether the operator was notified - and
  // neither changes with whether we managed to write the second of them down. A field reporting
  // our own bookkeeping would be a fact about us, sent to the one party who can do nothing with it
  // and read by nothing on the page.
  //
  // THE OPERATOR IS A DIFFERENT MATTER, AND THIS IS WHERE THE FIRST DRAFT WENT WRONG. It caught the
  // failure, answered honestly, wrote nothing, and defended the silence with "there is nowhere to
  // write it" - which is false, and false in a way that mattered. The limit that produces this
  // failure is one write per second TO THE SAME KEY; a different key is a different write and is
  // not refused by it. So a caught write-back left the record at `delivered: null`, which already
  // meant "the invocation died before it could answer" - and the fix quietly gave that one value a
  // second world, in which the applicant was told the truth and needs nothing. Two states of the
  // world reading identically, in the field the operator's sweep keys on: invariant 1, introduced
  // by the change that closed a different instance of it. Found by Fable.
  //
  // The sentinel is therefore written where the same-key limit does not reach, and it says what
  // was true at the moment it was written: this invocation survived the refusal and is answering.
  // A failure of BOTH writes is caught too, and then there genuinely is no durable channel left -
  // the applicant is still answered, and the record is a bare `null` with no sentinel beside it,
  // which is exactly what the death case looks like and is read the same way.
  //
  // WHAT NO CODE HERE REACHES. Between this sentinel and the `return` below, and between that
  // return and the browser, the answer can still be lost - to eviction, to a dropped connection -
  // and the form then says "Nothing was saved" over a durable record with nothing on our side to
  // show for it. That residue is smaller than it was and it is not empty; L-15 is the standing
  // form of it, and docs/INTAKE_OPERATIONS.md carries the sweep and the limit rather than a claim
  // that the case is closed.
  //
  // None of this is the fix for the same-key limit itself - one write instead of two, or the record
  // under two keys. Which of those is right depends on a reading of the namespace that only the
  // operator can take, and guessing now would spend that reading (docs/INTAKE_OPERATIONS.md).
  try {
    await env.INTAKE.put(key, JSON.stringify({ ...record, delivered }));
  } catch (refusal) {
    try {
      await env.INTAKE.put(
        `writeback-refused:${received_at}:${id}`,
        // `notice_delivered` rather than `delivered`, so the sweep's filter over the records does
        // not also match sentinels: this key is read BESIDE a record, never instead of one.
        JSON.stringify({
          of: key, id, notice_delivered: delivered,
          refused_at: new Date().toISOString(),
          // The store's own words for why it refused. A number or a boolean here would be this
          // project's oldest defect: the reason is what tells the operator whether they are
          // looking at the documented same-key limit or at something nobody has seen yet.
          reason: String((refusal && refusal.message) || refusal),
        }));
    } catch {
      // Both writes refused. There is no durable channel left, the applicant is still answered
      // honestly, and the state on disk is a record with no sentinel - which reads as "we cannot
      // tell whether this applicant was answered", the true statement about it.
    }
  }
  return Response.json({ ok: true, id, delivered, confirmation: { path: CONFIRM_PATH, code } });
}

export async function onRequestGet() {
  const res = bad("This endpoint accepts a submission, not a reading.", 405);
  res.headers.set("Allow", "POST");
  return res;
}

// A preflight or a probe is answered with what the endpoint accepts. The origin policy stays in
// `_middleware.js`; nothing here widens it.
export async function onRequestOptions() {
  return new Response(null, {
    status: 204,
    headers: { Allow: "POST, OPTIONS", "Access-Control-Allow-Methods": "POST" },
  });
}
