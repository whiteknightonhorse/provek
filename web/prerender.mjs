/**
 * Static emit. Writes one real HTML file per route, plus 404.html, sitemap.xml and robots.txt.
 *
 * WHY THIS EXISTS. Before 2026-08-20 the whole site was one URL: routing was by hash, so a crawler
 * saw nothing after the `#`, and the raw HTML body contained zero characters of text. The registry
 * and all eight passports had no address anyone could index, cite, or archive. D-01 requires a
 * passport to stand alone and be readable a year later; a fragment behind an empty body cannot be
 * linked from a due-diligence memo. Answer engines make it sharper still - most fetch HTML and run
 * no JavaScript, so the site was invisible to them however good the content was.
 *
 * Structured data is deliberately conservative. A passport is a `Report` - a document stating
 * findings - never a `Review` or anything carrying `ratingValue`, because rating semantics are
 * endorsement and would encode into metadata the exact misreading D-02 exists to prevent. An
 * unmeasured operation is emitted as a named PropertyValue with the string `not_measured` and its
 * reason: no schema has a slot for absence, and inventing a zero would be the founding defect.
 */
import { readFileSync, writeFileSync, mkdirSync, readdirSync, existsSync } from "node:fs";
import { dirname, join } from "node:path";
import { loadNotes, noteArticle, notesIndexArticle, noteLd } from "./notes/emit.mjs";
import { loadTemplates } from "../templates/emit.mjs";
import { slugOf, withdrawnSlugs, passportRows } from "./discovery.mjs";
import { buildRegistryMarkdown, buildPassportMarkdown, buildLandingMarkdown }
  from "./markdown.mjs";
import { pageMarkdown } from "./html_to_markdown.mjs";
import { buildPagesArtefacts } from "./pages_feed.mjs";

const DIST = "dist";
const SITE = "https://provek.dev";

/** HTML comments are stripped from the SHELL ONLY (T-WB-01, audit H2). `web/index.html` keeps its
 *  comments as the record for whoever edits it, but this file injects the built shell into every
 *  route and 404.html, so each one would ship the same ~3.7 KB of commit hashes and post-mortems to
 *  every visitor. Rendered page bodies are NOT stripped: preact-render-to-string emits no marker
 *  comments (that is React's hydration habit), so nothing legitimate needs protecting - and
 *  `write()` / the 404 emit throw if a comment still reaches a file, which is what would tell us
 *  the day a renderer started to. */
const stripComments = (html) => html.replace(/<!--[\s\S]*?-->/g, "");
const assertNoComment = (html, route) => {
  if (/<!--/.test(html)) throw new Error(`comment leaked into ${route}`);
};
const shellRaw = stripComments(readFileSync(join(DIST, "index.html"), "utf8"));

/** THE FONTS ARE PRELOADED BECAUSE THE FIRST LONG PAGE ON THIS SITE MEASURED THE COST OF NOT
 *  DOING IT. `@fontsource` ships `font-display: swap`, and the faces are referenced from inside the
 *  stylesheet, so a browser cannot discover them until the CSS has been fetched and parsed. Text
 *  therefore paints in the fallback and reflows when the real face arrives.
 *
 *  On the short pages that was invisible in use and nearly invisible in measurement - the landing
 *  reads CLS 0.0608. The first method note is a 5404px column of prose, where the same swap moved
 *  the whole of `<main>` and measured CLS 0.2524, which is what took Lighthouse Performance to 83
 *  against the landing's 95 on the same host in the same minute. The defect scales with how much
 *  text a page has, so it arrived with the first page that had a lot.
 *
 *  Preloading is chosen over `font-display: optional`, which also removes the shift: optional buys
 *  it by dropping the typography for the whole of a first visit, and the reader is the one who pays.
 *  A preload starts the fetch beside the stylesheet instead of after it, so the face is usually
 *  there for the first paint and there is nothing to swap.
 *
 *  Only the three faces the measurement named are preloaded. Preloading all five would spend
 *  bandwidth ahead of first paint on faces that no page uses above the fold, which is the same
 *  mistake in the other direction. `crossorigin` is not optional: a font preload without it is
 *  fetched in a different mode from the CSS request and the file is downloaded TWICE. */
function fontPreloads(shellHtml) {
  const hrefs = [];
  for (const m of shellHtml.matchAll(/href="(\/assets\/[^"]+\.css)"/g)) {
    const css = readFileSync(join(DIST, m[1]), "utf8");
    for (const f of css.matchAll(/url\((\/assets\/[^)"']+\.woff2)\)/g)) hrefs.push(f[1]);
  }
  const wanted = hrefs.filter((h) =>
    /ibm-plex-sans-latin-400/.test(h) || /ibm-plex-sans-latin-600/.test(h)
    || /ibm-plex-mono-latin-400/.test(h));
  // A BUILD THAT FINDS NO FONTS MUST NOT EMIT A PAGE THAT SILENTLY SHIFTS AGAIN. The filenames are
  // content-hashed and the package could rename a face, so this is exactly the shape that would
  // otherwise degrade to "no preloads, everything still builds, the score quietly returns to 83".
  if (wanted.length !== 3)
    throw new Error(
      `prerender: expected 3 above-the-fold woff2 faces to preload, found ${wanted.length} `
      + `(${wanted.join(", ") || "none"}). The stylesheet's font URLs changed shape.`);
  return wanted.map((h) =>
    `<link rel="preload" as="font" type="font/woff2" href="${h}" crossorigin>`).join("\n    ");
}

const shell = shellRaw.replace("</head>", `  ${fontPreloads(shellRaw)}\n  </head>`);
const { renderRoute, renderStatic, TITLES, PRERENDER_ROUTE } = await import("./dist-ssr/entry-server.js");

/** The same shell with the application's module script removed.
 *
 * A method note is prose. Hydrating it would download the router, the registry loader and the
 * passport loader to take over a document that is already finished, and would then have to be
 * taught every note route to avoid painting "No such page" over one. Stripping the entry here is
 * what keeps the open item in DESIGN.md ("222 KB of JavaScript for five static routes") from
 * growing with every note. The stylesheet stays - the design tokens are not optional - and so does
 * the measurement snippet ratified in D-14, because switching it off on some pages and not others
 * would make the reading say something nobody decided.
 */
const staticShell = shell
  .replace(/<script type="module"[^>]*><\/script>\s*/g, "")
  .replace(/<link rel="modulepreload"[^>]*>\s*/g, "");

const registry = JSON.parse(readFileSync("public/data/registry.json", "utf8"));
const passports = Object.fromEntries(
  readdirSync("public/data/passports")
    .filter((f) => f.endsWith(".json"))
    .map((f) => {
      const d = JSON.parse(readFileSync(join("public/data/passports", f), "utf8"));
      return [f.replace(/\.json$/, ""), d.passport];
    }),
);

// The one collapse of a subject_id into a slug now lives in discovery.mjs (slugOf) - see its own
// header for why a second copy of this regex would be the drift LAW #ONE-PLACE names.
const slug = slugOf;
const esc = (s) => String(s).replace(/[<>&"]/g, (c) => ({ "<": "&lt;", ">": "&gt;", "&": "&amp;", '"': "&quot;" })[c]);

function ldOrganization() {
  return {
    "@context": "https://schema.org", "@type": "Organization",
    name: "Provek", url: SITE + "/",
    description: "Verification of how much of a business runs without a human in the loop, from evidence.",
  };
}

/** The registry's own sentence, in the words the visible page uses.
 *
 * It read "every business that has been measured" while four of eight rows carry no measurement at
 * all - their sources answer no reader without a credential. The visible page had already been
 * corrected; the description, the og tags and this Dataset block had not, so the machine channel
 * went on reporting `unreadable` as `measured` to every crawler that asked. That is invariant 1
 * inverted in the one copy nobody re-reads, and L-2's shape exactly: a rule repealed in one place
 * survives in another. Both channels are now computed here, from the same field the table renders
 * (`projection_absent_reason === "unreadable"`), so the count cannot drift from the rows again.
 *
 * A THIRD COPY OF THE OLD SENTENCE SURVIVES, DELIBERATELY, at `web-1.0/src/pages/Registry.tsx:28`.
 * That tree is the frozen phase-2 rollback point and its own `FROZEN.md` says not to edit it; a
 * baseline that gets corrected is no longer a baseline. It is named here instead, because L-2 is
 * about knowing where every copy is, not about there being one: anybody rolling back to `web-1.0`
 * restores this defect along with the layout, and now finds that out from the file they are
 * rolling forward to.
 */
const unreadable = registry.subjects.filter(
  (s) => s.projection_absent_reason === "unreadable").length;
const REGISTRY_SENTENCE =
  "Every business submitted to the method, what could be established about each, and the evidence "
  + `behind it. ${registry.count} records, of which ${unreadable} could not be measured at all.`;

function ldRegistry() {
  return {
    "@context": "https://schema.org", "@type": "Dataset",
    name: "Provek registry",
    description: REGISTRY_SENTENCE,
    url: SITE + "/registry/",
    dateModified: registry.generated_at,
    creator: { "@type": "Organization", name: "Provek" },
    distribution: [{ "@type": "DataDownload", encodingFormat: "application/json",
                     contentUrl: SITE + "/data/registry.json" }],
  };
}

function ldPassport(p) {
  const ops = p.verified.operations.map((o) => ({
    "@type": "PropertyValue",
    name: o.operation,
    value: o.measured ? o.level : "not_measured",
    description: o.measured
      ? `confidence: ${o.confidence}${o.limiters_applied.length ? "; limiters: " + o.limiters_applied.join(", ") : ""}`
      : `${o.level}: no level was established for this operation`,
  }));
  const projection = {
    "@type": "PropertyValue",
    name: "autonomy_projection",
    value: p.verified.projection === null ? "not_measured" : p.verified.projection,
    description: p.verified.projection === null
      ? `${p.verified.projection_absent_reason}: no projection was established`
      : "Measures autonomy only. Not reliability, decision quality, profitability, or the presence of an accountable party.",
  };
  return {
    "@context": "https://schema.org", "@type": "Report",
    name: `Autonomy passport: ${p.subject_id}`,
    url: `${SITE}/p/${slug(p.subject_id)}/`,
    datePublished: p.issued_at,
    expires: p.valid_until,
    inLanguage: "en",
    publisher: { "@type": "Organization", name: "Provek" },
    author: { "@type": "Organization", name: "Provek" },
    about: { "@type": "SoftwareSourceCode", name: p.subject_id },
    isBasedOn: `${SITE}/data/passports/${slug(p.subject_id)}.json`,
    description:
      `${p.verifier_affiliation === "same_owner"
        ? "AFFILIATED VERIFICATION: the subject and the verifier's owner are the same party. "
        : ""}` +
      `Status ${p.status}. Evidence read through the ${p.access_channel} channel. ` +
      "The score measures autonomy only.",
    additionalProperty: [projection, ...ops],
  };
}

/** Every per-page field in the head, rewritten in ONE place.
 *
 * There were two copies of this list - one in `page()`, one in `staticPage()` - and the head has
 * three channels saying the same thing to three different readers: `description` for search,
 * `og:*` for link previews, `twitter:*` for cards. Keeping them in step by hand is how the registry
 * page came to tell crawlers "every business that has been measured" for as long as it did: the
 * visible prose was corrected, `og:description` was missed, and nothing connected them.
 *
 * `twitter:title` and `twitter:description` were not rewritten AT ALL until now - every one of the
 * fourteen emitted documents carried the landing page's card, so sharing a passport advertised the
 * front page. It was not a false statement, only a wrong one, which is why it survived a review
 * that was hunting for false ones.
 *
 * One list, one loop. A channel added to `index.html` and not to this array is now the only way to
 * get an unrewritten head, instead of one of three ways.
 */
function head(shellHtml, route, title, description) {
  const t = esc(title), d = esc(description), url = SITE + route;
  return [
    [/<title>[^<]*<\/title>/, `<title>${t}</title>`],
    [/(<meta name="description" content=")[^"]*(")/, `$1${d}$2`],
    [/(<link rel="canonical" href=")[^"]*(")/, `$1${url}$2`],
    [/(<meta property="og:url" content=")[^"]*(")/, `$1${url}$2`],
    [/(<meta property="og:title" content=")[^"]*(")/, `$1${t}$2`],
    [/(<meta property="og:description" content=")[^"]*(")/, `$1${d}$2`],
    [/(<meta name="twitter:title" content=")[^"]*(")/, `$1${t}$2`],
    [/(<meta name="twitter:description" content=")[^"]*(")/, `$1${d}$2`],
  ].reduce((acc, [re, to]) => acc.replace(re, to), shellHtml);
}

function page(route, title, description, ld, data) {
  const html = renderRoute(route, registry, data?.passport ?? null,
    data?.templatesIndex ?? null, data?.template ?? null, data?.templateSummaries ?? null,
    data?.buildIndexVideo ?? null);
  let out = head(shell, route, title, description);

  const blocks = [
    ...(Array.isArray(ld) ? ld : [ld]).map((x) => `<script type="application/ld+json">${JSON.stringify(x)}</script>`),
    data?.passport
      ? `<link rel="alternate" type="application/json" href="/data/passports/${slug(data.passport.subject_id)}.json">`
      : data?.template
        ? `<link rel="alternate" type="application/json" href="/data/templates/${data.template.slug}.json">`
        : route === "/registry/"
          ? `<link rel="alternate" type="application/json" href="/data/registry.json">`
          : route === "/build/"
            ? `<link rel="alternate" type="application/json" href="/data/templates.json">`
            : "",
  ].join("\n    ");

  const inline = `<script type="application/json" id="provek-bootstrap">${JSON.stringify({
    registry,
    ...(data?.passport ? { passport: data.passport } : {}),
    ...(data?.templatesIndex ? { templates: data.templatesIndex } : {}),
    ...(data?.template ? { template: data.template } : {}),
    // T-03/D-59: the landing's own projection, never the full Template[] `/build/` inlines above -
    // that array carries seven whole SKILL.md files (285KB on /build/) and the landing's byte
    // budget (T-02 ruling-1) has no room for it.
    ...(data?.templateSummaries ? { templateSummaries: data.templateSummaries } : {}),
    ...(data?.buildIndexVideo !== undefined ? { buildIndexVideo: data.buildIndexVideo } : {}),
  }).replace(/[<>&\u2028\u2029]/g, (c) => "\\u" + c.charCodeAt(0).toString(16).padStart(4, "0"))}</script>`;

  out = out.replace("</head>", `    ${blocks}\n  </head>`);
  out = out.replace('<div id="root"></div>', `<div id="root">${html}</div>\n    ${inline}`);
  return out;
}

/** A page with no application behind it: one document, many JSON-LD blocks, no bootstrap data. */
function staticPage(route, title, description, ld, html) {
  let out = head(staticShell, route, title, description);
  const blocks = (Array.isArray(ld) ? ld : [ld])
    .map((x) => `<script type="application/ld+json">${JSON.stringify(x)}</script>`).join("\n    ");
  out = out.replace("</head>", `    ${blocks}\n  </head>`);
  return out.replace('<div id="root"></div>', `<div id="root">${renderStatic(route, html)}</div>`);
}

function write(route, html) {
  const file = join(DIST, route === "/" ? "index.html" : join(route, "index.html"));
  assertNoComment(html, route);
  mkdirSync(dirname(file), { recursive: true });
  writeFileSync(file, html);
  return route;
}

// Loaded here, ahead of the landing page below, because the landing now renders a projection of
// this same data (T-03/D-59, "What you can build today") - one call to loadTemplates(), read by
// both `/` and `/build/`, never a second load of templates/*.
const templates = loadTemplates();

// T-05 - one short video per /build/ page, sourced from aipush's own map
// (`scripts/fetch_shorts_map.py` writes the committed sibling this reads, never a live network
// call here - `templates/emit.mjs`'s own header explains why a build must not touch the network).
// A page the map has not reached yet, or whose entry failed validation, reads `null` - the honest
// "no video for this page yet" (CLAUDE.md invariant 1), never a guessed id.
const SHORTS_MAP_PATH = "public/data/shorts_map.json";
const VIDEO_ID_RE = /^[A-Za-z0-9_-]{11}$/;

function loadShortsMap() {
  if (!existsSync(SHORTS_MAP_PATH)) return {};
  const doc = JSON.parse(readFileSync(SHORTS_MAP_PATH, "utf8"));
  const raw = doc.measurement?.videos ?? {};
  const map = {};
  for (const [url, v] of Object.entries(raw)) {
    if (!v || typeof v.video_id !== "string" || !VIDEO_ID_RE.test(v.video_id)) continue;
    if (typeof v.title !== "string" || !v.title) continue;
    map[url] = { videoId: v.video_id, title: v.title };
  }
  return map;
}
const shortsMap = loadShortsMap();
const videoFor = (route) => shortsMap[SITE + route] ?? null;

for (const t of templates) t.video = videoFor(`/build/${t.slug}/`);
const buildIndexVideo = videoFor("/build/");

const templateSummaries = templates.map((t) => ({
  slug: t.slug, title: t.title, businessOperation: t.businessOperation,
}));

const written = [];
// One sentence, one place: the meta description and the markdown sibling read the SAME constant,
// so the two renderings of the landing cannot drift into describing different products.
const LANDING_DESCRIPTION = "Per business operation, how much of a company runs without a human in "
  + "the loop - with the evidence behind every number, including what could not be measured.";
written.push(write("/", page("/", TITLES["/"], LANDING_DESCRIPTION, ldOrganization(),
  { templateSummaries })));
writeFileSync(join(DIST, "index.md"),
  buildLandingMarkdown(registry, LANDING_DESCRIPTION, SITE, templateSummaries));
written.push(write("/registry/", page("/registry/", TITLES["/registry/"],
  REGISTRY_SENTENCE,
  ldRegistry())));
// THE MARKDOWN SIBLING (ABI content axis, Fable's ruling 2026-08-31). A rendering of the SAME
// registry.json this HTML page renders, generated by web/markdown.mjs - never hand-written, for
// the reason that file's own header states. web/functions/_middleware.js is what decides which of
// the two a given request receives; this line only makes sure the sibling exists to choose from.
writeFileSync(join(DIST, "registry", "index.md"), buildRegistryMarkdown(registry, SITE));
written.push(write("/method/", page("/method/", TITLES["/method/"],
  "How a level is assigned to an operation, how evidence is classed by forgery cost, and what the score does not measure.",
  ldOrganization())));
written.push(write("/apply/", page("/apply/", TITLES["/apply/"],
  "Request verification. Free at this stage. Public repositories only (the operator's private ones are listed as unreadable).",
  ldOrganization())));
// T-IN-03: the per-request status page. The id lives in the query string, which no static file can
// carry, so the emitted HTML is the shell that looks the request up in the browser.
written.push(write("/apply/status/", page("/apply/status/", TITLES["/apply/status/"],
  "The state of one verification request, read by its id.",
  ldOrganization())));
// T-SG-14: same mechanism as every other static route above (page() + write()), so Body() renders
// the identical component the browser hydrates - no second static renderer for this surface (D-10).
written.push(write("/challenge/", page("/challenge/", TITLES["/challenge/"],
  "Free, public verification for any business whose operations run through agents - the same "
  + "pipeline and method as every other request, not a different offer.",
  ldOrganization())));
// GenLayer Evidence Witness page (T-PW-01). Same mechanism as every static route above. While the live
// mode is off (CHAIN_STATE, witnessChainConfig.js) the emitted HTML holds the explanation and the saved
// records, labelled; in the live mode the chain reads happen in the reader's browser.
written.push(write("/witness/", page("/witness/", TITLES["/witness/"],
  "Saved records of the GenLayer Evidence Witness contract (Bradbury testnet); live reads are off. "
  + "Not Provek's own WitnessRecord pages.",
  ldOrganization())));
// The description is the page's refusal, not its subject. A summary reading "commission work from a
// verified agent" would travel into search results and social cards with the capability intact and
// the refusal left behind on the page - and the summary is what most readers will ever see.
written.push(write("/phase-2/", page("/phase-2/", TITLES["/phase-2/"],
  "Phase two (Provider Catalog) is live. Phase three (funding tasks) is specified and NOT in service: none can be created, no application taken, no date given.",
  ldOrganization())));

// Corrections log (phase-2 plan): both errata this project has ever published, moved here
// byte-for-byte from `/registry/`, which now carries a single compact pointer instead of the
// full text.
written.push(write("/registry/corrections/", page("/registry/corrections/", TITLES["/registry/corrections/"],
  "Both corrections this project has published, in full: the 2026-08-25 evidence-window erratum (with its 2026-09-02 resolution) and the 2026-08-31 L4 rule fix.",
  ldOrganization())));

// BUILD - AI agent templates (ADR-0011, D-57, SPEC 3.7). `loadTemplates()` refuses the build if a
// template fails SCHEMA.md's contract or carries no valid witnessed dry run (LAW-TEMPLATE-WAS-RUN)
// - a page silently missing a template, or one publishing an unrun one, are both worse than a red
// build. Emitted via `page()`, the same dynamic mechanism the registry and passports use, so
// `Body()` renders the identical component the browser hydrates - one component set, not a second
// static renderer for this surface (D-10). `templates` itself is loaded above, ahead of the
// landing page, which now reads a projection of the same call.
const BUILD_INDEX_DESCRIPTION =
  "AI agent templates you build with your own coding agent: pick one, copy one instruction, get "
  + "an agent for a real business operation. Free, no account.";

/** A meta description is a search snippet: the first sentence-sized slice of a longer summary,
 * cut at a word boundary, at most `max` characters (T-0540). The full text stays in the page and
 * in the JSON-LD. */
function fitDescription(text, max = 150) {
  const one = String(text).replace(/\s+/g, " ").trim();
  if (one.length <= max) return one;
  const cut = one.slice(0, max);
  return cut.slice(0, cut.lastIndexOf(" ")).replace(/[\s,;:.\-]+$/, "") + "\u2026";
}

function ldBuildIndex(list) {
  return {
    "@context": "https://schema.org", "@type": "CollectionPage",
    url: SITE + "/build/", name: "AI agent templates",
    description: BUILD_INDEX_DESCRIPTION,
    inLanguage: "en",
    isPartOf: { "@type": "WebPage", url: SITE + "/" },
    publisher: { "@type": "Organization", name: "Provek" },
    hasPart: list.map((t) => ({
      "@type": "SoftwareSourceCode", name: t.title, url: `${SITE}/build/${t.slug}/`,
    })),
  };
}

/** `derivedFrom` (each template's own `metadata.derived_from`) is free text for a human -
 * "<url> (<license>) - <what was adapted>" - not itself a URL, so it cannot be handed to
 * `isBasedOn` as-is: schema.org expects `URL | CreativeWork | Product` there, and a validator
 * reads the whole sentence as a malformed URL. Split off the leading URL and carry the rest as
 * the CreativeWork's own description. */
function isBasedOn(derivedFrom) {
  if (!derivedFrom) return undefined;
  const [, url, rest] = /^(\S+)\s*(.*)$/s.exec(derivedFrom);
  const description = rest.replace(/^-\s*/, "");
  return description ? { "@type": "CreativeWork", url, description } : url;
}

/** TechArticle plus, since every admitted template carries a real three-question FAQ (SPEC 3.7,
 * ruling section 6.3, `templates/faq.json`), a FAQPage block answered in the template's own
 * words - never boilerplate, never present without the matching visible block `BuildTemplate.tsx`
 * renders (the same "no structured data without a real block" rule `web/notes/emit.mjs`'s
 * `noteLd` already holds itself to). */
function ldTemplate(t) {
  const article = {
    "@context": "https://schema.org", "@type": "TechArticle",
    headline: t.title, description: t.description, url: `${SITE}/build/${t.slug}/`,
    datePublished: t.datePublished, dateModified: t.dateModified, inLanguage: "en",
    license: t.license === "Apache-2.0" ? "https://www.apache.org/licenses/LICENSE-2.0" : t.license,
    isBasedOn: isBasedOn(t.derivedFrom),
    about: { "@type": "SoftwareApplication", name: t.title, applicationCategory: "BusinessApplication" },
    publisher: { "@type": "Organization", name: "Provek" },
  };
  const faq = {
    "@context": "https://schema.org", "@type": "FAQPage",
    mainEntity: t.faq.map((f) => ({
      "@type": "Question", name: f.q,
      acceptedAnswer: { "@type": "Answer", text: f.a },
    })),
  };
  return [article, faq];
}

if (templates.length) {
  written.push(write("/build/", page("/build/", TITLES["/build/"], BUILD_INDEX_DESCRIPTION,
    ldBuildIndex(templates), { templatesIndex: templates, buildIndexVideo })));
  mkdirSync(join(DIST, "data"), { recursive: true });
  writeFileSync(join(DIST, "data", "templates.json"), JSON.stringify({ templates, buildIndexVideo }));

  mkdirSync(join(DIST, "data", "templates"), { recursive: true });
  for (const t of templates) {
    const route = `/build/${t.slug}/`;
    written.push(write(route, page(route, `${t.title} - AI agent template - Provek`, fitDescription(t.description),
      ldTemplate(t), { template: t })));
    writeFileSync(join(DIST, "data", "templates", `${t.slug}.json`), JSON.stringify({ template: t }));
    // The raw artefact, byte-identical to the source file, served at its own URL for a coding
    // agent to fetch directly (SPEC 3.7 item 6) and for `test_template_copy_is_the_artefact.py`
    // to compare against the page's own `<pre>` and against `templates/<slug>/SKILL.md`.
    mkdirSync(join(DIST, "build", t.slug), { recursive: true });
    writeFileSync(join(DIST, "build", t.slug, "SKILL.md"), t.raw);
  }
}

// METHOD NOTES. Descriptive notes on the published methodology (SPEC 3.6, D-18) - never teaching,
// which ADR-0009 rules off this surface. `loadNotes()` throws rather than emitting a note whose key
// the keyword base never returned, whose address resolves to nothing, or that is missing from the
// freshness manifest; a build that cannot prove a note's provenance does not produce the note.
const notes = loadNotes();
const noteLastmod = new Map();
if (notes.length) {
  const indexRoute = "/method/notes/";
  written.push(write(indexRoute, staticPage(indexRoute, "Notes on the method - Provek",
    "Descriptive notes on the published methodology: what each term measures, which absences are distinguished, and what the standard underneath does not settle.",
    { "@context": "https://schema.org", "@type": "CollectionPage", url: SITE + indexRoute,
      name: "Notes on the method", inLanguage: "en",
      isPartOf: { "@type": "WebPage", url: SITE + "/method/" },
      publisher: { "@type": "Organization", name: "Provek" } },
    notesIndexArticle(notes))));
  noteLastmod.set(indexRoute,
    notes.map((n) => n.date_modified).sort().at(-1));

  for (const n of notes) {
    const route = `/method/notes/${n.front.slug}/`;
    written.push(write(route, staticPage(route, n.front.title, n.front.description,
      noteLd(n, SITE), noteArticle(n))));
    // lastmod comes from the manifest, which moves only when the body hash moves. Taking it from
    // the build clock would tell every crawler that all three notes changed whenever any file in
    // the repository did - a freshness claim with nothing behind it.
    noteLastmod.set(route, n.date_modified);
  }
}

const withdrawn = withdrawnSlugs(JSON.parse(readFileSync("../data/subjects.json", "utf8")));
for (const row of passportRows(registry, passports, withdrawn)) {
  const s = slug(row.subject_id);
  const p = passports[s];
  const verdict = p.verified.projection === null
    ? `not measured (${p.verified.projection_absent_reason})`
    : `${p.verified.projection} of 100`;
  written.push(write(`/p/${s}/`, page(`/p/${s}/`,
    `${p.subject_id} - Provek`,
    `Autonomy passport for ${p.subject_id}. Projection ${verdict}. Issued ${p.issued_at.slice(0, 10)}, valid until ${p.valid_until.slice(0, 10)}.`,
    ldPassport(p), { passport: p })));
  // Markdown sibling, same reasoning as the registry's above - one passport, two renderings, one
  // input (this passport object), never a hand-maintained third copy.
  writeFileSync(join(DIST, "p", s, "index.md"), buildPassportMarkdown(p, SITE));
}

// Phase 2 - WitnessRecord v0 (spec 4.2-bis point 4, D-50, the D-05 slot). Emitted as STATIC pages
// via `staticPage()` - the same mechanism method notes use - rather than the dynamic client-fetch
// treatment passports get: a WitnessRecord is immutable once published (a check ran against the
// world at one moment), so it never needs a loading/re-fetch state the way a re-measured passport
// does. Zero records is the honest v0 state until the first joint request happens - the loop below
// simply emits nothing, the same way `notes.length` guards the notes index above.
const witnessDir = "public/data/witness";
const witnessRecords = existsSync(witnessDir)
  ? readdirSync(witnessDir)
      .filter((f) => f.endsWith(".json"))
      .map((f) => JSON.parse(readFileSync(join(witnessDir, f), "utf8")).witness)
  : [];

function ldWitness(w) {
  return {
    "@context": "https://schema.org", "@type": "Claim",
    url: `${SITE}/w/${w.witness_id}/`,
    datePublished: w.checked_at,
    claimReviewed: `${w.criterion.type} for ${w.subject_id}`,
    author: { "@type": "Organization", name: "Provek" },
    itemReviewed: { "@type": "SoftwareSourceCode", name: w.subject_id },
  };
}

/** No React component behind this one - the record is seven flat fields, and a hand-built table
 * is smaller than adding a client route, an SSR data prop and a loading state for a document that
 * never changes after it is published (see the module comment above). */
function witnessArticle(w) {
  const passportSlug = slug(w.subject_id);
  const subjectCell = passports[passportSlug]
    ? `<a href="/p/${passportSlug}/">${esc(w.subject_id)}</a>` : esc(w.subject_id);
  const criterionRows = Object.entries(w.criterion)
    .filter(([k]) => k !== "type")
    .map(([k, v]) => `<tr><td>${esc(k)}</td><td><code>${esc(String(v))}</code></td></tr>`)
    .join("\n        ");
  const color = w.result === "PASS" ? "var(--color-pass)" : "var(--color-warn)";
  return `
    <h1>Witness record</h1>
    <p>A machine-checkable acceptance criterion (<code>${esc(w.criterion.type)}</code>), run once
    by joint request of a customer and the subject named below &mdash; never on Provek's own
    initiative. Free in this phase, stated explicitly:
    <code>witnessed_fee_paid: ${w.witnessed_fee_paid}</code>.</p>
    <table>
      <tbody>
        <tr><td>Subject</td><td>${subjectCell}</td></tr>
        <tr><td>Result</td><td><strong style="color:${color}">${esc(w.result)}</strong></td></tr>
        <tr><td>Checked at</td><td>${esc(w.checked_at)}</td></tr>
        <tr><td>Evidence digest</td><td><code>${esc(w.evidence_digest)}</code></td></tr>
        ${criterionRows}
      </tbody>
    </table>
    <p><a href="/data/witness/${w.witness_id}.json">Machine record (JSON)</a></p>
  `;
}

for (const w of witnessRecords) {
  const route = `/w/${w.witness_id}/`;
  written.push(write(route, staticPage(route, `Witness record ${w.witness_id} - Provek`,
    `${w.criterion.type} for ${w.subject_id}: ${w.result}, checked ${w.checked_at.slice(0, 10)}.`,
    ldWitness(w), witnessArticle(w))));
}

// A REAL 404. Its presence switches off Cloudflare Pages' SPA fallback, which until now answered
// 200 with the app shell for every nonexistent path - including /sitemap.xml. A positive answer
// where the truthful answer is absence is this product's own thesis inverted.
// AND IT DECLARES NO ADDRESS OF ITS OWN. `page()` writes a canonical link and an og:url from the
// route it is given, which for this document is the placeholder `/__not_found__/` - a URL that does
// not exist and that no reader asked for. A 404 that names a canonical is telling every crawler
// that the thing it failed to find lives somewhere specific; the honest header for a document that
// stands in for any missing address is no address at all. Stripped rather than parameterised,
// because this is the only page in the site with no URL of its own.
const notFound = page(PRERENDER_ROUTE, "No such page - Provek",
  "Nothing is served at this address.", ldOrganization())
  .replace(/\s*<link rel="canonical"[^>]*>/, "")
  .replace(/\s*<meta property="og:url"[^>]*>/, "")
  .replace("</head>", '<meta name="robots" content="noindex">\n</head>');
assertNoComment(notFound, "404.html");
writeFileSync(join(DIST, "404.html"), notFound);

// LASTMOD IS EMITTED ONLY WHERE A DATE WAS ACTUALLY MEASURED. AN UNMEASURED ONE IS OMITTED.
//
// Every route used to take `registry.generated_at` as its fallback, so regenerating `registry.json`
// told every crawler that `/method/`, `/apply/` and `/phase-2/` had changed - pages whose prose the
// build had not touched. That is "a rebuild manufactures freshness", which is the exact thing
// LAW-NOTES-FRESHNESS forbids, running on all thirteen shipped routes while the law itself governed
// zero notes. A law that binds only where there is nothing to check is L-6 one level up.
//
// Three routes have a real date and keep it; the rest have none and say nothing, because `<lastmod>`
// is optional in the sitemap protocol and an absent field is honest where an invented one is not.
// This is invariant 1 in a machine channel: not_measured is a state of its own, and the way to
// write it here is to leave it out rather than to default it to the build clock.
const lastmodFor = (route) => {
  const note = noteLastmod.get(route);
  if (note) return note;                                   // manifest: moves with the body hash
  if (route.startsWith("/p/")) {                           // the passport was issued on a date
    return passports[route.slice(3).replace(/\/(brief)?$/, "")]?.issued_at?.slice(0, 10) ?? null;
  }
  // A WitnessRecord never changes after it is checked, so its own `checked_at` IS its lastmod -
  // never the build clock, which would tell every crawler the record changed on every rebuild.
  if (route.startsWith("/w/")) {
    const w = witnessRecords.find((r) => `/w/${r.witness_id}/` === route);
    return w?.checked_at?.slice(0, 10) ?? null;
  }
  // The registry page IS a rendering of `registry.json` - its content moves when it does, so its
  // generation stamp is a measurement of it and not a guess.
  if (route === "/registry/") return registry.generated_at.slice(0, 10);
  // The landing page (T-03/D-59) is now a rendering of BOTH `registry.json` and the templates -
  // its own "What you can build today" section moves when either does, so its lastmod is the
  // later of the two, never just the registry's stamp alone.
  if (route === "/") {
    const registryDate = registry.generated_at.slice(0, 10);
    const templatesDate = templates.length ? templates.map((t) => t.dateModified).sort().at(-1) : null;
    return templatesDate && templatesDate > registryDate ? templatesDate : registryDate;
  }
  // Templates: pinned by `templates/manifest.json`'s body-hash-checked date_modified, the same
  // discipline the notes manifest holds itself to - never the build clock.
  if (route === "/build/") {
    return templates.length ? templates.map((t) => t.dateModified).sort().at(-1) : null;
  }
  if (route.startsWith("/build/")) {
    const t = templates.find((x) => `/build/${x.slug}/` === route);
    return t?.dateModified ?? null;
  }
  return null;                                             // prose we did not date: say nothing
};

// `/p/<slug>/brief` is a served page (a function, not a prerendered file), so it is listed beside
// the written routes; its lastmod is the passport's issued_at, as for the passport page. The badge
// SVGs are NOT here: a sitemap lists pages and an SVG is not a page (llms.txt lists them).
const briefRoutes = written.filter((r) => /^\/p\/[^/]+\/$/.test(r)).map((r) => `${r}brief`);
const urls = [...written, ...briefRoutes].map((route) => {
  const lastmod = lastmodFor(route);
  const stamp = lastmod ? `\n    <lastmod>${lastmod}</lastmod>` : "";
  return `  <url>\n    <loc>${SITE}${route}</loc>${stamp}\n  </url>`;
}).join("\n");
writeFileSync(join(DIST, "sitemap.xml"),
  `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls}\n</urlset>\n`);

// ROBOTS.TXT IS `public/robots.txt` PLUS THE SITEMAP LINE, and it used to be neither.
//
// This call rewrote the file with a hardcoded copy of its own, running AFTER `vite build` had
// already copied `public/robots.txt` into DIST. So the file in the repository was not the file the
// site served, and editing the source changed nothing a reader receives - measured 2026-08-31,
// when a `Content-Signal` directive added to `public/robots.txt` was silently overwritten here.
// Two spellings of one file with no gate between them: the source lost, quietly, every build.
//
// The Sitemap line stays generated because it is the only part that depends on SITE, which the
// build knows and a static file cannot. Everything else now has exactly one home. If the source
// file is missing this THROWS rather than falling back to a copy: a fallback would restore the
// very defect - a second spelling that wins whenever the first is unavailable.
const robotsSource = readFileSync("public/robots.txt", "utf8").trimEnd();  // same relative form as registry.json above
writeFileSync(join(DIST, "robots.txt"), `${robotsSource}\n\nSitemap: ${SITE}/sitemap.xml\n`);


// PAGES FEED AND ARTICLE-ONLY MARKDOWN (T-WB-06, CCH-MEDIUM-01). The notes and the build guides
// get a purpose-built `index.md` (title and body, no chrome) BEFORE the sweep below, so the sweep's
// "wx" write leaves them alone; `_middleware.js` serves it for `Accept: text/markdown`. The feed is
// written to DIST (public/ was already copied by vite before this script runs).
{
  const { feed, markdown } = buildPagesArtefacts();
  for (const [route, md] of Object.entries(markdown)) {
    writeFileSync(join(DIST, route.slice(1), "index.md"), md);
  }
  mkdirSync(join(DIST, "feed"), { recursive: true });
  writeFileSync(join(DIST, "feed", "pages.json"), JSON.stringify(feed, null, 2) + "\n");
  console.log(`pages feed: ${feed.length} entries, ${feed.filter((r) => r.medium_eligible).length} medium_eligible`);
}

// EVERY PAGE ROUTE ANSWERS MARKDOWN, INCLUDING THE ONES NOBODY WROTE A BUILDER FOR.
//
// `_middleware.js` negotiates by SHAPE and needs no route list; the gap was always here, on the
// producing side, where only the registry and the passports had a builder. Measured 2026-09-01:
// eleven of nineteen routes had a sibling, and the eight without included `/` — the first address
// any scanner tries, which is why a site that DOES support markdown was scored as one that does
// not.
//
// This sweep runs LAST and touches only what is missing, so the two hand-written builders keep
// their richer renderings (they say things a conversion cannot — the reason behind every absence)
// and everything else is DERIVED from the page it serves. A route added tomorrow gets its markdown
// without anyone remembering, and the two renderings cannot drift because one is computed from the
// other.
//
// THE GATE IS THE POINT, not the convenience: after the sweep, a page route with no sibling is a
// build failure. Without it this file would be one more thing to remember, and the defect it fixes
// was born exactly there.
function derivedMarkdownSweep() {
  const pages = [];
  const walk = (dir) => {
    for (const e of readdirSync(dir, { withFileTypes: true })) {
      const full = join(dir, e.name);
      if (e.isDirectory()) walk(full);
      else if (e.name === "index.html") pages.push(dir);
    }
  };
  walk(DIST);

  const derived = [];
  for (const dir of pages) {
    const md = join(dir, "index.md");
    const html = readFileSync(join(dir, "index.html"), "utf8");
    const route = "/" + (dir === DIST ? "" : `${dir.slice(DIST.length + 1)}/`);
    const title = (html.match(/<title>([\s\S]*?)<\/title>/i) || [, route])[1]
      .replace(/\s*[-–—]\s*Provek\s*$/, "").trim();
    const description = (html.match(/<meta name="description" content="([^"]*)"/i) || [, ""])[1];
    // "wx" makes the check and the write ONE atomic filesystem call. A separate `existsSync(md)`
    // before this write leaves a window between the check and the write for another process (or
    // another route sharing this directory) to create the sibling first — CodeQL's file-system
    // race — and whichever write lands second would silently overwrite a purpose-built sibling,
    // the exact outcome "a purpose-built sibling always wins" promises against. EEXIST means the
    // race was already decided in the sibling's favour, so it is swallowed, not surfaced.
    try {
      writeFileSync(md, pageMarkdown(html, { title, description, site: SITE, route }), { flag: "wx" });
      derived.push(route);
    } catch (err) {
      if (err.code !== "EEXIST") throw err;
    }
  }

  const missing = pages
    .filter((dir) => !existsSync(join(dir, "index.md")))
    .map((dir) => "/" + (dir === DIST ? "" : `${dir.slice(DIST.length + 1)}/`));
  if (missing.length) {
    throw new Error(
      `markdown sibling missing for ${missing.length} page route(s): ${missing.join(", ")} — every `
      + "page route answers Accept: text/markdown, and a route that cannot is the defect this "
      + "sweep exists to make impossible");
  }
  return derived;
}

const derivedMd = derivedMarkdownSweep();
console.log(`markdown siblings: ${derivedMd.length} derived, all page routes covered`);
for (const r of derivedMd) console.log("    md", r);

console.log(`prerendered ${written.length} routes + 404 + sitemap`);
for (const r of written) console.log("   ", r);
