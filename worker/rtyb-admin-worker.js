/**
 * Cloudflare Worker behind RTYB's Admin page (Matchups Tool + Results
 * Tool). Same shape as thebettorline's "Pull now" worker: the GitHub token
 * and the admin password both live as Worker secrets (`wrangler secret
 * put`, never in this file, never shipped to the browser) -- the static
 * admin page never sees either one, it only knows the password long enough
 * to send it in a header.
 *
 * Unlike the "Pull now" worker (which just fires a repository_dispatch and
 * lets a workflow do the real work), this one commits directly to small
 * JSON data files in the repo via GitHub's Contents API -- Save writes a
 * draft, Publish writes the file scripts/build_site.py actually merges
 * into the live site. Both are ordinary git commits on `main`, so your
 * existing refresh.yml push-trigger (once `data_admin/**` is added to its
 * paths list -- see the README note) picks them up and rebuilds within a
 * minute or two, same as any other change to template.html/scripts.
 *
 * Deploy:
 *   cd worker
 *   npm install -g wrangler      # if you don't have it
 *   wrangler secret put GITHUB_TOKEN      # fine-grained PAT scoped to this repo: "Contents: write" and "Actions: write"
 *   wrangler secret put ADMIN_SECRET      # the password the admin page prompts for
 *   wrangler secret put ANTHROPIC_API_KEY # only needed for the "Parse Odds Data with AI" field -- console.anthropic.com
 *   wrangler deploy
 * Then put the deployed URL into admin/index.html's WORKER_URL constant.
 *
 * Timer: a Cron Trigger (wrangler.toml [triggers], or the dashboard's
 * Settings > Triggers) calls scheduled() every 10 minutes, which starts
 * refresh.yml. GitHub's own schedule is best-effort and under load skips
 * runs for hours (Nov 6-7, 2026: nothing between 10pm and 5am ET, so
 * Friday's results waited until morning); its cron stays on as a backup.
 *
 * Endpoints (all POST, all require header "X-Admin-Secret"):
 *   /matchups/save     body: {date, matchups: [{away,home,mlAway,mlHome,totalOver,totalUnder,bttsYes,bttsNo}, ...]}
 *   /matchups/publish   same body -- also writes data_admin/odds_overrides.json
 *   /matchups/parse      body: {date, text, games: [{away,home,awayName,homeName}, ...]} -- asks an LLM to pull
 *                         the six fields per matchup out of free-form pasted text; does NOT write anything,
 *                         just returns {ok, matchups} for the page to drop into the form
 *   /results/save       body: {date, results: [{away,home,awayScore,homeScore}, ...]}
 *   /results/publish    same body -- also writes data_admin/results_overrides.json
 *   /odds/parse         body: {sport, segment, mode, text, games: [{away, home, date, awayName, homeName}]} --
 *                         AI fills one segment's table for the other sports; writes nothing
 *   /content/list       body: {} -- every draft (content/drafts/) and column (content/columns/) with its text,
 *                         plus the last 3 days' published previews (live: true) so they stay editable
 *   /content/save       body: {path, text} -- saves an edited draft, column or published preview in place
 *   /content/publish    body: {path, text} -- writes it to content/published/ and removes the draft
 *   /content/redraft    body: {sport, date} -- starts draft.yml (Redraft / Draft now): drafts that
 *                         sport's Preview for that date and replaces the unpublished draft; a
 *                         published preview is refused (unpublish it first)
 *   /odds/save          body: {sport, rows: [{date, away, home, segment, ats, ml, total}], removes: [{date, away, home}]}
 *                         -- odds for the other sports (not NHL), one file per sport at
 *                         data_admin/odds/{sport}.json, stored per game + segment + market
 *                         (MLB: segment "1i" carries nrfi_yrfi {yrfi, nrfi}; "f5" a 0.5 run line)
 *   /settings/save      body: {bttsSourceBook} -- data_admin/settings.json: the sportsbook the
 *                         NHL BTTS prices are copied from ("consensus" = no book), which
 *                         labels the BTTS column on the NHL Odds page
 *   /site/get           body: {} -- content/site_settings.json (menus, sports, switches)
 *   /site/save          body: the whole settings object -- checked (validateSite), then
 *                         written to content/site_settings.json; the next refresh rebuilds
 *   /goalies/save       body: {games: {id: {away: {id, name}, home: {id, name}}}} -- the NHL starters Chris
 *                         picked (the admin's Goalies tab), written to data_admin/goalies.json
 *   /edge/get           body: {} -- RTYB Edge: tonight's NHL system spots (premium repo edge/nhl.json)
 *   /second/get         body: {sport} -- 2nd Half Spots (premium repo second_half/{sport}.json)
 *   /backup/run         body: {run?} -- Supabase backups: the saved days, or back up now (run: true)
 *   /halftime/get       body: {day?} -- Halftime Plays: the day's PLAY / PASS calls, graded results, the rules
 *   /parlaystory/legs   body: {} -- today's parlay legs with their numbers (premium repo parlays/legs.json)
 *   /parlaystory/get    body: {day} -- content/parlay-stories/{day}.json (null if none)
 *   /parlaystory/save   body: {story} -- checked (psClean), written; live/down starts a refresh
 *   /books/save         body: {books: [{id, name, group, show, best, link (affiliate URL or "")}]} in column order --
 *                         checked (validateBooks; offshore never links), written to
 *                         data_admin/books.json (the admin's Books tab); the next refresh rebuilds
 *   /definitions/save   body: {entries: {id: {name, category, sports, short, long, status, show_last}}}
 *                        -- merges into content/definitions.json (the admin's Definitions tab)
 *   /rtyb101/get        body: {} -- content/rtyb101.json (RTYB 101, the how-to pill's words; the How to use tab)
 *   /rtyb101/save       body: {key, page: {show, new, title, steps: [{title, text, sports}], tips: [{text, sports}]}, publish, on_index: [keys]}
 *                        -- saves that page's draft; publish: true also copies it to `live`, the copy the site shows
 *   /definitions/draft  body: {items: [{id, name, category, sports, calc, short}]} (up to 25) -- asks Claude
 *                        for a short (max 200 characters) and long definition each; writes nothing
 *
 *   /members/list       body: {} -- every account in Supabase's profiles table (plan, billing, name,
 *                        state, dates) plus last sign-in from Supabase Auth and last active (the latest device
 *                        check-in); read-only (the Members tab)
 *   /members/set        body: {id, status: free|premium|comp} -- sets the member's plan by hand (Comp =
 *                        Premium at no charge); never touches Stripe
 *   /members/delete     body: {id, email, cancel_stripe} -- deletes the account for good (Supabase Auth user,
 *                        profile, devices). email must match the account's (typed in admin to confirm). A
 *                        member with a live Stripe subscription needs cancel_stripe: true, which cancels it
 *                        now with no refund; the Stripe customer and invoices are kept (Dec 4)
 *
 * Members' account page (Dec 4; the member's Supabase access token as "Authorization: Bearer", no admin secret):
 *   /account/summary   plan, price, renewal date, cancel-at-period-end and card, live from Stripe
 *   /account/portal     body: {flow: manage|cancel|switch, return_url} -- a Stripe portal link for that member
 *   /account/device     body: {device, fresh, label} -- the 2-device limit (see deviceCheckIn)
 *   /news/join         body: {from: signup|card, page} -- adds the member's email to the Running Tab (Beehiiv,
 *                        BEEHIIV_API_KEY); only for members who said yes (scripts/news_client.js)
 *
 * Stripe (Dec 3; no admin secret -- Stripe signs the request instead):
 *   POST /stripe/webhook  Stripe's events for the Premium Payment Links. Checks the Stripe-Signature
 *                        header with the STRIPE_WEBHOOK_SECRET secret, then updates the member's row in
 *                        Supabase's profiles table (SUPABASE_SECRET_KEY): checkout.session.completed makes
 *                        it premium (the member is client_reference_id, set by /pricing/, or the email);
 *                        customer.subscription.updated / .deleted keep the plan in step with the subscription.
 */

const REPO_OWNER = "runtoyourbets"; // GitHub org that owns the repo (moved from captbosh-glitch 2026-11)
const REPO_NAME = "rtyb-betting-site";
const BRANCH = "main";

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*", // tighten to your site's origin once it has a custom domain, if you want
  "Access-Control-Allow-Headers": "Content-Type, X-Admin-Secret, Authorization",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};

function json(body, status) {
  return new Response(JSON.stringify(body), {
    status: status || 200,
    headers: { "Content-Type": "application/json", ...CORS_HEADERS },
  });
}

// --- base64 helpers (Workers don't have Node's Buffer) ---
function b64encode(str) {
  return btoa(unescape(encodeURIComponent(str)));
}
function b64decode(str) {
  return decodeURIComponent(escape(atob(str)));
}

async function ghRequest(env, path, options) {
  return fetch(`https://api.github.com/repos/${REPO_OWNER}/${REPO_NAME}/${path}`, {
    ...options,
    headers: {
      "Authorization": `Bearer ${env.GITHUB_TOKEN}`,
      "Accept": "application/vnd.github+json",
      "User-Agent": "rtyb-admin-worker",
      "X-GitHub-Api-Version": "2022-11-28",
      ...(options && options.headers),
    },
  });
}

// Read-modify-write a JSON file in the repo. `mutate(current)` gets the
// file's current parsed content (or {} if the file doesn't exist yet) and
// must return the new content to write. Returns {ok, status, detail}.
async function commitJsonFile(env, filePath, message, mutate) {
  const getResp = await ghRequest(env, `contents/${filePath}?ref=${BRANCH}`, { method: "GET" });

  let sha = undefined;
  let current = {};
  if (getResp.status === 200) {
    const info = await getResp.json();
    sha = info.sha;
    try {
      current = JSON.parse(b64decode(info.content.replace(/\n/g, "")));
    } catch {
      current = {};
    }
  } else if (getResp.status !== 404) {
    const text = await getResp.text();
    return { ok: false, status: getResp.status, detail: `GET ${filePath}: ${text.slice(0, 300)}` };
  }

  const updated = mutate(current);
  const putResp = await ghRequest(env, `contents/${filePath}`, {
    method: "PUT",
    body: JSON.stringify({
      message,
      content: b64encode(JSON.stringify(updated, null, 0)),
      branch: BRANCH,
      ...(sha ? { sha } : {}),
    }),
  });

  if (putResp.status === 200 || putResp.status === 201) {
    return { ok: true };
  }
  const text = await putResp.text();
  return { ok: false, status: putResp.status, detail: `PUT ${filePath}: ${text.slice(0, 300)}` };
}

// --- Preview: drafts and columns (Markdown) ---------------------------------
// Drafts are written by scripts/daily_content.py into content/drafts/;
// columns are hand-written into content/columns/. Publishing moves a file
// to content/published/, which the next refresh turns into its page.
const CONTENT_PATH = /^content\/(drafts|columns)\/[a-z0-9][a-z0-9-]*\.md$/;
// a published preview (editable after it goes live): content/published/{sport}-preview-{date}.md
const LIVE_PATH = /^content\/published\/[a-z0-9]+-preview-(\d{4}-\d{2}-\d{2})\.md$/;
const LIVE_DAYS = 3;

async function getFile(env, filePath) {
  const resp = await ghRequest(env, `contents/${filePath}?ref=${BRANCH}`, { method: "GET" });
  if (resp.status !== 200) return { ok: false, status: resp.status, detail: `GET ${filePath}: ${(await resp.text()).slice(0, 300)}` };
  const info = await resp.json();
  return { ok: true, sha: info.sha, text: b64decode(info.content.replace(/\n/g, "")) };
}

async function putText(env, filePath, message, text) {
  const cur = await getFile(env, filePath);
  const resp = await ghRequest(env, `contents/${filePath}`, {
    method: "PUT",
    body: JSON.stringify({ message, content: b64encode(text), branch: BRANCH, ...(cur.ok ? { sha: cur.sha } : {}) }),
  });
  if (resp.status === 200 || resp.status === 201) return { ok: true };
  return { ok: false, status: resp.status, detail: `PUT ${filePath}: ${(await resp.text()).slice(0, 300)}` };
}

async function deleteFile(env, filePath, message) {
  const cur = await getFile(env, filePath);
  if (!cur.ok) return cur.status === 404 ? { ok: true } : cur;
  const resp = await ghRequest(env, `contents/${filePath}`, {
    method: "DELETE",
    body: JSON.stringify({ message, sha: cur.sha, branch: BRANCH }),
  });
  if (resp.status === 200) return { ok: true };
  return { ok: false, status: resp.status, detail: `DELETE ${filePath}: ${(await resp.text()).slice(0, 300)}` };
}

// content/site_settings.json (admin's Site settings tab; scripts/sports.py reads it)
const SITE_SETTINGS = "content/site_settings.json";

// --- Definitions (content/definitions.json, scripts/definitions.py) ---------
const DEFINITIONS = "content/definitions.json";
const DEF_ID = /^(label|trend|team|split|edge|term|feature):[A-Za-z0-9_-]{1,60}$/;
const DEF_CATS = ["labels", "league", "team", "splits", "edges", "terms", "features"];
const DEF_STATUS = ["needs", "draft", "live"];
const DEF_SHORT_MAX = 200;

function validateDefinitions(body) {
  const entries = body && body.entries;
  if (!entries || typeof entries !== "object" || Array.isArray(entries)) return "entries must be an object";
  const ids = Object.keys(entries);
  if (!ids.length || ids.length > 400) return "send 1 to 400 entries";
  for (const id of ids) {
    const e = entries[id];
    if (!DEF_ID.test(id)) return `bad id: ${id}`;
    if (!e || typeof e.name !== "string" || !e.name.trim() || e.name.length > 120) return `${id}: name is required (120 characters max)`;
    if (!DEF_CATS.includes(e.category)) return `${id}: unknown category`;
    if (!DEF_STATUS.includes(e.status)) return `${id}: status must be needs, draft or live`;
    if (typeof (e.short || "") !== "string" || (e.short || "").length > DEF_SHORT_MAX) return `${id}: the short definition is ${DEF_SHORT_MAX} characters max`;
    if (typeof (e.long || "") !== "string" || (e.long || "").length > 2000) return `${id}: the long definition is 2000 characters max`;
    if (e.status === "live" && !(e.short || "").trim()) return `${id}: a Live entry needs a short definition`;
    if (!Array.isArray(e.sports || []) || (e.sports || []).some((x) => !/^[a-z]{2,6}$/.test(x))) return `${id}: bad sports list`;
  }
  return null;
}

const RTYB101 = "content/rtyb101.json";
const R101_PAGES = ["hub", "odds", "matchups", "picks", "trends", "streaks", "due", "stats", "splits", "days", "combos", "teams", "team", "matchup", "conferences", "futures", "parlays", "linemoves", "power", "letitride", "suddendeath", "betsize", "parlaycalc", "roundrobin"];
const R101_INDEX = ["picks", "trends", "streaks", "matchups", "odds", "stats"];   // all-sports index pages (Chris, Dec 11)
const R101_SPORTS = ["nba", "nhl", "nfl", "ncaab", "ncaaf", "mlb", "wnba", "ncaabase"];

// RTYB 101 (Chris, Dec 10): one page's how-to, cut to the limits scripts/rtyb101.py uses
function cleanR101(p) {
  const txt = (x, n) => String(x == null ? "" : x).replace(/[\u2012-\u2015-]/g, "-").trim().slice(0, n);
  if (!p || typeof p !== "object") return null;
  const steps = (Array.isArray(p.steps) ? p.steps : []).slice(0, 6)
    .map((x) => ({ title: txt(x && x.title, 80), text: txt(x && x.text, 240), sports: (Array.isArray(x && x.sports) ? x.sports : []).filter((k) => R101_SPORTS.includes(k)) })).filter((x) => x.title || x.text);
  const tips = (Array.isArray(p.tips) ? p.tips : []).slice(0, 4)
    .map((x) => ({ text: txt(x && x.text, 240), sports: (Array.isArray(x && x.sports) ? x.sports : []).filter((k) => R101_SPORTS.includes(k)) }))
    .filter((x) => x.text);
  return { show: p.show !== false, new: p.new !== false, title: txt(p.title, 80), steps, tips };
}

async function saveRtyb101(env, body) {
  if (!body || !R101_PAGES.includes(body.key)) return { ok: false, status: 400, detail: "unknown page" };
  const page = cleanR101(body.page);
  if (!page) return { ok: false, status: 400, detail: "page is missing" };
  const cur = await getFile(env, RTYB101);
  let doc = { pages: {} };
  if (cur.ok) { try { doc = JSON.parse(cur.text); } catch { return { ok: false, status: 500, detail: "rtyb101.json isn't valid JSON" }; } }
  doc.pages = doc.pages || {};
  const prev = doc.pages[body.key] || {};
  const next = { label: prev.label || body.key, ...page, live: prev.live || null };
  next.saved = new Date().toISOString().slice(0, 16) + "Z";
  if (body.publish) { next.live = { ...page }; next.published = next.saved; }
  doc.pages[body.key] = next;
  // on_index (Chris, Dec 11): which all-sports index pages carry the pill; sent with every save, saved at once
  if (Array.isArray(body.on_index)) doc.on_index = body.on_index.filter((k) => R101_INDEX.includes(k));
  return putText(env, RTYB101, `RTYB 101: ${body.key} ${body.publish ? "published" : "draft"} (admin)`, JSON.stringify(doc, null, 1) + "\n");
}

async function saveDefinitions(env, body) {
  const cur = await getFile(env, DEFINITIONS);
  let doc = { config: {}, entries: {} };
  if (cur.ok) { try { doc = JSON.parse(cur.text); } catch { return { ok: false, status: 500, detail: "definitions.json isn't valid JSON" }; } }
  doc.entries = doc.entries || {};
  const today = new Date().toLocaleDateString("en-CA", { timeZone: "America/New_York" });
  const keep = ["name", "category", "sports", "short", "long", "status", "show_last", "group", "where"];
  for (const [id, e] of Object.entries(body.entries)) {
    const next = { ...(doc.entries[id] || {}) };
    for (const k of keep) if (e[k] !== undefined) next[k] = e[k];
    if (next.category !== "league") delete next.show_last;
    next.edited = today;
    doc.entries[id] = next;
  }
  doc.entries = Object.fromEntries(Object.entries(doc.entries).sort(([a], [b]) => (a < b ? -1 : 1)));
  const ids = Object.keys(body.entries);
  return putText(env, DEFINITIONS, `Definitions: ${ids.length === 1 ? ids[0] : ids.length + " entries"} (admin)`, JSON.stringify(doc, null, 1) + "\n");
}

async function draftDefinitions(env, body) {
  const items = (body && body.items) || [];
  if (!Array.isArray(items) || !items.length || items.length > 25) return { ok: false, status: 400, detail: "send 1 to 25 items" };
  const list = items.map((x) => ({ id: String(x.id || ""), name: String(x.name || "").slice(0, 120), category: String(x.category || ""),
    sports: (x.sports || []).slice(0, 7), how_calculated: String(x.calc || "").slice(0, 600), current: String(x.short || "").slice(0, 300) }));
  if (list.some((x) => !DEF_ID.test(x.id))) return { ok: false, status: 400, detail: "bad id" };
  // the writing guide's voice (the same guide Preview's drafts follow)
  const guide = await getFile(env, "content/preview_writing_guide.md");
  const voice = guide.ok ? `\n\nWrite in the voice of RTYB's writing guide:\n<guide>\n${guide.text.slice(0, 8000)}\n</guide>` : "";
  const prompt = `You write the short definitions shown in the "i" boxes on RTYB, a sports betting stats site about the opening segment of games (NHL 1st period, NBA/WNBA/college basketball 1st quarter and 1st half, NFL/college football 1st quarter and 1st half, MLB 1st inning and first five innings).

For each item below, write:
- "short": one to three plain sentences, at most ${DEF_SHORT_MAX} characters, saying what the term, trend, label or split means for a bettor. Use {segment} where the opening segment's name belongs (the site fills in "1st period", "1st half"...) and {sport} for the league's name, only when needed. No hype, no advice, no emoji, no "this trend".
- "long": two to four sentences with more detail (how it's counted, an example). Optional: "" when the short one says it all.

Base the wording on how_calculated and keep any current text's meaning.${voice}

Answer with JSON only: {"drafts": {"<id>": {"short": "...", "long": "..."}}}

Items:
${JSON.stringify(list, null, 1)}`;
  const res = await askClaude(env, prompt);
  if (!res.ok) return res;
  const drafts = (res.parsed && res.parsed.drafts) || {};
  const out = {};
  for (const x of list) {
    const d = drafts[x.id];
    if (!d || typeof d.short !== "string") continue;
    out[x.id] = { short: d.short.trim().slice(0, DEF_SHORT_MAX), long: typeof d.long === "string" ? d.long.trim().slice(0, 2000) : "" };
  }
  return { ok: true, drafts: out };
}
const SITE_KEYS = {
  main_menu: ["sports", "matchups", "odds", "trends", "streaks", "stats", "picks"],
  sports: ["nhl", "nba", "wnba", "mlb", "ncaab", "nfl", "ncaaf"],
  sport_pages: ["picks", "games", "odds", "trends", "streaks", "stats", "teams"],
  bottom_bar: ["matchups", "odds", "trends", "streaks", "stats", "picks"],
};
// the settings object, cleaned, or a string saying what's wrong
const BOOK_GROUPS = ["Sportsbook", "Offshore", "Exchange"];
// The Goalies tab (Chris, Dec 11): {games: {nhl game id: {away: {id, name}, home: {id, name}}}}, a side
// only when Chris picked its starter; the build marks those "confirmed" (nhl_sport.expected_goalies)
function validateGoalies(b) {
  const games = b && b.games;
  if (!games || typeof games !== "object" || Array.isArray(games)) return "games must be an object";
  const ids = Object.keys(games);
  if (ids.length > 40) return "40 games at most";
  const out = {};
  for (const id of ids) {
    if (!/^\d{6,12}$/.test(id)) return `bad game id: ${id.slice(0, 20)}`;
    const g = games[id] || {}, row = {};
    for (const side of ["away", "home"]) {
      const x = g[side];
      if (!x) continue;
      const pid = Number(x.id), name = typeof x.name === "string" ? x.name.trim().replace(/[\u2012-\u2015]/g, "-") : "";
      if (!Number.isInteger(pid) || pid <= 0) return `game ${id}: bad ${side} goalie id`;
      if (!name || name.length > 40) return `game ${id}: the ${side} goalie's name must be 1-40 characters`;
      row[side] = { id: pid, name };
    }
    if (Object.keys(row).length) out[id] = row;
  }
  return { games: out };
}

function validateBooks(b) {
  const list = b && b.books;
  if (!Array.isArray(list) || !list.length || list.length > 200) return "books must be a list of 1-200 rows";
  const seen = new Set(), out = [];
  for (const r of list) {
    if (!r || typeof r !== "object") return "each book must be an object";
    const id = String(r.id == null ? "" : r.id);
    if (!/^[a-z0-9_]{1,24}$/.test(id)) return `bad book id: ${id.slice(0, 30)}`;
    if (seen.has(id)) return `book ${id} is listed twice`;
    seen.add(id);
    const name = typeof r.name === "string" ? r.name.trim().replace(/[\u2012-\u2015-]/g, "-") : "";
    if (!name || name.length > 30) return `book ${id}: the name must be 1-30 characters`;
    if (!BOOK_GROUPS.includes(r.group)) return `book ${id}: the group must be ${BOOK_GROUPS.join(", ")}`;
    for (const k of ["show", "best"]) if (typeof r[k] !== "boolean") return `book ${id}: ${k} must be true or false`;
    // link: the affiliate URL (empty: the book's Gambly link, if any); offshore books never link
    const link = typeof r.link === "string" ? r.link.trim() : "";
    if (link && (!/^https:\/\/[^\s]+$/.test(link) || link.length > 500)) return `book ${id}: the link must be an https:// URL (500 characters max)`;
    out.push({ id, name, group: r.group, show: r.show, best: r.best, link: r.group === "Offshore" ? "" : link });
  }
  return { books: out };
}

function validateSite(b) {
  if (!b || typeof b !== "object") return "settings must be an object";
  const out = {};
  for (const [list, keys] of Object.entries(SITE_KEYS)) {
    const items = b[list];
    if (!Array.isArray(items) || !items.length) return `${list} must be a list`;
    const seen = new Set();
    out[list] = [];
    for (const x of items) {
      if (!x || !keys.includes(x.key) || seen.has(x.key)) return `${list}: unknown or repeated item ${x && x.key}`;
      seen.add(x.key);
      const label = String(x.label || "").trim();
      if (!label || label.length > 30) return `${list}: ${x.key} needs a label (30 characters max)`;
      const item = { key: x.key, label };
      if (list === "sports") {
        if (!["on", "off", "in_season"].includes(x.status)) return `sports: ${x.key} status must be on, off or in_season`;
        item.status = x.status;
      }
      if (list === "bottom_bar") {   // each tab on or off (scripts/sports.py BOTTOM_BAR)
        if (x.on !== undefined && typeof x.on !== "boolean") return `bottom_bar: ${x.key} on must be true or false`;
        item.on = x.on !== false;
      }
      out[list].push(item);
    }
  }
  const bbOn = out.bottom_bar.filter((x) => x.on).length;
  if (bbOn < 2 || bbOn > 6) return "bottom_bar needs 2 to 6 tabs switched on";
  const sw = b.switches || {};
  const preview = typeof sw.PREVIEW_LIVE === "boolean" ? sw.PREVIEW_LIVE : sw.ON_TAP_LIVE;   // ON_TAP_LIVE: the old name
  if (typeof preview !== "boolean" || typeof sw.PICKS_LIVE !== "boolean") return "switches: PREVIEW_LIVE and PICKS_LIVE must be true or false";
  if (!["home-only", "everywhere"].includes(sw.FOOTER)) return "switches: FOOTER must be home-only or everywhere";
  if (sw.ADS_ON !== undefined && typeof sw.ADS_ON !== "boolean") return "switches: ADS_ON must be true or false";
  out.switches = { PREVIEW_LIVE: preview, PICKS_LIVE: sw.PICKS_LIVE, FOOTER: sw.FOOTER, ADS_ON: sw.ADS_ON === true };
  // Preview drafting: the earliest draft time (ET), the weekly sports' day,
  // and each sport's mode (weekly only where the schedule has weeks)
  const dr = b.drafts || {};
  const time = dr.DRAFT_TIME_ET || "08:00";
  if (!/^([01]\d|2[0-3]):[0-5]\d$/.test(time)) return "drafts: DRAFT_TIME_ET must be HH:MM (24-hour, ET)";
  const day = dr.WEEKLY_DRAFT_DAY || "Tuesday";
  if (!DAYS.includes(day)) return "drafts: WEEKLY_DRAFT_DAY must be a day of the week";
  const mode = {};
  for (const k of SITE_KEYS.sports) {
    const m = (dr.PREVIEW_MODE || {})[k] || (WEEKLY_SPORTS.includes(k) ? "weekly" : "daily");
    if (!["daily", "weekly"].includes(m) || (m === "weekly" && !WEEKLY_SPORTS.includes(k))) return `drafts: ${k} can't be ${m}`;
    mode[k] = m;
  }
  out.drafts = { DRAFT_TIME_ET: time, WEEKLY_DRAFT_DAY: day, PREVIEW_MODE: mode };
  // Seasons (scripts/seasons.py): each sport's OPENING_DAY ("" or a date) and
  // up to two MILESTONES {label, date} for the hubs' off-season countdown
  const se = b.seasons || {};
  out.seasons = {};
  for (const k of SITE_KEYS.sports) {
    const x = se[k] || {};
    const opening = String(x.OPENING_DAY || "");
    if (opening && !ISO_DAY.test(opening)) return `seasons: ${k} OPENING_DAY must be YYYY-MM-DD`;
    const ms = Array.isArray(x.MILESTONES) ? x.MILESTONES : [];
    if (ms.length > 2) return `seasons: ${k} takes two milestones at most`;
    const clean = [];
    for (const m of ms) {
      const label = String((m && m.label) || "").trim(), date = String((m && m.date) || "");
      if (!label || label.length > 40 || !ISO_DAY.test(date)) return `seasons: ${k} milestones need a label (40 characters max) and a YYYY-MM-DD date`;
      clean.push({ label, date });
    }
    out.seasons[k] = { OPENING_DAY: opening, MILESTONES: clean };
  }
  return out;
}
const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
const DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"];
const WEEKLY_SPORTS = ["nfl", "ncaaf"];   // weekly needs the schedule's weeks (ESPN)

// Redraft / Draft now: start draft.yml for one sport and date (it replaces
// the unpublished draft). A published preview is refused: unpublish first.
const DRAFT_WORKFLOW = "draft.yml";
async function startDraft(env, body) {
  const sport = body && body.sport, day = body && body.date;
  if (![...SITE_KEYS.sports, "all"].includes(sport) || !/^\d{4}-\d{2}-\d{2}$/.test(day || "")) {
    return { ok: false, status: 400, detail: "sport and date (YYYY-MM-DD) required" };
  }
  const pub = await ghRequest(env, `contents/content/published/${sport}-preview-${day}.md?ref=${BRANCH}`, { method: "GET" });
  if (pub.status === 200) return { ok: false, status: 409, detail: "This preview is published. Unpublish it before redrafting." };
  const r = await ghRequest(env, `actions/workflows/${DRAFT_WORKFLOW}/dispatches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: BRANCH, inputs: { sport, date: day } }),
  });
  if (r.status !== 204) return { ok: false, status: r.status, detail: `Couldn't start the draft: ${(await r.text()).slice(0, 300)}` };
  return { ok: true };
}

// Every draft and column, with its text: {ok, files: [{path, text}]}
async function listContent(env) {
  const files = [];
  for (const dir of ["content/drafts", "content/columns"]) {
    const resp = await ghRequest(env, `contents/${dir}?ref=${BRANCH}`, { method: "GET" });
    if (resp.status === 404) continue;
    if (resp.status !== 200) return { ok: false, status: resp.status, detail: `GET ${dir}: ${(await resp.text()).slice(0, 300)}` };
    for (const f of await resp.json()) {
      if (f.type !== "file" || !CONTENT_PATH.test(f.path)) continue;
      const got = await getFile(env, f.path);
      if (got.ok) files.push({ path: f.path, text: got.text });
    }
  }
  const resp = await ghRequest(env, `contents/content/published?ref=${BRANCH}`, { method: "GET" });
  if (resp.status === 200) {
    const since = new Date(Date.now() - LIVE_DAYS * 86400000).toISOString().slice(0, 10);
    for (const f of await resp.json()) {
      const m = f.type === "file" && LIVE_PATH.exec(f.path);
      if (!m || m[1] < since) continue;
      const got = await getFile(env, f.path);
      if (got.ok) files.push({ path: f.path, text: got.text, live: true });
    }
  }
  return { ok: true, files };
}

function validateContent(body, live) {
  const ok = body && typeof body.path === "string" && (CONTENT_PATH.test(body.path) || (live && LIVE_PATH.test(body.path)));
  if (!ok) return live ? "path must be a .md file in content/drafts/, content/columns/ or a published preview" : "path must be a .md file in content/drafts/ or content/columns/";
  if (typeof body.text !== "string" || !body.text.trim() || body.text.length > 50000) return "text must be 1-50,000 characters";
  return null;
}

// Publish: write the (edited) text to content/published/ and remove the
// draft (and the fact packet beside it). Columns publish as column-{name}.md.
async function publishContent(env, body) {
  const name = body.path.split("/").pop();
  const isColumn = body.path.startsWith("content/columns/");
  const target = `content/published/${isColumn && !name.startsWith("column-") ? "column-" + name : name}`;
  // the real publish time, for the page's "Published 8:59 PM ET" (front matter)
  const stamp = `published: ${new Date().toISOString().slice(0, 19)}Z`;
  const text = body.text.startsWith("---\n") && !/^published:/m.test(body.text.split("\n---")[0])
    ? body.text.replace("---\n", `---\n${stamp}\n`) : body.text;
  const put = await putText(env, target, `Publish ${name} (admin)`, text);
  if (!put.ok) return put;
  const del = await deleteFile(env, body.path, `Remove ${name} after publishing (admin)`);
  if (!del.ok) return del;
  if (!isColumn) await deleteFile(env, body.path.replace(/\.md$/, ".packet.json"), `Remove ${name}'s packet after publishing (admin)`);
  return { ok: true };
}

// --- Best Bets (Chris, Dec 13; scripts/best_bets.py): content/best-bets/{id}.json, one per game;
// images at assets/best-bets/{id}/{400,800,1200}.webp + 1200.jpg, made in the admin from CD's upload.
const BB_DIR = "content/best-bets";
const BB_ID = /^(nhl|nba|wnba|mlb|ncaab|ncaaf|ncaabase|nfl)-(\d{4}-\d{2}-\d{2})-[a-z0-9-]{1,100}$/;
const BB_SETTINGS = "content/best_bets_settings.json";
const BB_IMG = ["400.webp", "800.webp", "1200.webp", "1200.jpg"];
const BB_MK = ["ats", "ml", "total", "tt", "btts", "ml3"];   // Chris, Dec 14: every market
const BB_SIDES = ["away", "home", "over", "under", "yes", "no", "draw"];
const BB_SIDE_OF = { ats: ["away", "home"], ml: ["away", "home"], total: ["over", "under"], tt: ["away", "home"], btts: ["yes", "no"], ml3: ["away", "draw", "home"] };

async function putBase64(env, filePath, message, b64) {
  const cur = await getFile(env, filePath);
  const resp = await ghRequest(env, `contents/${filePath}`, {
    method: "PUT",
    body: JSON.stringify({ message, content: b64, branch: BRANCH, ...(cur.ok ? { sha: cur.sha } : {}) }),
  });
  if (resp.status === 200 || resp.status === 201) return { ok: true };
  return { ok: false, status: resp.status, detail: `PUT ${filePath}: ${(await resp.text()).slice(0, 300)}` };
}

// --- Betting Recaps (Chris, Dec 21; scripts/recaps.py): content/recaps/{sport}/{season}/week-{n}.json ---------
const RC_DIR = "content/recaps";
const RC_SPORTS = ["nba", "nhl", "nfl", "college-basketball", "college-football", "mlb", "college-baseball", "wnba"];
const RC_IMG = ["400.webp", "800.webp", "1200.webp", "1200.jpg"];
const RC_KINDS = ["early-season", "midseason", "all-star-break", "stretch-run", "playoffs", "bowls", "march-madness", "season-review"];
// week-{n} or a season recap's kind (Chris, Dec 21)
const rcKey = (sp, season, week, kind) => {
  if (!RC_SPORTS.includes(sp) || !/^20\d\d$/.test(String(season))) return null;
  if (kind) return RC_KINDS.includes(kind) ? `${sp}/${season}/${kind}` : null;
  return /^[1-9]\d?$/.test(String(week)) ? `${sp}/${season}/week-${week}` : null;
};

async function rcDir(env, path) {
  const r = await ghRequest(env, `contents/${path}?ref=${BRANCH}`, { method: "GET" });
  if (r.status === 404) return [];
  if (r.status !== 200) throw new Error(`GET ${path}: ${r.status}`);
  return r.json();
}

// every recap (newest seasons first; up to 40 files, the free plan's fetch limit): {ok, recaps: [...]}
async function rcList(env) {
  const out = [];
  let left = 40;
  try {
    for (const sp of await rcDir(env, RC_DIR)) {
      if (sp.type !== "dir" || !RC_SPORTS.includes(sp.name)) continue;
      const seasons = (await rcDir(env, sp.path)).filter((x) => x.type === "dir").sort((a, b) => b.name.localeCompare(a.name));
      for (const se of seasons) {
        const files = (await rcDir(env, se.path)).filter((x) => /^week-\d+\.json$/.test(x.name) || RC_KINDS.includes(x.name.replace(/\.json$/, "")));
        for (const f of files) {
          if (--left < 0) break;
          const got = await getFile(env, f.path);
          if (got.ok) { try { const d = JSON.parse(got.text); d._slug = sp.name; d._sha = got.sha; const k = f.name.replace(/\.json$/, ""); if (RC_KINDS.includes(k)) { d.kind = k; d.week = null; } out.push(d); } catch { /* skipped */ } }
        }
      }
    }
  } catch (e) { return { ok: false, status: 502, detail: e.message }; }
  return { ok: true, recaps: out };
}

function rcClean(d) {
  if (!d || typeof d !== "object") return "recap required";
  if (!rcKey(d._slug, d.season, d.week, d.kind)) return "sport, season and week (or a season recap type) required";
  if (!["draft", "live", "down"].includes(d.status)) return "status must be draft, live or down";
  const str = (k, max) => (typeof (d[k] ?? "") === "string" && String(d[k] ?? "").length <= max);
  if (!str("headline", 200) || !str("dek", 400) || !str("body", 40000) || !str("label", 40)) return "text too long";
  if (!["cd", "dj", "tom", "staff"].includes(d.author || "staff")) return "author must be cd, dj, tom or staff";
  if (d.end != null && !ISO_DAY.test(String(d.end))) return "the week's last day must be a date";
  if (d.status === "live" && (!String(d.headline || "").trim() || !String(d.body || "").trim() || !d.end)) return "a headline, the text and the week's last day are needed to publish";
  return null;
}

async function rcSave(env, body) {
  const d = body && body.recap;
  const err = rcClean(d);
  if (err) return { ok: false, status: 400, detail: err };
  const key = rcKey(d._slug, d.season, d.week, d.kind);
  // Dec 21: admin had an older copy open and its save wiped a newer one; a save that started from an older version is refused.
  const cur = await getFile(env, `${RC_DIR}/${key}.json`);
  if (d._sha && cur.ok && cur.sha !== d._sha) return { ok: false, status: 409, detail: "This recap changed since you opened it. Reload the Recaps tab (your text is not saved; copy it first if you need it)." };
  const now = new Date().toISOString().slice(0, 19) + "Z";
  const out = { ...d, season: Number(d.season), updated: now };
  if (d.kind) delete out.week; else out.week = Number(d.week);
  delete out._slug; delete out.kind; delete out._sha;
  if (out.status === "live" && !out.published) out.published = now;
  const put = await putText(env, `${RC_DIR}/${key}.json`, `Recaps: ${out.status} ${key} (admin)`, JSON.stringify(out, null, 1) + "\n");
  if (put.ok && out.status !== "draft") await startRefresh(env, true).catch((e) => console.log(`recap refresh: ${e.message}`));
  const after = put.ok ? await getFile(env, `${RC_DIR}/${key}.json`) : null;
  return put.ok ? { ok: true, recap: { ...out, _sha: after && after.ok ? after.sha : undefined, _slug: d._slug, kind: d.kind || undefined, week: d.kind ? null : out.week } } : put;
}

async function rcImage(env, body) {
  const key = rcKey(body && body.sport, body && body.season, body && body.week, body && body.kind);
  if (!key) return { ok: false, status: 400, detail: "sport, season and week required" };
  const files = body.files || {};
  for (const name of RC_IMG) {
    const b64 = files[name];
    if (typeof b64 !== "string" || !b64 || b64.length > 1400000) return { ok: false, status: 400, detail: `${name} missing or too big` };
  }
  for (const name of RC_IMG) {
    const r = await putBase64(env, `assets/recaps/${key}/${name}`, `Recap image ${key}/${name} (admin)`, files[name]);
    if (!r.ok) return r;
  }
  return { ok: true, v: Date.now().toString(36) };
}

// --- Delete (Chris, Dec 27: "I need to be able to delete old ones we didn't publish"): drafts only, never anything that was
// published (those have Take down). One commit however many go, so a clear-out starts one build, not 30; git keeps the history.
const DEL_MAX = 25;   // a request: each draft is read first, and the free plan allows 50 fetches

async function deletePaths(env, paths, message) {
  let detail = "";
  for (let go = 0; go < 3; go++) {   // the refresh may push in between: start again from the new head
    const ref = await ghRequest(env, `git/ref/heads/${BRANCH}`, { method: "GET" });
    if (ref.status !== 200) return { ok: false, status: ref.status, detail: `GET ref: ${(await ref.text()).slice(0, 300)}` };
    const head = (await ref.json()).object.sha;
    const com = await ghRequest(env, `git/commits/${head}`, { method: "GET" });
    if (com.status !== 200) return { ok: false, status: com.status, detail: `GET commit: ${(await com.text()).slice(0, 300)}` };
    const tree = await ghRequest(env, "git/trees", { method: "POST", body: JSON.stringify({
      base_tree: (await com.json()).tree.sha, tree: paths.map((path) => ({ path, mode: "100644", type: "blob", sha: null })) }) });
    if (tree.status !== 201) return { ok: false, status: tree.status, detail: `POST tree: ${(await tree.text()).slice(0, 300)}` };
    const made = await ghRequest(env, "git/commits", { method: "POST", body: JSON.stringify({ message, tree: (await tree.json()).sha, parents: [head] }) });
    if (made.status !== 201) return { ok: false, status: made.status, detail: `POST commit: ${(await made.text()).slice(0, 300)}` };
    const put = await ghRequest(env, `git/refs/heads/${BRANCH}`, { method: "PATCH", body: JSON.stringify({ sha: (await made.json()).sha, force: false }) });
    if (put.status === 200) return { ok: true };
    detail = (await put.text()).slice(0, 300);
    if (put.status !== 422 && put.status !== 409) return { ok: false, status: put.status, detail: `PATCH ref: ${detail}` };
  }
  return { ok: false, status: 409, detail: `The site was updating. Try again in a minute. ${detail}` };
}

// the photos saved under a draft's folder: [paths]
async function imagesOf(env, dir, names) {
  const r = await ghRequest(env, `contents/${dir}?ref=${BRANCH}`, { method: "GET" });
  if (r.status !== 200) return [];
  return (await r.json()).filter((f) => f.type === "file" && names.includes(f.name)).map((f) => f.path);
}

const neverUp = (d) => d && d.status === "draft" && !d.published;

async function bbDelete(env, body) {
  const ids = [...new Set((body && Array.isArray(body.ids) ? body.ids : []).map(String))];
  if (!ids.length || ids.length > DEL_MAX || ids.some((id) => !BB_ID.test(id))) return { ok: false, status: 400, detail: `1 to ${DEL_MAX} drafts` };
  const dirs = await ghRequest(env, `contents/assets/best-bets?ref=${BRANCH}`, { method: "GET" });
  const withPhoto = dirs.status === 200 ? (await dirs.json()).filter((f) => f.type === "dir").map((f) => f.name) : [];
  const paths = [], gone = [], kept = [];
  let photos = 6;   // folders read for photos; past that the pictures stay (nothing links them)
  for (const id of ids) {
    const got = await getFile(env, `${BB_DIR}/${id}.json`);
    if (!got.ok) { if (got.status === 404) { gone.push(id); continue; } return got; }
    let a = null;
    try { a = JSON.parse(got.text); } catch { /* unreadable: kept */ }
    if (!neverUp(a)) { kept.push(id); continue; }
    paths.push(`${BB_DIR}/${id}.json`); gone.push(id);
    if (withPhoto.includes(id) && photos-- > 0) paths.push(...await imagesOf(env, `assets/best-bets/${id}`, BB_IMG));
  }
  if (kept.length && ids.length === 1) return { ok: false, status: 400, detail: "Only a draft that was never published can be deleted. A live one has Take down." };
  if (paths.length) {
    const r = await deletePaths(env, paths, `Best Bets: delete ${gone.length === 1 ? gone[0] : gone.length + " drafts"} (admin)`);
    if (!r.ok) return r;
  }
  return { ok: true, gone, kept };
}

async function rcDelete(env, body) {
  const key = rcKey(body && body.sport, body && body.season, body && body.week, body && body.kind);
  if (!key) return { ok: false, status: 400, detail: "sport, season and week (or a season recap type) required" };
  const got = await getFile(env, `${RC_DIR}/${key}.json`);
  if (got.status === 404) return { ok: true };
  if (!got.ok) return got;
  let d = null;
  try { d = JSON.parse(got.text); } catch { /* unreadable: kept */ }
  if (!neverUp(d)) return { ok: false, status: 400, detail: "Only a draft that was never published can be deleted. A live one has Take down." };
  return deletePaths(env, [`${RC_DIR}/${key}.json`, ...await imagesOf(env, `assets/recaps/${key}`, RC_IMG)], `Recaps: delete ${key} (admin)`);
}

// every article from 10 days ago on: {ok, articles: [...], ids: [every article's id, so admin drops deleted ones the last build still lists]}
async function bbList(env) {
  const resp = await ghRequest(env, `contents/${BB_DIR}?ref=${BRANCH}`, { method: "GET" });
  if (resp.status === 404) return { ok: true, articles: [], ids: [] };
  if (resp.status !== 200) return { ok: false, status: resp.status, detail: `GET ${BB_DIR}: ${(await resp.text()).slice(0, 300)}` };
  // Yesterday on (Chris, Dec 19: 54 files in 10 days broke the free plan's 50 fetches per request, so the list failed).
  // Older articles come from the build's bestbets.json, which admin merges first.
  const since = new Date(Date.now() - 1 * 86400000).toISOString().slice(0, 10);
  const out = [], files = await resp.json(), ids = files.filter((f) => f.type === "file" && f.name.endsWith(".json")).map((f) => f.name.slice(0, -5));
  let left = 45;
  for (const f of files) {
    const id = f.type === "file" && f.name.endsWith(".json") ? f.name.slice(0, -5) : "";
    const m = BB_ID.exec(id);
    if (!m || m[2] < since) continue;
    if (--left < 0) break;
    const got = await getFile(env, f.path);
    if (got.ok) { try { out.push(JSON.parse(got.text)); } catch { /* a broken file is skipped */ } }
  }
  return { ok: true, articles: out, ids };
}

function bbClean(a) {
  if (!a || typeof a !== "object") return "article required";
  if (!BB_ID.test(String(a.id || ""))) return "bad id";
  if (!String(a.id).startsWith(String(a.sport) + "-")) return "id and sport disagree";
  if (!["draft", "live", "down"].includes(a.status)) return "status must be draft, live or down";
  const str = (k, max) => (typeof (a[k] ?? "") === "string" && String(a[k] ?? "").length <= max);
  if (!str("headline", 200) || !str("dek", 400) || !str("take", 8000) || !str("angle", 12000)) return "text too long";
  if (!Array.isArray(a.summary || []) || (a.summary || []).length > 4 || (a.summary || []).some((x) => typeof x !== "string" || x.length > 300)) return "Quick Summary: up to 4 lines";
  if (!Array.isArray(a.bets || []) || (a.bets || []).length > 3) return "up to 3 bets";
  for (const b of a.bets || []) {
    if (!b || typeof b.seg !== "string" || !/^[a-z0-9]{1,6}$/.test(b.seg)) return "a bet needs a segment";
    if (!BB_MK.includes(b.mk) || !BB_SIDES.includes(b.side)) return "a bet needs a market and side";
    if (!BB_SIDE_OF[b.mk].includes(b.side)) return "side doesn't fit the market";
    if (b.mk === "tt" && !["over", "under"].includes(b.ou)) return "a team total needs Over or Under";
    if (!["ml", "btts", "ml3"].includes(b.mk) && typeof b.line !== "number") return "a spread or total needs its line";
    if (b.price != null && (typeof b.price !== "number" || Math.abs(b.price) < 100 || Math.abs(b.price) > 5000)) return "bad price";
    if (typeof b.u !== "number" || b.u <= 0 || b.u > 10) return "units 0.5 to 10";
  }
  if (a.status === "live" && !(a.bets || []).length) return "add at least one bet before publishing";
  if (a.show != null && a.show !== "kickoff" && a.show !== "none" && isNaN(Date.parse(a.show))) return "bad show time";
  if (a.go_live != null && isNaN(Date.parse(a.go_live))) return "bad go-live time";
  return null;
}

async function bbSave(env, body) {
  const a = body && body.article;
  const err = bbClean(a);
  if (err) return { ok: false, status: 400, detail: err };
  if (a.status === "live") {
    const st = await getFile(env, BB_SETTINGS);
    let take = true;
    try { if (st.ok) take = JSON.parse(st.text).take_required !== false; } catch { /* default */ }
    if (take && !String(a.take || "").trim()) return { ok: false, status: 400, detail: "Beyond the Numbers is required to publish" };
  }
  const now = new Date().toISOString().slice(0, 19) + "Z";
  a.updated = now;
  if (a.status === "live" && !a.published) a.published = a.go_live || now;
  const put = await putText(env, `${BB_DIR}/${a.id}.json`, `Best Bets: ${a.status} ${a.id} (admin)`, JSON.stringify(a, null, 1) + "\n");
  if (put.ok && a.status !== "draft") await startRefresh(env, true).catch((e) => console.log(`bb refresh: ${e.message}`));
  return put.ok ? { ok: true, article: a } : put;
}

async function bbImage(env, body) {
  const id = String(body && body.id || "");
  if (!BB_ID.test(id)) return { ok: false, status: 400, detail: "bad id" };
  const files = body.files || {};
  for (const name of BB_IMG) {
    const b64 = files[name];
    if (typeof b64 !== "string" || !b64 || b64.length > 1400000) return { ok: false, status: 400, detail: `${name} missing or too big` };
  }
  for (const name of BB_IMG) {
    const r = await putBase64(env, `assets/best-bets/${id}/${name}`, `Best Bets image ${id}/${name} (admin)`, files[name]);
    if (!r.ok) return r;
  }
  return { ok: true, v: Date.now().toString(36) };
}

async function bbDraft(env, body) {
  const sport = String(body && body.sport || ""), game = String(body && body.game || ""), day = String(body && body.date || "");
  if (!/^(nhl|nba|wnba|mlb|ncaab|ncaaf|ncaabase|nfl)$/.test(sport) || !/^[0-9A-Za-z_-]{1,40}$/.test(game) || !ISO_DAY.test(day)) {
    return { ok: false, status: 400, detail: "sport, game and date required" };
  }
  const r = await ghRequest(env, `actions/workflows/${DRAFT_WORKFLOW}/dispatches`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: BRANCH, inputs: { sport, date: day, game } }),
  });
  if (r.status !== 204) return { ok: false, status: r.status, detail: `Couldn't start the draft: ${(await r.text()).slice(0, 300)}` };
  return { ok: true };
}

// --- Run It Back (Chris, Dec 15; scripts/run_it_back.py): content/run-it-back/{night}.json, drafted by the
// refresh, approved here. Only the words, the sports shown and the status change; the facts stay as drafted.
const RIB_DIR = "content/run-it-back";
const RIB_STATUS = ["draft", "live", "skip", "redraft"];

async function ribList(env) {
  const resp = await ghRequest(env, `contents/${RIB_DIR}?ref=${BRANCH}`, { method: "GET" });
  if (resp.status === 404) return { ok: true, nights: [] };
  if (resp.status !== 200) return { ok: false, status: resp.status, detail: `GET ${RIB_DIR}: ${(await resp.text()).slice(0, 300)}` };
  const files = (await resp.json()).filter((f) => f.type === "file" && ISO_DAY.test(f.name.replace(/\.json$/, ""))).sort((x, y) => (x.name < y.name ? 1 : -1)).slice(0, 10);
  const out = [];
  for (const f of files) {
    const got = await getFile(env, f.path);
    if (got.ok) { try { out.push(JSON.parse(got.text)); } catch { /* skip a broken file */ } }
  }
  return { ok: true, nights: out };
}

async function ribSave(env, body) {
  const n = body && body.night;
  if (!n || !ISO_DAY.test(String(n.night || ""))) return { ok: false, status: 400, detail: "night required" };
  if (!RIB_STATUS.includes(n.status)) return { ok: false, status: 400, detail: "status must be draft, live, skip or redraft" };
  const str = (x, max) => typeof (x ?? "") === "string" && String(x ?? "").length <= max;
  if (!str(n.headline, 200) || !str(n.dek, 400)) return { ok: false, status: 400, detail: "headline or summary too long" };
  if (n.status === "live" && !String(n.headline || "").trim()) return { ok: false, status: 400, detail: "a headline is required to publish" };
  const path = `${RIB_DIR}/${n.night}.json`;
  const cur = await getFile(env, path);
  if (!cur.ok) return { ok: false, status: 404, detail: "no draft for that night" };
  let doc;
  try { doc = JSON.parse(cur.text); } catch { return { ok: false, status: 500, detail: "the saved draft is broken" }; }
  const sportsIn = n.sports && typeof n.sports === "object" ? n.sports : {};
  for (const k of Object.keys(doc.sports || {})) {
    const x = sportsIn[k];
    if (!x) continue;
    if (!Array.isArray(x.lines || []) || (x.lines || []).length > 3 || (x.lines || []).some((l) => typeof l !== "string" || l.length > 1500)) {
      return { ok: false, status: 400, detail: `${k}: up to 3 paragraphs` };
    }
    doc.sports[k] = { on: x.on !== false, lines: (x.lines || []).map((l) => l.trim()).filter(Boolean) };
  }
  doc.headline = String(n.headline || "").trim();
  doc.dek = String(n.dek || "").trim();
  doc.status = n.status;
  const now = new Date().toISOString().slice(0, 16) + "Z";
  doc.updated = now;
  if (n.status === "live" && !doc.published) doc.published = now;
  const put = await putText(env, path, `Run It Back: ${n.status} ${n.night} (admin)`, JSON.stringify(doc, null, 1) + "\n");
  if (put.ok && n.status === "live") await startRefresh(env, true).catch((e) => console.log(`rib refresh: ${e.message}`));
  return put.ok ? { ok: true, night: doc } : put;
}

// --- Parlay Story (Chris, Dec 18; scripts/parlay_hub.py story): content/parlay-stories/{day}.json, written in admin's
// Parlay Story tab. Up to 5 legs from today's picks (premium/parlays/legs.json in the private repo), each with the pick's
// numbers and Chris's take. Shown on /parlays/ until the first leg starts; no archive.
const PS_DIR = "content/parlay-stories";
const PS_KINDS = ["anchor", "trifecta", "tenx", "wheel", "script"];
function psClean(a) {
  if (!a || typeof a !== "object") return "story required";
  if (!ISO_DAY.test(String(a.day || ""))) return "day required";
  if (!["draft", "live", "down"].includes(a.status)) return "status must be draft, live or down";
  const str = (x, max) => typeof (x ?? "") === "string" && String(x ?? "").length <= max;
  if (!str(a.headline, 200) || !str(a.dek, 400) || !str(a.body, 6000)) return "text too long";
  if (a.kind != null && a.kind !== "" && !PS_KINDS.includes(a.kind)) return "unknown parlay type";
  if (a.author != null && !["cd", "dj", "tom", "staff", "CD", "Donovan James", "Tom Andersen", "RTYB Betting Staff"].includes(a.author)) return "unknown author";
  const legs = a.legs || [];
  if (!Array.isArray(legs) || legs.length > 5) return "up to 5 legs";
  for (const l of legs) {
    if (!l || typeof l.id !== "string" || l.id.length > 80 || !str(l.label, 120)) return "a leg needs its pick";
    if (!str(l.take, 3000)) return "a leg's take is too long";
    if (l.price != null && (typeof l.price !== "number" || Math.abs(l.price) < 100 || Math.abs(l.price) > 100000)) return "bad leg price";
    if (!Array.isArray(l.says || []) || (l.says || []).length > 4 || (l.says || []).some((x) => typeof x !== "string" || x.length > 400)) return "bad numbers";
  }
  if (a.status === "live" && (!String(a.headline || "").trim() || legs.length < 2)) return "a headline and 2+ legs to publish";
  return null;
}
async function psSave(env, body) {
  const a = body && body.story;
  const err = psClean(a);
  if (err) return { ok: false, status: 400, detail: err };
  const now = new Date().toISOString().slice(0, 16) + "Z";
  a.updated = now;
  if (a.status === "live" && !a.published) a.published = now;
  const put = await putText(env, `${PS_DIR}/${a.day}.json`, `Parlay Story: ${a.status} ${a.day} (admin)`, JSON.stringify(a, null, 1) + "\n");
  if (put.ok && a.status !== "draft") await startRefresh(env, true).catch((e) => console.log(`ps refresh: ${e.message}`));
  return put.ok ? { ok: true, story: a } : put;
}

function bbSettings(body) {
  const cap = Number(body && body.cap), days = Number(body && body.draft_days);
  if (!(cap >= 1 && cap <= 12) || !(days >= 0 && days <= 7)) return "cap 1-12, draft days 0-7";
  const t = String(body.draft_time || "08:00");
  if (!/^\d{2}:\d{2}$/.test(t)) return "draft time HH:MM";
  return { cap, take_required: body.take_required !== false, draft_days: days, draft_time: t };
}

function matchupKey(date, away, home) {
  return `${date}|${away}|${home}`;
}

function validateMatchups(body) {
  if (!body || typeof body.date !== "string" || !Array.isArray(body.matchups)) return "expected {date, matchups: []}";
  for (const m of body.matchups) {
    if (!m || typeof m.away !== "string" || typeof m.home !== "string") return "each matchup needs away/home codes";
  }
  return null;
}

function validateResults(body) {
  if (!body || typeof body.date !== "string" || !Array.isArray(body.results)) return "expected {date, results: []}";
  for (const r of body.results) {
    if (!r || typeof r.away !== "string" || typeof r.home !== "string") return "each result needs away/home codes";
  }
  return null;
}

// Save: stash this day's edited field values as a draft, keyed by matchup,
// so reloading the admin page (or coming back tomorrow) shows what was
// last typed in, even before Publish.
async function saveMatchupsDraft(env, body) {
  return commitJsonFile(env, "data_admin/matchups_draft.json", `Admin: save matchups draft ${body.date}`, (current) => {
    const dayMap = {};
    body.matchups.forEach((m) => {
      dayMap[`${m.away}|${m.home}`] = {
        mlHome: m.mlHome ?? null, mlAway: m.mlAway ?? null,
        totalOver: m.totalOver ?? null, totalUnder: m.totalUnder ?? null,
        bttsYes: m.bttsYes ?? null, bttsNo: m.bttsNo ?? null,
      };
    });
    return { ...current, [body.date]: dayMap };
  });
}

// Publish: same draft write, PLUS pushing the odds live via
// data_admin/odds_overrides.json, in the exact shape build_site.py already
// expects from an odds source (ml / totals / btts_yes / btts_no) -- it
// applies this one AFTER the normal fetched-odds merge, so a published
// admin value always wins.
async function publishMatchups(env, body) {
  const draftResult = await saveMatchupsDraft(env, body);
  if (!draftResult.ok) return draftResult;

  return commitJsonFile(env, "data_admin/odds_overrides.json", `Admin: publish matchups ${body.date}`, (current) => {
    const next = { ...current };
    body.matchups.forEach((m) => {
      const key = matchupKey(body.date, m.away, m.home);
      const entry = {};
      if (m.mlAway != null && m.mlHome != null) {
        entry.ml = { [m.away]: m.mlAway, [m.home]: m.mlHome };
      }
      if (m.totalOver != null && m.totalUnder != null) {
        entry.totals = { "1.5": { over: m.totalOver, under: m.totalUnder } };
      }
      if (m.bttsYes != null) entry.btts_yes = m.bttsYes;
      if (m.bttsNo != null) entry.btts_no = m.bttsNo;
      next[key] = entry;
    });
    return next;
  });
}

async function saveResultsDraft(env, body) {
  return commitJsonFile(env, "data_admin/results_draft.json", `Admin: save results draft ${body.date}`, (current) => {
    const dayMap = {};
    body.results.forEach((r) => {
      dayMap[`${r.away}|${r.home}`] = { awayScore: r.awayScore ?? null, homeScore: r.homeScore ?? null };
    });
    return { ...current, [body.date]: dayMap };
  });
}

// Publish: writes data_admin/results_overrides.json keyed the same way as
// odds_overrides.json. build_site.py merges awayP1/homeP1 from here onto
// the matching game, overriding whatever the live NHL schedule fetch has
// (or filling it in early, before the live fetcher would otherwise have a
// 1st-period score) -- that's the whole point of entering it by hand.
async function publishResults(env, body) {
  const draftResult = await saveResultsDraft(env, body);
  if (!draftResult.ok) return draftResult;

  return commitJsonFile(env, "data_admin/results_overrides.json", `Admin: publish results ${body.date}`, (current) => {
    const next = { ...current };
    body.results.forEach((r) => {
      if (r.awayScore == null || r.homeScore == null) return; // incomplete row, skip rather than publish a half result
      const key = matchupKey(body.date, r.away, r.home);
      next[key] = { awayP1: r.awayScore, homeP1: r.homeScore };
    });
    return next;
  });
}

// ---- Other sports' odds ----
// Segments each sport takes odds for; mirrors scripts/sports.py. MLB's
// 1st inning is NRFI/YRFI only; its First Five uses a fixed 0.5 run line.
const SPORT_SEGMENTS = {
  nfl: ["1q", "1h"], nba: ["1q", "1h"], wnba: ["1q", "1h"],
  ncaaf: ["1q", "1h"], ncaab: ["1h"], mlb: ["1i", "f5"],
};
const NRFI_SEGMENTS = { mlb: ["1i"] };
const HALF_POINT_LINE_SEGMENTS = { mlb: ["f5"] };
const DATE_RE = /^\d{4}-\d{2}-\d{2}$/;
const TEAM_RE = /^[a-z0-9-]{1,60}$/;

function isNum(n) { return typeof n === "number" && Number.isFinite(n); }
function isHalf(n) { return Math.abs(n * 2 - Math.round(n * 2)) < 1e-9; }
function isOdds(n) { return isNum(n) && Math.abs(n) >= 100; }

// Same checks as the admin page; returns an error string or null.
function checkOddsRow(r, sport) {
  const where = r && `${r.date} ${r.away} @ ${r.home} ${r.segment}`;
  if (!r || !DATE_RE.test(r.date) || !TEAM_RE.test(r.away) || !TEAM_RE.test(r.home)) return "each row needs date, away and home";
  if (r.away === r.home) return `${where}: away and home are the same team`;
  if (!SPORT_SEGMENTS[sport].includes(r.segment)) return `${where}: unknown segment`;
  if ((NRFI_SEGMENTS[sport] || []).includes(r.segment)) {
    if (r.nrfi_yrfi != null && (!isOdds(r.nrfi_yrfi.yrfi) || !isOdds(r.nrfi_yrfi.nrfi))) return `${where}: needs both YRFI and NRFI prices`;
    return null;
  }
  if (r.ats != null) {
    if ((HALF_POINT_LINE_SEGMENTS[sport] || []).includes(r.segment)) {
      const a = r.ats.away || {};
      if (Math.abs(a.line) !== 0.5) return `${where}: F5 line is always 0.5`;
      if (r.ats.fav_override != null && !["away", "home"].includes(r.ats.fav_override)) return `${where}: fav_override must be away or home`;
    }
    const a = r.ats.away || {}, h = r.ats.home || {};
    if (!isNum(a.line) || !isNum(h.line)) return `${where}: ATS needs both lines`;
    if (a.line !== -h.line) return `${where}: ATS lines must be opposites`;
    if (!isHalf(a.line)) return `${where}: ATS line should be a whole or half point`;
    if (!isOdds(a.price) || !isOdds(h.price)) return `${where}: ATS prices look wrong`;
  }
  if (r.ml != null && (!isOdds(r.ml.away) || !isOdds(r.ml.home))) return `${where}: ML needs both sides`;
  if (r.total != null) {
    if (!isNum(r.total.line) || r.total.line <= 0 || !isHalf(r.total.line)) return `${where}: total should be a positive whole or half point`;
    if (!isOdds(r.total.over) || !isOdds(r.total.under)) return `${where}: total prices look wrong`;
  }
  return null;
}

function validateOdds(body) {
  if (!body || !SPORT_SEGMENTS[body.sport] || !Array.isArray(body.rows)) return "expected {sport, rows: []}";
  if (body.removes != null && !Array.isArray(body.removes)) return "removes must be a list";
  if (body.rows.length > 2000) return "too many rows in one save";
  for (const r of body.rows) {
    const err = checkOddsRow(r, body.sport);
    if (err) return err;
  }
  for (const x of body.removes || []) {
    if (!x || !DATE_RE.test(x.date) || !TEAM_RE.test(x.away) || !TEAM_RE.test(x.home)) return "each remove needs date, away and home";
  }
  return null;
}

// Each row replaces that game's odds for that one segment (other segments
// are kept). A market sent as null is cleared.
async function saveSportOdds(env, body) {
  const dates = [...new Set(body.rows.map((r) => r.date).concat((body.removes || []).map((x) => x.date)))].sort();
  const label = dates.length === 1 ? dates[0] : `${dates[0]}..${dates[dates.length - 1]}`;
  return commitJsonFile(env, `data_admin/odds/${body.sport}.json`, `Admin: ${body.sport} odds ${label}`, (current) => {
    const next = { ...current };
    for (const r of body.rows) {
      const key = matchupKey(r.date, r.away, r.home);
      const game = next[key] || { date: r.date, away: r.away, home: r.home, segments: {} };
      const pick = (m, fields) => (m == null ? null : Object.fromEntries(fields.map((f) => [f, m[f]])));
      const stored = (NRFI_SEGMENTS[body.sport] || []).includes(r.segment)
        ? { nrfi_yrfi: pick(r.nrfi_yrfi, ["yrfi", "nrfi"]) }
        : {
          ats: r.ats == null ? null : {
            away: pick(r.ats.away, ["line", "price"]), home: pick(r.ats.home, ["line", "price"]),
            ...((HALF_POINT_LINE_SEGMENTS[body.sport] || []).includes(r.segment) ? { fav_override: r.ats.fav_override ?? null } : {}),
          },
          ml: pick(r.ml, ["away", "home"]),
          total: pick(r.total, ["line", "over", "under"]),
        };
      game.segments = { ...game.segments, [r.segment]: stored };
      next[key] = game;
    }
    for (const x of body.removes || []) delete next[matchupKey(x.date, x.away, x.home)];
    return next;
  });
}

// ---- Other sports' AI parser: fills one segment's table in the admin ----
const PARSE_SHAPES = {
  // spread sports (NFL, NBA, WNBA, NCAAF, NCAAB)
  spread: {
    fields: `- atsAway, atsHome: the point spread for each side (e.g. -3.5 and 3.5; they must be opposites)
- atsAwayPrice, atsHomePrice: the price on each spread side, if shown (e.g. -110, -105)
- mlAway, mlHome: moneyline odds for each side (e.g. -150, 130)
- total: the over/under line (e.g. 44.5)
- overPrice, underPrice: the price on the over and the under, if shown`,
    example: '{"away": "...", "home": "...", "date": "YYYY-MM-DD", "atsAway": -3.5, "atsAwayPrice": -110, "atsHome": 3.5, "atsHomePrice": -110, "mlAway": -150, "mlHome": 130, "total": 44.5, "overPrice": -110, "underPrice": -110}',
  },
  // MLB First Five: the run line is always 0.5, so only its prices matter
  f5: {
    fields: `- atsAwayPrice, atsHomePrice: the PRICES on the first-five run line (the line itself is always +/-0.5), e.g. -105, -115
- fav: "away" or "home" -- which side is laying -0.5 on the run line, only if the text says so
- mlAway, mlHome: first-five moneyline odds
- total: the first-five over/under line (whole number or .5)
- overPrice, underPrice: the price on the over and the under, if shown`,
    example: '{"away": "...", "home": "...", "date": "YYYY-MM-DD", "atsAwayPrice": -105, "atsHomePrice": -115, "fav": "away", "mlAway": -130, "mlHome": 110, "total": 4.5, "overPrice": -110, "underPrice": -110}',
  },
  // MLB 1st inning
  rfi: {
    fields: `- yrfi: the price for YES, a run scores in the 1st inning (YRFI)
- nrfi: the price for NO, no run in the 1st inning (NRFI)`,
    example: '{"away": "...", "home": "...", "date": "YYYY-MM-DD", "yrfi": 110, "nrfi": -135}',
  },
};

function validateSportParse(body) {
  if (!body || !SPORT_SEGMENTS[body.sport] || !PARSE_SHAPES[body.mode]) return "expected {sport, segment, mode, text, games: []}";
  if (!SPORT_SEGMENTS[body.sport].includes(body.segment)) return "unknown segment";
  if (typeof body.text !== "string" || !body.text.trim()) return "text is empty";
  if (body.text.length > 60000) return "text is too long -- paste fewer games at once";
  if (!Array.isArray(body.games) || !body.games.length || body.games.length > 400) return "expected the games to match against";
  for (const g of body.games) {
    if (!g || !TEAM_RE.test(g.away) || !TEAM_RE.test(g.home) || !DATE_RE.test(g.date)) return "each game needs away, home and date";
  }
  return null;
}

async function parseSportOddsWithAI(env, body) {
  const shape = PARSE_SHAPES[body.mode];
  const clean = (x) => String(x || "").replace(/["\n]/g, " ").slice(0, 80);
  const gameList = body.games
    .map((g) => `- away="${g.away}" (${clean(g.awayName)}), home="${g.home}" (${clean(g.homeName)}), date="${g.date}"`)
    .join("\n");
  const prompt = `You extract ${clean(body.label)} ${clean(body.segmentLabel)} betting odds from pasted text (it may be a spreadsheet dump, a sportsbook screen, a picks message, or anything else) and match each game to one of the known games below.

Only use odds for the ${clean(body.segmentLabel)} -- ignore full-game odds and other segments.

Known games for ${clean(body.view)} (use these exact "away"/"home"/"date" values in your output, don't invent new ones):
${gameList}

Pasted text:
"""
${body.text}
"""

For each known game you can find odds for, extract:
${shape.fields}

Rules:
- Only include a field if you actually found a number for it in the text -- leave it out, never guess.
- Only include games from the known list that you found data for.
- Odds are plain numbers (no + sign; negative numbers keep their -).
- Respond with ONLY a JSON object, no other text, no markdown fences, in this exact shape:
{"games": [${shape.example}]}`;

  const answer = await askClaude(env, prompt);
  if (!answer.ok) return answer;
  const games = answer.parsed && answer.parsed.games;
  if (!Array.isArray(games)) return { ok: false, status: 502, detail: "AI response didn't contain a games array" };
  // Keep only known games and numeric fields.
  const known = new Set(body.games.map((g) => `${g.date}|${g.away}|${g.home}`));
  const pairs = new Set(body.games.map((g) => `${g.away}|${g.home}`));
  const out = [];
  for (const g of games) {
    if (!g || !pairs.has(`${g.away}|${g.home}`)) continue;
    const row = { away: g.away, home: g.home };
    if (g.date && known.has(`${g.date}|${g.away}|${g.home}`)) row.date = g.date;
    for (const [k, v] of Object.entries(g)) {
      if (k === "fav" && (v === "away" || v === "home")) row.fav = v;
      else if (!["away", "home", "date", "fav"].includes(k) && isNum(v)) row[k] = v;
    }
    out.push(row);
  }
  return { ok: true, games: out };
}

function validateParse(body) {
  if (!body || typeof body.date !== "string" || typeof body.text !== "string" || !Array.isArray(body.games)) {
    return "expected {date, text, games: []}";
  }
  if (!body.text.trim()) return "text is empty";
  for (const g of body.games) {
    if (!g || typeof g.away !== "string" || typeof g.home !== "string") return "each game needs away/home codes";
  }
  return null;
}

// Sends one prompt to Claude and parses its JSON answer. Shared by the NHL
// parser and the other sports' parser. Returns {ok, parsed} or
// {ok: false, status, detail}.
async function askClaude(env, prompt) {
  if (!env.ANTHROPIC_API_KEY) {
    return { ok: false, status: 501, detail: "ANTHROPIC_API_KEY isn't set as a Worker secret yet -- wrangler secret put ANTHROPIC_API_KEY" };
  }
  let resp;
  try {
    resp = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        "x-api-key": env.ANTHROPIC_API_KEY,
        "anthropic-version": "2023-06-01",
        // If a safety classifier declines the request, retry it server-side
        // on Anthropic's recommended fallback model instead of failing.
        "anthropic-beta": "server-side-fallback-2026-07-01",
      },
      body: JSON.stringify({
        model: "claude-sonnet-5-5",
        // Room for the model's thinking plus the JSON answer; a simple
        // extraction like this doesn't need deep reasoning, so effort is low.
        max_tokens: 16000,
        output_config: { effort: "low" },
        fallbacks: "default",
        messages: [{ role: "user", content: prompt }],
      }),
    });
  } catch (e) {
    return { ok: false, status: 502, detail: `Anthropic API request failed: ${e.message}` };
  }

  if (!resp.ok) {
    const text = await resp.text();
    return { ok: false, status: resp.status, detail: `Anthropic API: ${text.slice(0, 300)}` };
  }

  const data = await resp.json();
  if (data.stop_reason === "refusal") {
    return { ok: false, status: 502, detail: "The AI declined to parse this text -- try trimming it to just the odds, or enter them manually" };
  }
  if (data.stop_reason === "max_tokens") {
    return { ok: false, status: 502, detail: "The AI's response was cut off -- try pasting fewer games at once" };
  }
  // The response can start with thinking blocks; the answer is in the text block(s).
  const raw = (data.content || [])
    .filter((b) => b.type === "text")
    .map((b) => b.text)
    .join("");
  let parsed;
  try {
    // Strip accidental markdown fences just in case, then parse.
    const cleaned = raw.trim().replace(/^```(json)?/i, "").replace(/```$/, "").trim();
    parsed = JSON.parse(cleaned);
  } catch (e) {
    return { ok: false, status: 502, detail: `Couldn't parse the AI's response as JSON: ${raw.slice(0, 200)}` };
  }
  return { ok: true, parsed };
}

// Asks Claude to pull the six odds fields per matchup out of whatever text
// was pasted in (a Google Sheets block, a picks message, anything). Doesn't
// touch the repo -- just returns parsed values for the admin page to drop
// into the Matchups Tool inputs, which are reviewed and Saved like any
// manual edit.
async function parseMatchupsWithAI(env, body) {
  if (!env.ANTHROPIC_API_KEY) {
    return { ok: false, status: 501, detail: "ANTHROPIC_API_KEY isn't set as a Worker secret yet -- wrangler secret put ANTHROPIC_API_KEY" };
  }

  const gameList = body.games
    .map((g) => `- away="${g.away}" (${g.awayName || g.away}), home="${g.home}" (${g.homeName || g.home})`)
    .join("\n");

  const prompt = `You extract 1st-period NHL betting odds from pasted text (it may be a spreadsheet dump, a picks/Discord message, or anything else) and match each game to one of the known matchups below.

Known matchups for ${body.date} (use these exact "away"/"home" codes in your output, don't invent new ones):
${gameList}

Pasted text:
"""
${body.text}
"""

For each matchup you can find odds for, extract:
- mlAway, mlHome: moneyline odds for the away/home team (e.g. -120, 135)
- totalOver, totalUnder: 1st-period Over/Under 1.5 goals odds
- bttsYes, bttsNo: Both Teams To Score odds

Rules:
- Only include a field if you actually found a number for it in the text -- use null, never guess or invent a value.
- Only include matchups from the known list above that you found data for. Skip matchups you can't find.
- Odds are plain numbers (no + sign in your output; negative numbers keep their -).
- Respond with ONLY a JSON object, no other text, no markdown fences, in this exact shape:
{"matchups": [{"away": "...", "home": "...", "mlAway": -120, "mlHome": 135, "totalOver": -130, "totalUnder": 100, "bttsYes": 155, "bttsNo": -205}]}`;

  const answer = await askClaude(env, prompt);
  if (!answer.ok) return answer;
  const parsed = answer.parsed;
  if (!parsed || !Array.isArray(parsed.matchups)) {
    return { ok: false, status: 502, detail: "AI response didn't contain a matchups array" };
  }
  return { ok: true, matchups: parsed.matchups };
}

// --- Stripe -> Supabase: Premium for members who pay ---
const SUPABASE_URL = "https://hctywjnsetqknxnysfpk.supabase.co";
const STRIPE_TOLERANCE_S = 300;   // reject events signed more than 5 minutes ago (replays)

function hex(buf) {
  return [...new Uint8Array(buf)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
function sameText(a, b) {   // constant-time compare
  if (a.length !== b.length) return false;
  let d = 0;
  for (let i = 0; i < a.length; i++) d |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return d === 0;
}
async function stripeSignatureOk(env, raw, header) {
  if (!env.STRIPE_WEBHOOK_SECRET || !header) return false;
  const parts = {};
  for (const kv of header.split(",")) {
    const i = kv.indexOf("=");
    if (i > 0) (parts[kv.slice(0, i).trim()] ||= []).push(kv.slice(i + 1).trim());
  }
  const t = (parts.t || [])[0];
  if (!t || Math.abs(Date.now() / 1000 - Number(t)) > STRIPE_TOLERANCE_S) return false;
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(String(env.STRIPE_WEBHOOK_SECRET).replace(/\s+/g, "")),
    { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const want = hex(await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(`${t}.${raw}`)));
  return (parts.v1 || []).some((v) => sameText(v, want));
}

// PATCH profiles rows matching `filter` (PostgREST query, e.g. "id=eq.<uuid>"); returns how many changed
async function updateProfiles(env, filter, fields) {
  const r = await fetch(`${SUPABASE_URL}/rest/v1/profiles?${filter}`, {
    method: "PATCH",
    headers: {
      "apikey": String(env.SUPABASE_SECRET_KEY).replace(/\s+/g, ""),   // a pasted secret can carry spaces or line breaks
      "Content-Type": "application/json",
      "Prefer": "return=representation",
    },
    body: JSON.stringify(fields),
  });
  if (!r.ok) throw new Error(`Supabase ${r.status}: ${(await r.text()).slice(0, 200)}`);
  return (await r.json()).length;
}

// --- Members (the admin's Members tab): read-only list of every account ---
function sbKey(env) {
  return String(env.SUPABASE_SECRET_KEY).replace(/\s+/g, "");
}

// Every profiles row, plus each account's sign-in details from Supabase Auth (when the
// admin API answers). Nothing here writes; the admin secret already gated the request.
async function listMembers(env) {
  if (!env.SUPABASE_SECRET_KEY) return { ok: false, status: 500, detail: "SUPABASE_SECRET_KEY isn't set" };
  const headers = { "apikey": sbKey(env) };   // the same header the webhook uses
  const rows = [];
  for (let from = 0; ; from += 1000) {
    const r = await fetch(`${SUPABASE_URL}/rest/v1/profiles?select=*`, {
      headers: { ...headers, "Range-Unit": "items", "Range": `${from}-${from + 999}` },
    });
    if (!r.ok) return { ok: false, status: 502, detail: `Supabase ${r.status}: ${(await r.text()).slice(0, 200)}` };
    const page = await r.json();
    rows.push(...page);
    if (page.length < 1000) break;
  }
  // Sign-in details (last sign-in, email confirmed). Optional: the list still works without them.
  const auth = {};
  let authNote = "";
  try {
    for (let p = 1; p <= 50; p++) {
      const r = await fetch(`${SUPABASE_URL}/auth/v1/admin/users?page=${p}&per_page=1000`, { headers });
      if (!r.ok) { authNote = `Sign-in details unavailable (Supabase ${r.status})`; break; }
      const users = (await r.json()).users || [];
      for (const u of users) {
        const md = u.user_metadata || {}, prov = (u.app_metadata && u.app_metadata.provider) || "";
        auth[u.id] = { email: u.email || null, created_at: u.created_at || null,
          last_sign_in_at: u.last_sign_in_at || null, confirmed: !!(u.email_confirmed_at || u.confirmed_at),
          provider: prov === "google" ? "google" : prov ? "email" : null,   // Dec 18: how they signed up
          news: md.rtyb_news || null,                                        // the Running Tab: want | on | no
          setup: md.rtyb_prefs ? (md.rtyb_prefs.done ? "done" : md.rtyb_prefs.skipped ? "skipped" : "started") : null };
      }
      if (users.length < 1000) break;
    }
  } catch (e) {
    authNote = "Sign-in details unavailable";
  }
  // a paying member saved before the renewal date was stored (Dec 3): read it from Stripe once and keep it (Dec 4)
  if (env.STRIPE_SECRET_KEY) {
    for (const p of rows.filter((x) => x.stripe_subscription_id && !x.current_period_end && ACTIVE.includes(x.subscription_status)).slice(0, 10)) {
      try {
        const s2 = subSummary(await stripe(env, "GET", `subscriptions/${encodeURIComponent(p.stripe_subscription_id)}`));
        if (s2.current_period_end) {
          p.current_period_end = s2.current_period_end;
          await updateProfiles(env, `id=eq.${p.id}`, { current_period_end: s2.current_period_end });
        }
      } catch (e) { console.log(`members: renewal for ${p.id}: ${e.message}`); }
    }
  }
  // Premium since (Chris, Dec 18): the Stripe subscription's start, read for paying members (a handful of calls)
  const since = {};
  if (env.STRIPE_SECRET_KEY) {
    await Promise.all(rows.filter((x) => x.stripe_subscription_id && x.plan === "premium").slice(0, 40).map(async (p) => {
      try {
        const sub = await stripe(env, "GET", `subscriptions/${encodeURIComponent(p.stripe_subscription_id)}`);
        const t = sub.start_date || sub.created;
        if (t) since[p.id] = new Date(t * 1000).toISOString();
      } catch (e) { console.log(`members: premium since for ${p.id}: ${e.message}`); }
    }));
  }
  const members = rows.map((p) => {
    const a = auth[p.id] || {};
    return {
      id: p.id,
      email: p.email || a.email || null,
      full_name: p.full_name || null,
      state: p.state || null,
      plan: p.plan || "free",
      billing_interval: p.billing_interval || null,
      subscription_status: p.subscription_status || null,
      current_period_end: p.current_period_end || null,
      stripe_customer_id: p.stripe_customer_id || null,
      created_at: p.created_at || a.created_at || null,
      premium_since: since[p.id] || null,
      confirmed: a.confirmed === undefined ? null : a.confirmed,
      provider: a.provider || null,
      news: a.news || null,
      setup: a.setup || null,
    };
  });
  return { ok: true, members, note: authNote };
}


// --- Members' own account (the /account/ page; no admin secret -- the member's Supabase sign-in) ---
// POST /account/summary  {}                      -> the member's plan, price, renewal and card, live from Stripe
// POST /account/portal   {flow: "manage"|"cancel"|"switch", return_url}
//                                                -> a Stripe customer-portal link for that member, opened on the
//                                                   cancel or switch-plan screen (no separate Stripe sign-in)
const RETURN_HOSTS = ["runtoyourbets.com", "www.runtoyourbets.com", "runtoyourbets.github.io"];

async function memberFromToken(env, request) {
  const m = /^Bearer\s+(.+)$/i.exec(request.headers.get("Authorization") || "");
  if (!m || !env.SUPABASE_SECRET_KEY) return null;
  const r = await fetch(`${SUPABASE_URL}/auth/v1/user`, { headers: { "apikey": sbKey(env), "Authorization": `Bearer ${m[1]}` } });
  if (!r.ok) return null;
  const u = await r.json();
  return u && UUID_RE.test(u.id || "") ? u : null;
}

// --- The Running Tab for members (Chris, Dec 15; scripts/news_client.js) ---
// POST /news/join {from: signup|card, page} with the member's Supabase sign-in: adds the member's own
// email (from their sign-in, never from the body) to the Beehiiv publication. Only members who said yes
// call it (the sign-up box or the home page card). Needs the Worker secret BEEHIIV_API_KEY; without it
// 503, and the site keeps the member's 'want' to try again on a later visit.
const BEEHIIV_PUB = "pub_472a073a-28e9-4b25-9c4e-ff1a9bfe239d";
async function newsJoin(request, env) {
  const user = await memberFromToken(env, request);
  if (!user || !user.email) return json({ ok: false, error: "Sign in again" }, 401);
  if (!env.BEEHIIV_API_KEY) return json({ ok: false, error: "Not ready yet" }, 503);
  let body = {};
  try { body = await request.json(); } catch { body = {}; }
  const from = body.from === "card" ? "card" : "signup";
  const r = await fetch(`https://api.beehiiv.com/v2/publications/${BEEHIIV_PUB}/subscriptions`, {
    method: "POST",
    headers: { "Authorization": `Bearer ${env.BEEHIIV_API_KEY}`, "Content-Type": "application/json" },
    body: JSON.stringify({
      email: user.email, reactivate_existing: false, send_welcome_email: true,
      utm_source: "runtoyourbets", utm_medium: "account", utm_campaign: from,
      referring_site: "https://runtoyourbets.com" + String(body.page || "/").slice(0, 200),
    }),
  });
  if (!r.ok) { console.log(`news: beehiiv ${r.status} ${(await r.text()).slice(0, 200)}`); return json({ ok: false, error: "Unavailable" }, 502); }
  return json({ ok: true });
}

// --- Premium lockdown (Chris, Dec 11): a matchup page's Premium cards, for Premium and Comp only ---
// POST /premium/h2h {path: "nhl/matchups/rangers-vs-red-wings"} with the member's Supabase sign-in.
// The cards live in the private repo runtoyourbets/rtyb-premium (h2h/{path}.json, written by the
// refresh), read with PREMIUM_TOKEN; each file is cached here for a minute.
const PREMIUM_REPO = "runtoyourbets/rtyb-premium";
// matchup pages, team pages (stage 3) and a team page's past season (season-{year})
const H2H_PATH_RE = /^[a-z0-9-]+\/(matchups\/[a-z0-9-]+-vs-[a-z0-9-]+|teams\/[a-z0-9-]+(\/season-\d{4})?)$/;

// POST /premium/file {path}: a private file for a Premium or Comp member (stage 2, Dec 11): the picks' bodies
// (picks/cards.json), each sport's Trends and Streaks files. Only these paths; cached a minute.
const PREMIUM_FILE_RE = /^(picks\/cards\.json|[a-z-]+\/(trends|streaks|due)\.json|[a-z-]+\/streaks\/\d{4}-\d{2}-\d{2}\.json)$/;   // + past days' Streaks (Dec 11)

async function premiumFile(request, env) {
  let body = {};
  try { body = await request.json(); } catch { body = {}; }
  const path = String(body.path || "");
  if (!PREMIUM_FILE_RE.test(path)) return json({ ok: false, error: "Bad path" }, 400);
  const user = await memberFromToken(env, request);
  if (!user) return json({ ok: false, error: "Sign in again" }, 401);
  const p = await profileOf(env, user.id);
  if (!p || p.plan !== "premium") return json({ ok: false, error: "Premium only" }, 403);
  const cache = caches.default, key = new Request(`https://premium.cache/file/${path}`);
  let r = await cache.match(key);
  if (!r) {
    const g = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/${path}?ref=main`, { headers: {
      "Authorization": `Bearer ${String(env.PREMIUM_TOKEN || "").replace(/\s+/g, "")}`,
      "Accept": "application/vnd.github.raw+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
    if (g.status === 404) return json({ ok: false, error: "Not found" }, 404);
    if (!g.ok) throw new Error(`GitHub ${g.status}`);
    r = new Response(await g.text(), { headers: { "Content-Type": "application/json", "Cache-Control": "max-age=60" } });
    await cache.put(key, r.clone());
  }
  return new Response(JSON.stringify({ ok: true, data: await r.json() }), { headers: { "Content-Type": "application/json", ...CORS_HEADERS } });
}

// ---- Halftime Plays (Chris, Dec 20: "yes, build it out for all sports... with halves") ----
// Every 2 minutes (the */2 cron): for each sport in premium second_half/halftime_feed.json (written by the refresh: today's
// games, each one's 2nd-half baseline = full-game line minus 1st-half line, today's list spots and the rules that held in
// every backtest season), ESPN's free scoreboard says which games are at halftime. For each new one, The Odds API's live
// event odds (every US book: the 2nd-half line where a book posts one, and the live full-game line minus the score) give
// the best 2nd-half number on each side and total; the rules call PLAY or PASS; Chris gets one Telegram message a scan;
// everything is saved to the private repo's halftime/{day}.json (the refresh grades it). Secrets: ODDS_API_KEY,
// TELEGRAM_BOT_TOKEN (and PREMIUM_TOKEN with Contents write on rtyb-premium).
const ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/";
const ESPN_GROUPS = { "basketball/mens-college-basketball": "&groups=50", "football/college-football": "&groups=80" };

function ptoken(env) { return String(env.PREMIUM_TOKEN || "").replace(/\s+/g, ""); }
async function premiumGet(env, path) {
  const g = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/${path}?ref=main`, { headers: {
    "Authorization": `Bearer ${ptoken(env)}`, "Accept": "application/vnd.github+json",
    "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
  if (g.status === 404) return { data: null, sha: null };
  if (!g.ok) throw new Error(`premium GET ${path}: ${g.status}`);
  const info = await g.json();
  let data = null;
  if (info.content) data = JSON.parse(b64decode(info.content.replace(/\n/g, "")));
  else if (info.download_url) data = await (await fetch(info.download_url, { headers: { "Authorization": `Bearer ${ptoken(env)}` } })).json();
  return { data, sha: info.sha };
}
async function premiumPut(env, path, obj, sha, message) {
  const r = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/${path}`, { method: "PUT", headers: {
    "Authorization": `Bearer ${ptoken(env)}`, "Accept": "application/vnd.github+json",
    "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" },
    body: JSON.stringify({ message, content: b64encode(JSON.stringify(obj)), branch: "main", ...(sha ? { sha } : {}) }) });
  if (r.status !== 200 && r.status !== 201) throw new Error(`premium PUT ${path}: ${r.status} ${(await r.text()).slice(0, 200)}`);
}
function etParts(d) {
  const f = new Intl.DateTimeFormat("en-CA", { timeZone: "America/New_York", year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hour12: false });
  const o = {}; f.formatToParts(d || new Date()).forEach((p) => { o[p.type] = p.value; });
  return { day: `${o.year}-${o.month}-${o.day}`, hour: Number(o.hour) % 24, minute: Number(o.minute) };
}
function etTime(iso) {
  return new Date(iso).toLocaleTimeString("en-US", { timeZone: "America/New_York", hour: "numeric", minute: "2-digit" });
}
function nrm(s) { return String(s || "").toLowerCase().replace(/&/g, "and").replace(/[^a-z0-9]/g, ""); }
function amPay(p) { p = Number(p) || -110; return p > 0 ? p / 100 : 100 / -p; }
function sgn(n) { return n > 0 ? `+${n}` : `${n}`; }
function pr(p) { return p > 0 ? `+${p}` : `${p}`; }
const BOOK_NAME = { draftkings: "DraftKings", fanduel: "FanDuel", betmgm: "BetMGM", williamhill_us: "Caesars", bovada: "Bovada",
  betonlineag: "BetOnline", mybookieag: "MyBookie", betrivers: "BetRivers", espnbet: "ESPN BET", fanatics: "Fanatics",
  betus: "BetUS", lowvig: "LowVig", hardrockbet: "Hard Rock", ballybet: "Bally Bet", pinnacle: "Pinnacle" };

// to: "plays" sends the Halftime Plays and watch list to the plays group (config/telegram.json plays_chat; Chris, Dec 21:
// "Run To Your Bets and Dan Berube"), else Chris's private review chat; alerts always go to the review chat
async function tgSend(env, text, to) {
  if (!env.TELEGRAM_BOT_TOKEN) { console.log("halftime: no TELEGRAM_BOT_TOKEN"); return; }
  let chat = to ? null : env.TELEGRAM_CHAT_ID;
  if (!chat) { try { const f = await getFile(env, "config/telegram.json"); const c = JSON.parse(f.text); chat = (to && c[`${to}_chat`]) || c.review_chat; } catch (e) { console.log(`halftime: chat ${e.message}`); } }
  if (!chat) return;
  for (let i = 0; i < text.length; i += 3800) {
    await fetch(`https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`, { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ chat_id: chat, text: text.slice(i, i + 3800), disable_web_page_preview: true }) });
  }
}

// The consensus 2nd-half number (Chris, Dec 27: "I'd like to use a consensus line to where it has to be 2 to 3 books"; not one
// book's outlier): one number per book (its 2nd-half line, else its live full-game line minus the score), then the number
// most books have, at least HT_MIN of them (a tie: the one nearest the middle), at the median price. The same rule as
// scripts/second_half.py consensus(), which the backtest and the record use.
const HT_MIN = 2;
function htMedian(xs) { const a = xs.slice().sort((x, y) => x - y); return a.length ? (a[(a.length - 1) >> 1] + a[a.length >> 1]) / 2 : null; }
function htCons(rows) {   // [{book, line, pa, pb}]
  const mid = htMedian(rows.map((r) => r.line)), n = new Map();
  rows.forEach((r) => n.set(r.line, (n.get(r.line) || 0) + 1));
  const top = Math.max(0, ...n.values());
  if (top < HT_MIN) return null;
  const line = [...n.keys()].filter((l) => n.get(l) === top).sort((x, y) => Math.abs(x - mid) - Math.abs(y - mid) || x - y)[0];
  const at = rows.filter((r) => r.line === line);
  const price = (k) => { const xs = at.map((r) => r[k]).filter(Boolean).sort((x, y) => amPay(x) - amPay(y)); return xs.length ? xs[(xs.length - 1) >> 1] : null; };
  return { line, pa: price("pa"), pb: price("pb"), books: at.map((r) => r.book), of: rows.length };
}
function htBest(odds, g, as, hs) {
  const sp = { h2: new Map(), live: new Map() }, tot = { h2: new Map(), live: new Map() };
  for (const bk of (odds && odds.bookmakers) || []) {
    const book = BOOK_NAME[bk.key] || bk.title || bk.key;
    for (const m of bk.markets || []) {
      const h2 = /_h2$/.test(m.key), src = h2 ? "h2" : "live", os = m.outcomes || [];
      if (/^spreads/.test(m.key)) {
        const h = os.find((o) => nrm(o.name) === nrm(odds.home_team)), a = os.find((o) => o !== h);
        if (!h || !a || h.point == null) continue;
        sp[src].set(book, { book, line: Math.round((h2 ? h.point : h.point + hs - as) * 2) / 2, pa: h.price, pb: a.price });
      } else if (/^totals/.test(m.key)) {
        const o = os.find((x) => /over/i.test(x.name)), u = os.find((x) => /under/i.test(x.name));
        if (!o || !u || o.point == null) continue;
        tot[src].set(book, { book, line: Math.round((h2 ? o.point : o.point - (as + hs)) * 2) / 2, pa: o.price, pb: u.price });
      }
    }
  }
  const one = (x) => [...new Map([...x.live, ...x.h2]).values()];   // a book's own 2nd-half line wins over its live line
  const S = one(sp), T = one(tot), cs = S.length ? htCons(S) : null, ct = T.length ? htCons(T) : null;
  const c = (x, line, price) => ({ line, price, books: x.books, of: x.of });
  return { best: { home: cs && c(cs, cs.line, cs.pa), away: cs && c(cs, cs.line ? -cs.line : 0, cs.pb),
    over: ct && c(ct, ct.line, ct.pa), under: ct && c(ct, ct.line, ct.pb) }, n: S.length + T.length, all: { spread: S, total: T } };
}

// PLAY or PASS for one game at halftime
function htCall(sp, g, best, as, hs) {
  const rules = sp.rules || [], plays = [], near = [];
  const edges = {
    home: best.home && g.base != null ? Math.round((best.home.line - g.base) * 10) / 10 : null,
    away: best.away && g.base != null ? Math.round((best.away.line + g.base) * 10) / 10 : null,
    over: best.over && g.btot != null ? Math.round((g.btot - best.over.line) * 10) / 10 : null,
    under: best.under && g.btot != null ? Math.round((best.under.line - g.btot) * 10) / 10 : null,
  };
  const name = (side) => side === "home" ? g.hn : g.an, slug = (side) => side === "home" ? g.home : g.away;
  const fired = (side) => {
    const e = edges[side]; if (e == null || Number(best[side].price) < -150) return [];   // never a price worse than -150
    const mk = side === "home" || side === "away" ? "side" : side;
    return rules.filter((r) => {
      if (r.kind === "stack") return r.market === mk && !!g.sig && sigNet(g.sig, side) + (Math.abs(e) >= 1 ? Math.sign(e) : 0) >= r.min;   // The Stack (Jan 1): the line gets a vote too
      if (r.kind === "any") return r.market === mk && e >= r.min;
      if (r.kind === "tag") return r.market === mk && e >= r.min && (g.tags || []).includes(r.tag);   // outliers and line moves (Dec 30)
      if (e < r.min) return false;
      return (g.spots || []).some((x) => x.list === r.list && (mk === "side"
        ? ((/back/.test(x.list) && x.team === slug(side)) || (/fade/.test(x.list) && x.team !== slug(side)))
        : (mk === "over" ? /over/.test(x.list) : /under/.test(x.list))));
    });
  };
  for (const pair of [["home", "away"], ["over", "under"]]) {
    const cand = pair.map((side) => ({ side, rs: fired(side) })).filter((c) => c.rs.length)
      .sort((a, b) => (edges[b.side] || 0) - (edges[a.side] || 0));
    if (!cand.length) {
      const top = pair.filter((s) => edges[s] != null && edges[s] > 0)[0];
      if (top && edges[top] > 0) near.push(`${top === "home" || top === "away" ? name(top) : (top === "over" ? "Over" : "Under")} ${edges[top]} points better than expected, not enough for a play`);
      continue;
    }
    const c = cand[0], b = best[c.side], e = edges[c.side], mk = pair[0] === "home" ? "side" : c.side;
    const top = (r) => r.kind === "stack" ? 2 : r.kind === "tag" ? 1 : 0;
    c.rs.sort((x, y) => top(y) - top(x));   // The Stack first, then the tagged reason
    const stack = c.rs.some((r) => r.kind === "stack");
    const bet = mk === "side" ? `${name(c.side)} 2H ${sgn(b.line)}` : `2H ${c.side === "over" ? "Over" : "Under"} ${b.line}`;
    const half = (x) => Math.round(x * 2) / 2;
    const live = mk === "side" ? `${name(c.side)} ${sgn(half(b.line + (c.side === "home" ? as - hs : hs - as)))}` : `${c.side === "over" ? "Over" : "Under"} ${half(b.line + as + hs)}`;
    plays.push({ market: mk, side: c.side, team: mk === "side" ? slug(c.side) : null, bet, ticket: `${live} full game (live)`, cons: 1,
      books: b.books.length, of: b.of, at: b.books, line: b.line, price: b.price, edge: e, size: 1,   // Chris, Dec 30: 1 unit all around
     
      wind: c.rs.some((r) => r.kind === "tag"), ...(stack ? { stack: 1, says: stackLines(g.sig, c.side, Math.abs(e) >= 1 ? Math.sign(e) * (c.side === "over" ? 1 : -1) : 0) } : {}), rule: c.rs[0].name, rules: c.rs.map((r) => `${r.name} (${r.rec[0]}-${r.rec[1]}, ${sgn(r.rec[2])}u)`) });
  }
  return { plays, edges, pass: plays.length ? null : (near.join("; ") || (best.home || best.over ? "no better number than expected on any side or total" : "no two books shared a line")) };
}

// The Odds API's own count of what a call cost (x-requests-last) and what's left, kept on the day's halftime file
async function oddsGet(url, spent) {
  const r = await fetch(url);
  const last = Number(r.headers.get("x-requests-last")) || 0, left = r.headers.get("x-requests-remaining");
  spent.used += last; spent.calls += 1; if (left != null) spent.remaining = Number(left);
  return r.json();
}

// one line a tagged game still to play (Dec 30): the game, what I'm looking for at the half, and why
function htTagged(sp, now, day) {
  const out = [];
  for (const g of sp.games || []) {
    if (g.d !== day || !g.st || Date.parse(g.st) < now) continue;
    for (const r of (sp.rules || []).filter((r) => r.kind === "tag" && (g.tags || []).includes(r.tag))) {
      if (r.market === "side" ? g.base == null : g.btot == null) continue;
      const want = r.market === "side" ? `${g.hn} 2H ${sgn(g.base + r.min)} or ${g.an} 2H ${sgn(-g.base + r.min)}, or better`
        : r.market === "over" ? `2H Over ${g.btot - r.min} or lower` : `2H Under ${g.btot + r.min} or higher`;
      out.push(`• ${etTime(g.st)} ${g.an} @ ${g.hn}: ${want} (${r.name}; ${r.rec[0]}-${r.rec[1]})`);
    }
  }
  return out;
}

// ---- Hockey (Chris, Jan 1: "all the alerts in there for hockey too... full unit plays") ---- scripts/nhl_live.py writes the
// feed: each game's fair Under after the 2nd period, the live rules up in all three seasons, and the day's pregame Edge
// spots. The live ones are called inside the 1st and 2nd intermissions (ESPN: the period ended), a few minutes in, from books that
// updated since it ended. Sent to Chris's own chat (no `to`), not the plays group, until he says so.
// nhl:start
const NHL_WAIT = 4 * 60e3, NHL_TRIES = 5;
function nhlProb(p) { return p > 0 ? 100 / (p + 100) : -p / (100 - p); }
function nhlAm(q) { q = Math.min(Math.max(q, 0.01), 0.99); return q < 0.5 ? Math.round(100 * (1 - q) / q) : -Math.round(100 * q / (1 - q)); }
function nhlRows(odds, since, market, team) {   // one live line a book, half-goal lines only, updated since the period ended
  const out = [];
  for (const bk of (odds && odds.bookmakers) || []) for (const m of bk.markets || []) {
    if (m.key !== market || !(Date.parse(m.last_update || bk.last_update) >= since)) continue;
    const os = (m.outcomes || []).filter((x) => !team || nrm(x.description) === nrm(team));
    const o = os.find((x) => /over/i.test(x.name)), u = os.find((x) => /under/i.test(x.name));
    if (o && u && o.point != null && Math.abs(o.point % 1) === 0.5) out.push({ book: BOOK_NAME[bk.key] || bk.title || bk.key, line: o.point, pa: o.price, pb: u.price });
  }
  return out;
}
// the play, or why not. per: the period that just ended (1 or 2)
function nhlCall(rules, g, as, hs, per, odds, since) {
  const lead = Math.abs(as - hs), rule = (k) => (rules || []).find((r) => r.key === k), down = as < hs ? "away" : "home";
  const shared = (rows) => { const c = rows.length ? htCons(rows) : null; return c && c.pa && c.pb ? c : null; };
  const mk = (r, side, team, line, c, k, rows, good) => {
    const top = rows.filter((x) => x.line === line).sort((x, y) => amPay(y[k]) - amPay(x[k]))[0];
    return { play: { market: side, side: team ? `${g[team]}-${side}` : side, team: team ? g[team] : null, bet: `${team ? g[`${team[0]}full`] + " team total " : ""}${side === "under" ? "Under" : "Over"} ${line} (live)`,
      line, price: c[k], best: top ? [top.book, top[k]] : null, size: 1, cons: 1, books: c.books.length, of: c.of, at: c.books, rule: r.name,
      rules: [`${r.name} (${r.rec[0]}-${r.rec[1]}, ${sgn(r.rec[2])}u)`], good } };
  };
  // The Stack after the 1st, a tired team after the 2nd (Jan 1): the live Under at -300 or better
  const extra = lead !== 1 ? null : per === 1 ? (sigNet(g.sig, "under") >= 2 && rule("stack1")) : (((g.sig || {}).v || {}).rest === -1 && rule("tired2"));
  if (lead === 1 && (extra || (per === 2 && rule("lead1")))) {
    const rows = nhlRows(odds, since, "totals"), c = shared(rows);
    if (!c) return { retry: "no two books shared a line" };
    if (extra && c.pb >= -300 && c.pb <= 250) {
      const r = mk(extra, "under", null, c.line, c, "pb", rows, -300), f = (g.fair || {})[String(c.line - as - hs)], l1 = per === 2 && rule("lead1");
      if (l1 && f != null && nhlProb(c.pb) <= f) r.play.rules.push(`${l1.name} (${l1.rec[0]}-${l1.rec[1]}, ${sgn(l1.rec[2])}u)`);
      r.play.stack = 1;
      return r;
    }
    if (per === 1) return { pass: `Under ${c.line} is ${pr(c.pb)}, past -300` };
    const fair = (g.fair || {})[String(c.line - as - hs)];
    if (fair == null) return { pass: "no fair price for this total" };
    return fair != null && nhlProb(c.pb) <= fair ? mk(rule("lead1"), "under", null, c.line, c, "pb", rows, nhlAm(fair)) : { pass: `Under ${c.line} is ${pr(c.pb)}, fair is ${pr(nhlAm(fair))}` };
  }
  const r = rule(per === 1 ? "down2a" : "down2b");
  if (lead === 2 && r) {
    const rows = nhlRows(odds, since, "team_totals", g[`${down[0]}full`]), c = shared(rows), more = per === 1 ? 1.5 : 0.5;
    if (!c) return { retry: "no two books shared a team total" };
    return c.line - (down === "away" ? as : hs) === more ? mk(r, "over", down, c.line, c, "pa", rows, null) : { pass: `their team total is ${c.line}, not ${more} more goals` };
  }
  return { pass: lead ? `${lead}-goal lead` : "tied" };
}
function stackLines(sig, side, off) {   // The Stack (Jan 1): what agrees, what doesn't, and our own pick (shown, never counted)
  const z = side === "over" ? 1 : -1, w = (sig && sig.w) || [], yes = w.filter((x) => x[0] === z).map((x) => x[1]), no = w.filter((x) => x[0] === -z).map((x) => x[1]);
  if (off) (off === z ? yes : no).push("The line itself");
  return `${yes.length ? `\nFor it: ${yes.join("; ")}` : ""}${no.length ? `\nAgainst: ${no.join("; ")}` : ""}${sig && sig.pick ? `\nOur pick on the game: ${sig.pick === "over" ? "Over" : "Under"}${sig.pick === side ? "" : " (the other way)"}` : ""}`;
}
function sigNet(sig, side) { return Object.values((sig && sig.v) || {}).reduce((n, v) => n + v, 0) * (side === "over" ? 1 : -1); }
function nhlText(g, as, hs, per, p) {
  return `${p.stack ? "🧱 THE STACK" : "🏒 BET"} · NHL · ${g.afull} ${as}, ${g.hfull} ${hs} after the ${per === 1 ? "1st" : "2nd"}\nBET 1 UNIT: ${p.bet.replace(" (live)", "")}, live (${pr(p.price)})` +
    `${p.best ? `\nBest price: ${p.best[0]} ${pr(p.best[1])}` : ""}\n${p.good != null ? `Good to ${pr(p.good)}. Worse than that, pass.` : "Only at that number. If the next period has started, pass."}` +
    `\nConsensus: ${p.books} of ${p.of} books (${p.at.slice(0, 4).join(", ")})\nWhy: ${p.rules.join("; ")}${p.team ? "" : stackLines(g.sig, p.market)}`;
}
function nhlPre(sp, store, now, hour) {   // pregame Edge spots not sent yet
  const out = [];
  if (hour < 10) return out;
  for (const x of sp.pre || []) {
    const left = Date.parse(x.st) - now, key = `${x.id}|${x.sys}|${x.team}`;
    if (!(left > 0) || store.games[key] || (x.wait && left > 60 * 60e3)) continue;   // the moneyline waits for confirmed goalies, or the last hour
    const g = (sp.games || []).find((y) => y.id === x.id) || {};
    store.games[key] = { sport: "nhl", label: `${g.away || ""} @ ${g.home || ""}`, at: new Date(now).toISOString(), done: true, pass: null,
      plays: [{ market: "pre", side: `${x.sys}-${x.team}`, sys: x.sys, team: x.team, bet: x.bet, line: x.line, price: x.price, size: 1, rule: x.name, rules: [`${x.name} (${x.record})`] }] };
    out.push(`• ${etTime(x.st)} ${g.afull || g.away || ""} @ ${g.hfull || g.home || ""}\n  BET 1 UNIT: ${x.bet} (${pr(x.price)})\n  ${x.name}. ${x.story}\n  Past seasons: ${x.record}${x.wait ? "\n  Goalies aren't confirmed yet." : ""}`);
  }
  return out;
}
// nhl:end
async function nhlScan(env, sp, store, spent, now, hour) {   // -> [messages], store changed in place
  const msgs = [], pre = nhlPre(sp, store, now, hour);
  if (pre.length) msgs.push(`🏒 NHL, before the game\n\n${pre.join("\n\n")}`);
  let changed = pre.length > 0;
  // after the 1st (id|p1) and after the 2nd (id), each called once
  const key = (g, per) => per === 1 ? `${g.id}|p1` : g.id, isDone = (g, per) => !!(store.games[key(g, per)] && store.games[key(g, per)].done);
  const wants = (per, lead, g) => (sp.rules || []).some((r) => per === 1 ? (r.key === "down2a" && lead === 2) || (r.key === "stack1" && lead === 1 && sigNet(g.sig, "under") >= 2)
    : ((r.key === "lead1" || (r.key === "tired2" && ((g.sig || {}).v || {}).rest === -1)) && lead === 1) || (r.key === "down2b" && lead === 2));
  const open = (sp.rules || []).length ? (sp.games || []).filter((g) => Date.parse(g.st) < now - 25 * 60e3 && Date.parse(g.st) > now - 4 * 3600e3 && !isDone(g, 2)) : [];
  const ready = [];
  for (const d of [...new Set(open.map((g) => g.d))]) {
    let sb;
    try { sb = await (await fetch(`${ESPN_BASE}${sp.espn}/scoreboard?dates=${d.replace(/-/g, "")}`)).json(); } catch (e) { console.log(`nhl espn: ${e.message}`); continue; }
    for (const ev of sb.events || []) {
      const c = (ev.competitions || [])[0], st = (c && c.status) || {}, per = Number(st.period);
      if (!c || (per !== 1 && per !== 2) || !st.type || !/END_PERIOD|INTERMISSION/.test(st.type.name || "")) continue;
      const H = (c.competitors || []).find((x) => x.homeAway === "home"), A = (c.competitors || []).find((x) => x.homeAway === "away");
      if (!H || !A) continue;
      const g = open.find((x) => x.d === d && nrm((H.team || {}).displayName) === nrm(x.hfull) && nrm((A.team || {}).displayName) === nrm(x.afull));
      if (!g || isDone(g, per)) continue;
      const hs = Number(H.score) || 0, as = Number(A.score) || 0, k = key(g, per), was = store.games[k], lead = Math.abs(as - hs), base = { sport: "nhl", label: `${g.away} @ ${g.home}`, score: [as, hs], per };
      if (!wants(per, lead, g)) { store.games[k] = { ...base, at: new Date(now).toISOString(), plays: [], pass: lead ? `${lead}-goal lead` : "tied", done: true }; changed = true; continue; }
      if (!was) { store.games[k] = { ...base, seen: now, tries: 0, done: false }; changed = true; continue; }
      if (now - was.seen >= NHL_WAIT) ready.push({ g, as, hs, per, k, was, base });
    }
  }
  if (ready.length) {
    let events = [];
    try { events = await oddsGet(`https://api.the-odds-api.com/v4/sports/${sp.oddsapi}/events?apiKey=${env.ODDS_API_KEY}`, spent); } catch (e) { console.log(`nhl events: ${e.message}`); }
    for (const { g, as, hs, per, k, was, base } of ready) {
      const miss = (why) => { const tries = (was.tries || 0) + 1; store.games[k] = { ...base, seen: was.seen, tries, plays: [], pass: why, done: tries >= NHL_TRIES }; changed = true; };
      const ev = (Array.isArray(events) ? events : []).filter((e) => nrm(e.home_team) === nrm(g.hfull) && nrm(e.away_team) === nrm(g.afull))
        .sort((x, y) => Math.abs(Date.parse(x.commence_time) - Date.parse(g.st)) - Math.abs(Date.parse(y.commence_time) - Date.parse(g.st)))[0];
      if (!ev) { miss("no live odds found"); continue; }
      let odds;
      try { odds = await oddsGet(`https://api.the-odds-api.com/v4/sports/${sp.oddsapi}/events/${ev.id}/odds?apiKey=${env.ODDS_API_KEY}&regions=us,us2&markets=${Math.abs(as - hs) === 2 ? "team_totals" : "totals"}&oddsFormat=american`, spent); }
      catch (e) { console.log(`nhl odds ${g.id}: ${e.message}`); miss("live odds failed"); continue; }
      const r = nhlCall(sp.rules, g, as, hs, per, odds, was.seen);
      if (r.retry) { miss(r.retry); continue; }
      store.games[k] = { ...base, at: new Date(now).toISOString(), plays: r.play ? [r.play] : [], pass: r.pass || null, done: true };
      changed = true;
      if (r.play) msgs.push(nhlText(g, as, hs, per, r.play));
    }
  }
  return { msgs, changed };
}

async function halftimeScan(env) {
  if (!env.ODDS_API_KEY || !env.PREMIUM_TOKEN) return;
  const feedR = await premiumGet(env, "second_half/halftime_feed.json"), feed = feedR.data;
  if (!feed || !feed.sports) return;
  const now = Date.now(), et = etParts(), path = `halftime/${et.day}.json`;
  let storeR = await premiumGet(env, path), store = storeR.data || { day: et.day, games: {} };
  const msgs = [];
  let changed = false;
  const spent = { used: 0, calls: 0, remaining: null };
  // the morning watch list, once a day from 10 AM ET
  if (!store.watch_sent && et.hour >= 10) {
    const lines = [`📋 Halftime watch list, ${et.day}`];
    for (const [key, sp] of Object.entries(feed.sports)) {
      if (sp.kind === "nhl") continue;   // hockey has its own messages (nhlScan)
      const rules = sp.rules || [];
      if (!rules.length) { lines.push(`\n${sp.label}: no proven angle, nothing to watch`); continue; }
      const tagged = htTagged(sp, now, et.day);
      const listRules = rules.filter((r) => r.kind === "list"), anyRules = rules.filter((r) => r.kind === "any");
      const todays = (sp.games || []).filter((g) => g.d === et.day || g.st && Date.parse(g.st) > now - 3600e3);
      const hits = [];
      for (const g of todays) for (const x of g.spots || []) {
        if (!listRules.some((r) => r.list === x.list)) continue;
        const side = /back/.test(x.list) ? (x.team === g.home ? "home" : "away") : /fade/.test(x.list) ? (x.team === g.home ? "away" : "home") : null;
        const need = side ? `${side === "home" ? g.hn : g.an} 2H better than ${sgn(side === "home" ? g.base : -g.base)}` : (/over/.test(x.list) ? `2H total below ${g.btot}` : `2H total above ${g.btot}`);
        hits.push(`• ${g.an} @ ${g.hn}, ${g.st ? etTime(g.st) : ""}: ${listRules.find((r) => r.list === x.list).name} → PLAY only if ${need}`);
      }
      lines.push(`\n${sp.label} (${todays.length} games)`);
      lines.push(...(hits.length ? hits : ["• no list spots today"]));
      lines.push(...tagged);
      if (anyRules.length) lines.push(`Every game: ${anyRules.map((r) => r.name).join(", ")}`);
    }
    lines.push("\nI'll send a message at the half only when there's a bet.");
    msgs.push(lines.join("\n"));
    store.watch_sent = true; changed = true;
  }
  const mine = [];   // hockey: Chris's own chat
  for (const [key, sp] of Object.entries(feed.sports)) {
    if (sp.kind === "nhl") {
      try { const r = await nhlScan(env, sp, store, spent, now, et.hour); mine.push(...r.msgs); changed = changed || r.changed; } catch (e) { console.log(`nhl: ${e.message}`); }
      continue;
    }
    if (!(sp.rules || []).length) continue;   // no proven angle (NFL today): no calls, no credits, no PASS noise
    const open = (sp.games || []).filter((g) => g.st && Date.parse(g.st) < now && Date.parse(g.st) > now - 5 * 3600e3 && !(store.games[g.id] && store.games[g.id].done));
    if (!open.length) continue;
    const days = [...new Set(open.map((g) => g.d.replace(/-/g, "")))];
    const half = [];
    for (const d of days) {
      let sb;
      try { sb = await (await fetch(`${ESPN_BASE}${sp.espn}/scoreboard?dates=${d}&limit=500${ESPN_GROUPS[sp.espn] || ""}`)).json(); } catch (e) { console.log(`halftime espn ${key}: ${e.message}`); continue; }
      for (const ev of sb.events || []) {
        const c = (ev.competitions || [])[0]; if (!c || (c.status && c.status.type && c.status.type.name) !== "STATUS_HALFTIME") continue;
        const H = (c.competitors || []).find((x) => x.homeAway === "home"), A = (c.competitors || []).find((x) => x.homeAway === "away");
        if (!H || !A) continue;
        const hit = (t, full, short) => [t.displayName, t.location, t.shortDisplayName, t.name].some((v) => nrm(v) && (nrm(v) === nrm(full) || nrm(v) === nrm(short)));
        const g = open.find((g) => hit(H.team || {}, g.hfull, g.hn) && hit(A.team || {}, g.afull, g.an))
          || open.find((g) => hit(H.team || {}, g.afull, g.an) && hit(A.team || {}, g.hfull, g.hn));   // a neutral site listed the other way
        if (g) half.push({ g, hs: Number(H.score) || 0, as: Number(A.score) || 0, flip: !hit(H.team || {}, g.hfull, g.hn) });
      }
    }
    if (!half.length) continue;
    let events = [];
    try { events = await oddsGet(`https://api.the-odds-api.com/v4/sports/${sp.oddsapi}/events?apiKey=${env.ODDS_API_KEY}`, spent); } catch (e) { console.log(`halftime events ${key}: ${e.message}`); continue; }
    for (const h of half) {
      const g = h.g, hs = h.flip ? h.as : h.hs, as = h.flip ? h.hs : h.as;
      const ev = (Array.isArray(events) ? events : []).find((e) => nrm(e.home_team) === nrm(g.hfull) && nrm(e.away_team) === nrm(g.afull))
        || (Array.isArray(events) ? events : []).find((e) => (nrm(e.home_team).includes(nrm(g.hn)) && nrm(e.away_team).includes(nrm(g.an))));
      if (!ev) { console.log(`halftime: no odds event for ${g.id}`); continue; }
      let odds;
      try { odds = await oddsGet(`https://api.the-odds-api.com/v4/sports/${sp.oddsapi}/events/${ev.id}/odds?apiKey=${env.ODDS_API_KEY}&regions=us,us2&markets=spreads,totals,spreads_h2,totals_h2&oddsFormat=american`, spent); }
      catch (e) { console.log(`halftime odds ${g.id}: ${e.message}`); continue; }
      odds.home_team = ev.home_team;
      const { best, n, all } = htBest(odds, g, as, hs);
      if (!n) continue;   // no live line yet: try again next scan
      const was = store.games[g.id] || {}, tries = (was.tries || 0) + 1;
      if (!best.home && !best.over && tries < 3) {   // no two books agree yet: two more looks before it's a pass
        store.games[g.id] = { sport: key, label: `${g.an} @ ${g.hn}`, tries, done: false }; changed = true; continue;
      }
      const call = htCall(sp, g, best, as, hs);
      store.games[g.id] = { sport: key, label: `${g.an} @ ${g.hn}`, at: new Date().toISOString(), score: [as, hs], base: g.base, btot: g.btot,
        best, all, edges: call.edges, plays: call.plays, pass: call.pass, done: true };
      changed = true;
      const head = `${sp.label} · ${g.an} ${as}, ${g.hn} ${hs} at the half`;
      if (call.plays.length) {
        // Second Wind (Chris, Dec 30): the outlier and line-move plays' name; the rest are just BET
        const wind = call.plays.some((p) => p.wind);
        msgs.push(`${call.plays.some((p) => p.stack) ? "🧱 THE STACK" : wind ? "🏃 SECOND WIND" : "✅ BET"} · ${head}\n` + call.plays.map((p) =>
          `BET 1 UNIT: ${p.ticket.replace(" full game (live)", "")} or better, on the live full-game line\nIf your book has a 2nd half line: ${p.bet} (${pr(p.price)}) or better\nConsensus: ${p.books} of ${p.of} books (${p.at.slice(0, 4).join(", ")})\nWhy: ${p.edge > 0 ? `${p.edge} points better than expected` : p.stack ? "the signals agree" : "the number held"}. ${p.rules.join("; ")}${p.says || ""}`).join("\n\n"));
      }   // a pass is saved but never sent (Chris, Dec 30: "I don't want my Telegram to be filled with passes")
    }
  }
  if (spent.calls) {   // the day's credit count (Chris, Dec 20): every Odds API call this feature made, by sport too
    const c = store.credits || (store.credits = { used: 0, calls: 0, remaining: null });
    c.used += spent.used; c.calls += spent.calls; if (spent.remaining != null) c.remaining = spent.remaining;
    changed = true;
  }
  if (changed) {
    try { await premiumPut(env, path, store, storeR.sha, `Halftime plays ${et.day}`); }
    catch (e) {   // a refresh pushed in between: read again and merge ours in
      console.log(`halftime save: ${e.message}`);
      const again = await premiumGet(env, path), cur = again.data || { day: et.day, games: {} };
      Object.assign(cur.games, store.games); if (store.watch_sent) cur.watch_sent = true;
      if (spent.calls) { const c = cur.credits || (cur.credits = { used: 0, calls: 0, remaining: null });
        c.used += spent.used; c.calls += spent.calls; if (spent.remaining != null) c.remaining = spent.remaining; }
      await premiumPut(env, path, cur, again.sha, `Halftime plays ${et.day}`);
    }
  }
  if (msgs.length) await tgSend(env, msgs.join("\n\n---\n\n"), "plays");
  if (mine.length) await tgSend(env, mine.join("\n\n---\n\n"));
}

// ---- The bets, recapped (Chris, Dec 31: "a recap each night of the bets and first thing in the morning too... yesterday,
// last 3 days") ---- Every bet the bot sent, graded by the refresh (second_half/halftime_results.json). Night: once the
// day's games are over and graded, or 12:30 AM ET with what's in so far. Morning: 6:45 AM ET, yesterday in full. Each
// goes once (the private repo's halftime/recap.json), to config/telegram.json recap_chat (Chris's own chat); the morning one to the plays group too.
// recap:start
function rcDay(day, n) { const d = new Date(`${day}T12:00:00Z`); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); }
function rcName(day) { return new Date(`${day}T12:00:00Z`).toLocaleDateString("en-US", { timeZone: "UTC", weekday: "short", month: "short", day: "numeric" }); }
function rcOf(p) { return /^\d{4}-\d\d-\d\d\|/.test(String(p.id || "")) ? p.id.slice(0, 10) : p.day; }   // the game's own day, so a half after midnight stays with its night
function rcTally(xs) {
  const w = xs.filter((p) => p.res === "W").length, l = xs.filter((p) => p.res === "L").length, t = xs.filter((p) => p.res === "P").length;
  if (!(w + l + t)) return null;
  const u = Math.round(xs.reduce((n, p) => n + (p.res ? Number(p.u) || 0 : 0), 0) * 100) / 100;
  return `${w + l ? Math.round(100 * w / (w + l)) : 0}% (${w}-${l}${t ? `-${t}` : ""}), ${u > 0 ? "+" : ""}${u.toFixed(2)} units`;
}
// the graded plays plus any the refresh hasn't read yet (sent, still playing)
function rcAll(results, stores) {
  const rows = (results && results.plays) || [], key = (p) => `${p.id}|${p.side}|${p.market}`, seen = new Set(rows.map(key));
  const plays = rows.filter((p) => !p.no_cons);   // no shared line that week: never graded
  for (const st of stores) for (const [id, g] of Object.entries((st && st.games) || {})) for (const p of g.plays || []) {
    const x = { ...p, id, sport: g.sport, game: g.label, at: g.at, day: st.day };
    if (!seen.has(key(x))) { seen.add(key(x)); plays.push(x); }
  }
  return plays;
}
function rcText(all, day, night, names) {
  const mine = all.filter((p) => rcOf(p) === day).sort((a, b) => String(a.at || "").localeCompare(String(b.at || "")));
  const since = (n) => all.filter((p) => rcOf(p) > rcDay(day, -n) && rcOf(p) <= day), upTo = all.filter((p) => rcOf(p) <= day);
  const out = [`${night ? "🌙 Tonight's bets" : "☀️ Yesterday's bets"}, ${rcName(day)}`], open = mine.filter((p) => !p.res).length;
  if (!mine.length) out.push("No bets.");
  else {
    out.push(rcTally(mine) || "Nothing graded yet");
    if (open) out.push(`${open} still to be graded`);
    out.push("");
    for (const p of mine) {
      const u = Number(p.u) || 0;
      out.push(`${{ W: "✅", L: "❌", P: "➖" }[p.res] || "⏳"}${p.wind ? "🏃" : ""} ${names[p.sport] || p.sport} · ${p.game}: ${p.bet} (${p.price > 0 ? "+" : ""}${p.price})${p.res ? ` ${u > 0 ? "+" : ""}${u.toFixed(2)}u` : ""}`);
    }
  }
  const row = (name, xs) => { const t = rcTally(xs); if (t) out.push(`${name}: ${t}`); };
  out.push("", "THE RUNNING RECORD");
  row("Last 3 days", since(3)); row("Last 7 days", since(7)); row("All bets since Dec 20", upTo);
  const wk = since(7);
  if (rcTally(wk)) {
    out.push("", "LAST 7 DAYS BY BET");
    row("Spreads", wk.filter((p) => p.market === "side")); row("Overs", wk.filter((p) => p.market === "over")); row("Unders", wk.filter((p) => p.market === "under"));
    row("🧱 The Stack", wk.filter((p) => p.stack));
    row("🏃 Second Wind", wk.filter((p) => p.wind));
    row("🏒 NHL before the game", wk.filter((p) => p.market === "pre"));
    out.push("", "LAST 7 DAYS BY SPORT");
    for (const k of [...new Set(wk.map((p) => p.sport))]) row(names[k] || k, wk.filter((p) => p.sport === k));
  }
  return out.join("\n");
}
// what's due: {kind, day} or null. min: minutes into the Eastern day
function rcDue(today, min, sent) {
  const yest = rcDay(today, -1);
  if (min >= 405 && min < 600) return sent.morning === yest ? null : { kind: "morning", day: yest };
  const day = min < 180 ? yest : min >= 1260 ? today : null;
  return !day || sent.night === day ? null : { kind: "night", day };
}
// recap:end
async function betsRecap(env) {
  if (!env.PREMIUM_TOKEN) return;
  const et = etParts(), min = et.hour * 60 + et.minute;
  if (min >= 600 && min < 1260 || min >= 180 && min < 405) return;   // nothing is due: no reads
  const r = await premiumGet(env, "halftime/recap.json"), sent = r.data || {}, due = rcDue(et.day, min, sent);
  if (!due) return;
  const night = due.kind === "night";
  const [results, feed, a, b] = (await Promise.all([premiumGet(env, "second_half/halftime_results.json"), premiumGet(env, "second_half/halftime_feed.json"),
    premiumGet(env, `halftime/${due.day}.json`), premiumGet(env, `halftime/${rcDay(due.day, 1)}.json`)])).map((x) => x.data);
  const all = rcAll(results, [a, b]), sports = (feed && feed.sports) || {};
  if (night && !(min >= 30 && min < 180)) {   // before 12:30 AM only once every game is over and every bet is graded
    const now = Date.now();
    if (Object.values(sports).some((sp) => (sp.games || []).some((g) => g.d === due.day && g.st && Date.parse(g.st) > now - 3 * 3600e3))) return;
    if (all.some((p) => rcOf(p) === due.day && !p.res)) return;
  }
  const names = { nba: "NBA", ncaab: "NCAAB", nfl: "NFL", ncaaf: "NCAAF", wnba: "WNBA", nhl: "NHL" };
  sent[due.kind] = due.day;
  await premiumPut(env, "halftime/recap.json", sent, r.sha, `Bets recap ${due.kind} ${due.day}`);   // saved first: a second run at the same moment fails here, so it never goes twice
  const text = rcText(all, due.day, night, names);
  await tgSend(env, text, "recap");
  if (!night) await tgSend(env, text, "plays");   // the group gets the morning one only (Chris, Dec 31)
}

// ---- Supabase backups (Chris, Dec 20): Supabase's free plan keeps no backups, so once a day the Worker saves every
// profiles row and every account's Auth record (email, sign-in method, dates, user metadata: rtyb_prefs, rtyb_news;
// never a password, which the API doesn't return) to the private repo's backups/supabase/{day}.json, keeps the last 30
// days, and pings Chris on Telegram when one fails. Checked on the first run of each hour (the */10 cron); written once a
// day from 4 AM ET. Restore: HANDOFF.md "Supabase backups".
const BACKUP_DIR = "backups/supabase", BACKUP_KEEP = 30;
async function supabaseBackup(env, force) {
  if (!env.SUPABASE_SECRET_KEY || !env.PREMIUM_TOKEN) return { ok: false, detail: "SUPABASE_SECRET_KEY or PREMIUM_TOKEN isn't set" };
  const et = etParts(), path = `${BACKUP_DIR}/${et.day}.json`;
  if (!force && (et.hour < 4 || et.minute >= 10)) return { ok: true, skipped: true };
  const have = await premiumGet(env, path);
  if (have.sha && !force) return { ok: true, skipped: true };
  const h = { "apikey": sbKey(env), "Authorization": `Bearer ${sbKey(env)}` };
  const profiles = [];
  for (let from = 0; ; from += 1000) {
    const r = await fetch(`${SUPABASE_URL}/rest/v1/profiles?select=*`, { headers: { ...h, "Range-Unit": "items", "Range": `${from}-${from + 999}` } });
    if (!r.ok) throw new Error(`profiles ${r.status}: ${(await r.text()).slice(0, 160)}`);
    const page = await r.json(); profiles.push(...page);
    if (page.length < 1000) break;
  }
  const users = [];
  for (let p = 1; p <= 100; p++) {
    const r = await fetch(`${SUPABASE_URL}/auth/v1/admin/users?page=${p}&per_page=1000`, { headers: h });
    if (!r.ok) throw new Error(`auth users ${r.status}: ${(await r.text()).slice(0, 160)}`);
    const page = (await r.json()).users || [];
    for (const u of page) users.push({ id: u.id, email: u.email, phone: u.phone || null, created_at: u.created_at,
      last_sign_in_at: u.last_sign_in_at, email_confirmed_at: u.email_confirmed_at || null, banned_until: u.banned_until || null,
      app_metadata: u.app_metadata || {}, user_metadata: u.user_metadata || {},
      identities: (u.identities || []).map((i) => ({ provider: i.provider, created_at: i.created_at, email: (i.identity_data || {}).email || null })) });
    if (page.length < 1000) break;
  }
  if (!users.length) throw new Error("Supabase returned no accounts; not saving an empty backup");
  const doc = { at: new Date().toISOString(), day: et.day, counts: { profiles: profiles.length, users: users.length }, profiles, users };
  await premiumPut(env, path, doc, have.sha, `Supabase backup ${et.day} (${users.length} accounts)`);
  // keep the last BACKUP_KEEP days
  try {
    const lr = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/${BACKUP_DIR}?ref=main`, { headers: {
      "Authorization": `Bearer ${ptoken(env)}`, "Accept": "application/vnd.github+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
    if (lr.ok) {
      const files = (await lr.json()).filter((f) => /^\d{4}-\d{2}-\d{2}\.json$/.test(f.name)).sort((a, b) => a.name < b.name ? 1 : -1);
      for (const f of files.slice(BACKUP_KEEP)) {
        await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/${f.path}`, { method: "DELETE", headers: {
          "Authorization": `Bearer ${ptoken(env)}`, "Accept": "application/vnd.github+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" },
          body: JSON.stringify({ message: `Drop the old Supabase backup ${f.name}`, sha: f.sha, branch: "main" }) });
      }
    }
  } catch (e) { console.log(`backup prune: ${e.message}`); }
  return { ok: true, day: et.day, counts: doc.counts };
}

async function premiumH2h(request, env) {
  let body = {};
  try { body = await request.json(); } catch { body = {}; }
  const path = String(body.path || "");
  if (!H2H_PATH_RE.test(path)) return json({ ok: false, error: "Bad path" }, 400);
  const user = await memberFromToken(env, request);
  if (!user) return json({ ok: false, error: "Sign in again" }, 401);
  const p = await profileOf(env, user.id);
  if (!p || p.plan !== "premium") return json({ ok: false, error: "Premium only" }, 403);
  if (!env.PREMIUM_TOKEN) return json({ ok: false, error: "Not set up" }, 503);
  const url = `https://api.github.com/repos/${PREMIUM_REPO}/contents/h2h/${path}.json?ref=main`;
  const cache = caches.default, key = new Request(`https://premium.cache/h2h/${path}`);
  let r = await cache.match(key);
  if (!r) {
    const g = await fetch(url, { headers: {
      "Authorization": `Bearer ${String(env.PREMIUM_TOKEN).replace(/\s+/g, "")}`,
      "Accept": "application/vnd.github.raw+json", "User-Agent": "rtyb-admin-worker",
      "X-GitHub-Api-Version": "2022-11-28" } });
    if (g.status === 404) return json({ ok: true, items: {} });
    if (!g.ok) throw new Error(`GitHub ${g.status}`);
    r = new Response(await g.text(), { headers: { "Content-Type": "application/json", "Cache-Control": "max-age=60" } });
    await cache.put(key, r.clone());
  }
  const doc = await r.json();
  return json({ ok: true, items: doc.items || {}, html: doc.html || null });
}

async function profileOf(env, id) {
  const r = await fetch(`${SUPABASE_URL}/rest/v1/profiles?select=*&id=eq.${id}`, { headers: { "apikey": sbKey(env) } });
  if (!r.ok) throw new Error(`Supabase ${r.status}`);
  return (await r.json())[0] || null;
}

async function stripe(env, method, path, form) {
  const body = form ? new URLSearchParams(form).toString() : undefined;
  const r = await fetch(`https://api.stripe.com/v1/${path}`, {
    method,
    headers: { "Authorization": `Bearer ${String(env.STRIPE_SECRET_KEY || "").replace(/\s+/g, "")}`,
      ...(body ? { "Content-Type": "application/x-www-form-urlencoded" } : {}) },
    body,
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new Error(`Stripe ${r.status}: ${(j.error && j.error.message) || ""}`.slice(0, 200));
  return j;
}

// The subscription as the account page shows it
function subSummary(sub) {
  const item = sub.items && sub.items.data && sub.items.data[0];
  const price = item && item.price;
  const end = (item && item.current_period_end) || sub.current_period_end;
  const pm = sub.default_payment_method && typeof sub.default_payment_method === "object" ? sub.default_payment_method : null;
  return {
    status: sub.status || null,
    interval: (price && price.recurring && price.recurring.interval) || null,
    amount: price && Number.isFinite(price.unit_amount) ? price.unit_amount / 100 : null,
    current_period_end: end ? new Date(end * 1000).toISOString() : null,
    cancel_at_period_end: !!(sub.cancel_at_period_end || sub.cancel_at),
    card: pm && pm.card ? { brand: pm.card.brand || "", last4: pm.card.last4 || "" } : null,
  };
}

async function accountRoute(request, env, path) {
  const user = await memberFromToken(env, request);
  if (!user) return json({ ok: false, error: "Sign in again" }, 401);
  let body = {};
  try { body = await request.json(); } catch { body = {}; }
  const p = await profileOf(env, user.id);
  if (!p) return json({ ok: false, error: "No profile yet" }, 404);
  if (path === "/account/summary") {
    let sub = null;
    if (p.stripe_subscription_id && env.STRIPE_SECRET_KEY) {
      try {
        sub = subSummary(await stripe(env, "GET",
          `subscriptions/${encodeURIComponent(p.stripe_subscription_id)}?expand[]=default_payment_method`));
        // Payment Links usually keep the card on the customer, not the subscription: look there too
        if (!sub.card && p.stripe_customer_id) {
          const c = await stripe(env, "GET",
            `customers/${encodeURIComponent(p.stripe_customer_id)}?expand[]=invoice_settings.default_payment_method`);
          let pm = c.invoice_settings && c.invoice_settings.default_payment_method;
          if (!pm || typeof pm !== "object") {
            const list = await stripe(env, "GET", `customers/${encodeURIComponent(p.stripe_customer_id)}/payment_methods?type=card&limit=1`);
            pm = list.data && list.data[0];
          }
          if (pm && pm.card) sub.card = { brand: pm.card.brand || "", last4: pm.card.last4 || "" };
        }
      } catch (e) { console.log(`account: ${e.message}`); }
    }
    return json({ ok: true, plan: p.plan || "free", billing_interval: p.billing_interval || null,
      current_period_end: p.current_period_end || null, subscription_status: p.subscription_status || null,
      has_billing: !!p.stripe_customer_id, sub });
  }
  // /account/portal
  if (!p.stripe_customer_id || !env.STRIPE_SECRET_KEY) return json({ ok: false, error: "No billing account yet" }, 404);
  let ret;
  try { ret = new URL(String(body.return_url || "")); } catch { ret = null; }
  if (!ret || ret.protocol !== "https:" || !RETURN_HOSTS.includes(ret.hostname)) ret = new URL("https://runtoyourbets.com/account/");
  const form = { customer: p.stripe_customer_id, return_url: ret.toString() };
  const sid = p.stripe_subscription_id;
  if (sid && body.flow === "cancel") {
    Object.assign(form, { "flow_data[type]": "subscription_cancel", "flow_data[subscription_cancel][subscription]": sid,
      "flow_data[after_completion][type]": "redirect", "flow_data[after_completion][redirect][return_url]": ret.toString() });
  } else if (sid && body.flow === "switch") {
    Object.assign(form, { "flow_data[type]": "subscription_update", "flow_data[subscription_update][subscription]": sid });
  }
  try {
    return json({ ok: true, url: (await stripe(env, "POST", "billing_portal/sessions", form)).url });
  } catch (e) {
    console.log(`account portal (${body.flow || "manage"}): ${e.message}`);
    if (!form["flow_data[type]"]) return json({ ok: false, error: "Billing is unavailable right now" }, 502);
    // the portal may not allow that flow (Stripe settings): open the main billing page instead
    try {
      return json({ ok: true, url: (await stripe(env, "POST", "billing_portal/sessions",
        { customer: p.stripe_customer_id, return_url: ret.toString() })).url, fallback: true });
    } catch (e2) { return json({ ok: false, error: "Billing is unavailable right now" }, 502); }
  }
}

// --- Admin password lockout (Dec 4): public.admin_lockouts (supabase/admin_lockouts.sql).
// Any Supabase error leaves the admin usable (never locks Chris out because of a hiccup).
const ADMIN_MAX_FAILS = 3, ADMIN_LOCK_MIN = 15;

async function adminLock(env, request) {
  const ip = request.headers.get("CF-Connecting-IP") || "unknown";
  const out = { ip, fails: 0, locked: false, minutes: 0 };
  if (!env.SUPABASE_SECRET_KEY) return out;
  try {
    const r = await fetch(`${SUPABASE_URL}/rest/v1/admin_lockouts?ip=eq.${encodeURIComponent(ip)}&select=fails,locked_until`,
      { headers: { "apikey": sbKey(env) } });
    const row = r.ok ? (await r.json())[0] : null;
    if (row) {
      const until = row.locked_until ? Date.parse(row.locked_until) : 0;
      if (until > Date.now()) return { ...out, fails: row.fails, locked: true, minutes: Math.ceil((until - Date.now()) / 60000) };
      out.fails = until ? 0 : row.fails;   // a lockout that ran out starts the count over
    }
  } catch (e) { console.log(`admin lock: ${e.message}`); }
  return out;
}

async function adminFail(env, lock) {
  const fails = lock.fails + 1, locked = fails >= ADMIN_MAX_FAILS;
  if (env.SUPABASE_SECRET_KEY) {
    try {
      await fetch(`${SUPABASE_URL}/rest/v1/admin_lockouts`, { method: "POST",
        headers: { "apikey": sbKey(env), "Content-Type": "application/json", "Prefer": "resolution=merge-duplicates,return=minimal" },
        body: JSON.stringify({ ip: lock.ip, fails: locked ? 0 : fails, updated_at: new Date().toISOString(),
          locked_until: locked ? new Date(Date.now() + ADMIN_LOCK_MIN * 60000).toISOString() : null }) });
      if (locked) console.log(`admin: ${lock.ip} locked out for ${ADMIN_LOCK_MIN} min after ${ADMIN_MAX_FAILS} wrong passwords`);
    } catch (e) { console.log(`admin fail: ${e.message}`); }
  }
  return { locked, left: Math.max(0, ADMIN_MAX_FAILS - fails) };
}

async function adminClear(env, lock) {
  try {
    await fetch(`${SUPABASE_URL}/rest/v1/admin_lockouts?ip=eq.${encodeURIComponent(lock.ip)}`,
      { method: "DELETE", headers: { "apikey": sbKey(env), "Prefer": "return=minimal" } });
  } catch (e) { /* the count clears on its own after the next lockout */ }
}

// --- Shared-login limit (Dec 4): an account is signed in on at most DEVICE_LIMIT devices (default 2).
// Every page (access.js) checks in with its device id, at most every few minutes. A device the
// account already knows: still in, last_seen updated. A device that just signed in (fresh): added,
// and the least recently used beyond the limit are dropped. A device that was dropped: told to sign
// out. Table public.device_sessions (supabase/device_sessions.sql); RLS on, no policies.
const DEVICE_RE = /^[A-Za-z0-9_-]{8,64}$/;

async function deviceCheckIn(env, user, body) {
  const device = String((body && body.device) || "");
  if (!DEVICE_RE.test(device)) return { ok: false, status: 400, detail: "Bad device id" };
  const limit = Math.max(1, parseInt(env.DEVICE_LIMIT || "2", 10) || 2);
  const h = { "apikey": sbKey(env), "Content-Type": "application/json" };
  const base = `${SUPABASE_URL}/rest/v1/device_sessions`;
  const r = await fetch(`${base}?select=device_id,last_seen&user_id=eq.${user.id}&order=last_seen.desc`, { headers: h });
  if (!r.ok) return { ok: false, status: 502, detail: `Supabase ${r.status}` };
  const rows = await r.json();
  const now = new Date().toISOString();
  const label = String((body && body.label) || "").slice(0, 60) || null;
  if (rows.some((x) => x.device_id === device)) {
    await fetch(`${base}?user_id=eq.${user.id}&device_id=eq.${encodeURIComponent(device)}`,
      { method: "PATCH", headers: { ...h, "Prefer": "return=minimal" }, body: JSON.stringify({ last_seen: now }) });
    return { ok: true, active: true };
  }
  if (!body.fresh) return { ok: true, active: false };   // dropped by a newer sign-in elsewhere
  const ins = await fetch(base, { method: "POST", headers: { ...h, "Prefer": "return=minimal,resolution=merge-duplicates" },
    body: JSON.stringify({ user_id: user.id, device_id: device, label, last_seen: now }) });
  if (!ins.ok) return { ok: false, status: 502, detail: `Supabase ${ins.status}` };
  const drop = rows.slice(Math.max(0, limit - 1));   // keep the newest limit-1 others, plus this one
  for (const x of drop) {
    await fetch(`${base}?user_id=eq.${user.id}&device_id=eq.${encodeURIComponent(x.device_id)}`,
      { method: "DELETE", headers: { ...h, "Prefer": "return=minimal" } });
  }
  if (drop.length) console.log(`devices: ${user.id} signed in on a new device; ${drop.length} older signed out`);
  return { ok: true, active: true, signed_out: drop.length };
}

// Admin: set a member's status by hand (the Members tab's Free | Premium | Comp pills).
// Comp = Premium access for free: plan "premium", subscription_status "comp" (the Stripe webhook only
// touches rows by their Stripe subscription, so a comp is never overwritten). This never changes a
// Stripe subscription: a paying member set to Free here is still billed until they cancel in Stripe.
async function setMemberStatus(env, body) {
  if (!env.SUPABASE_SECRET_KEY) return { ok: false, status: 500, detail: "SUPABASE_SECRET_KEY isn't set" };
  const id = String((body && body.id) || ""), status = String((body && body.status) || "");
  if (!UUID_RE.test(id)) return { ok: false, status: 400, detail: "Bad member id" };
  if (!["free", "premium", "comp"].includes(status)) return { ok: false, status: 400, detail: "status must be free, premium or comp" };
  const p = await profileOf(env, id);
  if (!p) return { ok: false, status: 404, detail: "No such member" };
  const paying = !!p.stripe_subscription_id && ["active", "trialing", "past_due"].includes(p.subscription_status);
  const fields = status === "free" ? { plan: "free", subscription_status: paying ? p.subscription_status : null }
    : status === "comp" ? { plan: "premium", subscription_status: "comp" }
    : { plan: "premium", subscription_status: paying ? p.subscription_status : "manual" };
  const n = await updateProfiles(env, `id=eq.${id}`, fields);
  console.log(`admin: member ${id} -> ${status} (${n})`);
  return n ? { ok: true } : { ok: false, status: 404, detail: "Nothing changed" };
}

async function deleteMember(env, body) {
  if (!env.SUPABASE_SECRET_KEY) return { ok: false, status: 500, detail: "SUPABASE_SECRET_KEY isn't set" };
  const id = String((body && body.id) || ""), typed = String((body && body.email) || "").trim().toLowerCase();
  if (!UUID_RE.test(id)) return { ok: false, status: 400, detail: "Bad member id" };
  const h = { "apikey": sbKey(env) };   // the same header /members/list uses for Auth admin
  const ur = await fetch(`${SUPABASE_URL}/auth/v1/admin/users/${id}`, { headers: h });
  const user = ur.ok ? await ur.json() : null;
  const p = await profileOf(env, id).catch(() => null);
  if (!user && !p) return { ok: false, status: 404, detail: "No such member" };
  const email = String((user && user.email) || (p && p.email) || "").toLowerCase();
  if (!typed || typed !== email) return { ok: false, status: 400, detail: "Type the member's email exactly to confirm" };
  const paying = p && p.stripe_subscription_id && ACTIVE.includes(p.subscription_status);
  if (paying) {
    if (!(body && body.cancel_stripe)) return { ok: false, status: 409, detail: "This member has a live Stripe subscription. Tick 'Cancel their Stripe subscription' to delete them." };
    if (!env.STRIPE_SECRET_KEY) return { ok: false, status: 500, detail: "STRIPE_SECRET_KEY isn't set" };
    try { await stripe(env, "DELETE", `subscriptions/${encodeURIComponent(p.stripe_subscription_id)}`); }
    catch (e) { if (!/No such subscription|canceled/i.test(String(e.message))) return { ok: false, status: 502, detail: `Stripe didn't cancel the subscription: ${e.message}` }; }
  }
  const rh = { "apikey": sbKey(env), "Prefer": "return=minimal" };
  await fetch(`${SUPABASE_URL}/rest/v1/device_sessions?user_id=eq.${id}`, { method: "DELETE", headers: rh }).catch(() => {});
  if (user) {
    const d = await fetch(`${SUPABASE_URL}/auth/v1/admin/users/${id}`, { method: "DELETE", headers: h });
    if (!d.ok) return { ok: false, status: 502, detail: `Supabase didn't delete the account (${d.status}): ${(await d.text()).slice(0, 160)}` };
  }
  await fetch(`${SUPABASE_URL}/rest/v1/profiles?id=eq.${id}`, { method: "DELETE", headers: rh }).catch(() => {});
  console.log(`admin: deleted member ${id}${paying ? " (Stripe subscription canceled)" : ""}`);
  return { ok: true, canceled: !!paying };
}

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const ACTIVE = ["active", "trialing", "past_due"];   // past_due: Stripe is still retrying the card

async function stripeWebhook(request, env) {
  const raw = await request.text();
  if (!(await stripeSignatureOk(env, raw, request.headers.get("Stripe-Signature")))) {
    return json({ ok: false, error: "Bad signature" }, 400);
  }
  if (!env.SUPABASE_SECRET_KEY) return json({ ok: false, error: "SUPABASE_SECRET_KEY isn't set" }, 500);
  {
    // the key's shape, never the key: length, prefix and the codes of characters a header can't carry
    const k = String(env.SUPABASE_SECRET_KEY).replace(/\s+/g, "");
    const bad = [...k].filter((c) => !/[A-Za-z0-9_.-]/.test(c)).map((c) => c.charCodeAt(0));
    if (bad.length || !k.startsWith("sb_secret_")) {
      console.log(`stripe: SUPABASE_SECRET_KEY looks wrong: length ${k.length}, starts with sb_secret_: ${k.startsWith("sb_secret_")}, ` +
        `other characters: ${bad.length ? [...new Set(bad)].join(",") : "none"}`);
    }
  }
  let event;
  try { event = JSON.parse(raw); } catch { return json({ ok: false, error: "Invalid JSON" }, 400); }
  const o = (event.data && event.data.object) || {};
  try {
    if (event.type === "checkout.session.completed" && o.mode === "subscription") {
      const fields = {
        plan: "premium",
        stripe_customer_id: o.customer || null,
        stripe_subscription_id: o.subscription || null,
        subscription_status: "active",
        billing_interval: o.amount_total >= 5000 ? "year" : "month",   // $99.99 yearly, $9.99 monthly
      };
      if (o.subscription && env.STRIPE_SECRET_KEY) {   // the renewal date and plan from the subscription itself
        try {
          const s2 = subSummary(await stripe(env, "GET", `subscriptions/${encodeURIComponent(o.subscription)}`));
          if (s2.current_period_end) fields.current_period_end = s2.current_period_end;
          if (s2.interval === "month" || s2.interval === "year") fields.billing_interval = s2.interval;
        } catch (e) { console.log(`stripe: checkout ${o.id} subscription lookup: ${e.message}`); }
      }
      const ref = o.client_reference_id || "";
      const email = ((o.customer_details && o.customer_details.email) || o.customer_email || "").toLowerCase();
      let n = UUID_RE.test(ref) ? await updateProfiles(env, `id=eq.${ref}`, fields) : 0;
      if (!n && email) n = await updateProfiles(env, `email=ilike.${encodeURIComponent(email)}`, fields);
      console.log(`stripe: checkout ${o.id} -> ${n} profile(s) premium`);
      if (!n) console.log(`stripe: no member for checkout ${o.id} (ref ${ref || "-"}, ${email || "no email"})`);
    } else if (event.type === "customer.subscription.created" || event.type === "customer.subscription.updated" ||
               event.type === "customer.subscription.deleted") {
      const live = event.type !== "customer.subscription.deleted" && ACTIVE.includes(o.status);
      const item = o.items && o.items.data && o.items.data[0];
      const end = (item && item.current_period_end) || o.current_period_end;
      const fields = {
        plan: live ? "premium" : "free",
        subscription_status: o.status || null,
        current_period_end: end ? new Date(end * 1000).toISOString() : null,
      };
      const interval = item && item.price && item.price.recurring && item.price.recurring.interval;
      if (interval === "month" || interval === "year") fields.billing_interval = interval;
      const n = await updateProfiles(env, `stripe_subscription_id=eq.${encodeURIComponent(o.id)}`, fields);
      console.log(`stripe: ${event.type} ${o.id} (${o.status}) -> ${n} profile(s) ${fields.plan}`);
    }
  } catch (e) {
    console.log(`stripe: ${event.type} failed: ${e.message}`);
    return json({ ok: false, error: "Update failed" }, 500);   // Stripe retries
  }
  return json({ ok: true });
}

// --- member emails (Chris, Dec 4): Welcome, Premium welcome (paid or comp), and a day-5 newsletter nudge ---
// Sent by the 10-minute timer (scheduled), never by a page. Each goes once per member: profiles keeps
// welcome_sent_at, premium_welcome_sent_at and followup_sent_at (supabase/member_emails.sql). Needs the
// RESEND_API_KEY secret; the day-5 email also needs BEEHIIV_API_KEY + BEEHIIV_PUB_ID (it goes only to
// members who aren't on the Running Tab). Missing keys: that email waits, nothing breaks.
const SITE = "https://runtoyourbets.com/";
const MAIL_FROM = "Run To Your Bets <noreply@runtoyourbets.com>";
const MAIL_REPLY = "info@runtoyourbets.com";
const FOLLOWUP_DAYS = 5;
const FOLLOWUP_ON = false;   // Chris, Dec 4: the day-5 Running Tab email waits until the newsletter is set; true turns it on
const MAIL_BATCH = 25;   // per timer run, per email

const E = {   // the email palette (light card, dark header: the same as the sign-in emails)
  page: "#F5F7FA", card: "#FFFFFF", line: "#D5DCE5", soft: "#E6EBF1", ink: "#141B24", muted: "#5A6676",
  dark: "#0B0F15", gold: "#F5C542", purple: "#4B2FB8", lilac: "#EFEAFE", goldTint: "#FBF3D6",
  head: "'Barlow Condensed','Arial Narrow',Arial,sans-serif", body: "'Source Sans 3',Helvetica,Arial,sans-serif",
};
function escMail(t) { return String(t == null ? "" : t).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;"); }
function mailButton(label, href, kind) {
  const bg = kind === "purple" ? E.purple : E.gold, fg = kind === "purple" ? "#FFFFFF" : E.dark;
  return `<table role="presentation" cellpadding="0" cellspacing="0" style="margin:6px 0 4px;"><tr><td style="border-radius:10px;background:${bg};">` +
    `<a href="${href}" style="display:inline-block;padding:15px 28px;font-family:${E.head};font-size:19px;font-weight:700;letter-spacing:0.05em;text-transform:uppercase;color:${fg};text-decoration:none;border-radius:10px;">${label}</a></td></tr></table>`;
}
function mailList(items, tick) {   // a checklist: a colored tick, a bold lead, the rest
  return `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:4px 0 20px;">` + items.map(([b, rest]) =>
    `<tr><td width="30" valign="top" style="padding:7px 0;font-family:${E.body};font-size:17px;line-height:1.4;color:${tick};font-weight:700;">&#10003;</td>` +
    `<td valign="top" style="padding:7px 0;font-family:${E.body};font-size:16px;line-height:1.45;color:${E.ink};"><strong>${b}</strong>${rest ? ` ${rest}` : ""}</td></tr>`).join("") + `</table>`;
}
function mailShell({ preheader, eyebrow, eyebrowColor, title, body, note }) {
  return `<!doctype html><html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="light dark"><title>${escMail(title)}</title></head>
<body style="margin:0;padding:0;background:${E.page};">
<div style="display:none;max-height:0;overflow:hidden;">${escMail(preheader)}</div>
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:${E.page};"><tr><td align="center" style="padding:24px 12px;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="max-width:560px;border-radius:14px;overflow:hidden;background:${E.card};border:1px solid ${E.line};">
<tr><td align="center" style="background:${E.dark};padding:24px 20px 20px;">
<a href="${SITE}" style="text-decoration:none;"><img src="${SITE}assets/email/logo.png" width="176" height="72" alt="RTYB - Run To Your Bets" style="display:block;border:0;width:176px;height:72px;"></a>
</td></tr>
<tr><td style="height:4px;line-height:4px;font-size:0;background:${E.gold};">&nbsp;</td></tr>
<tr><td style="padding:32px 30px 10px;font-family:${E.body};color:${E.ink};">
<p style="margin:0 0 8px;font-family:${E.body};font-size:12px;font-weight:700;letter-spacing:0.16em;text-transform:uppercase;color:${eyebrowColor};">${eyebrow}</p>
<h1 style="margin:0 0 16px;font-family:${E.head};font-size:34px;line-height:1.05;font-weight:700;text-transform:uppercase;color:${E.ink};">${title}</h1>
${body}
<p style="margin:24px 0 0;font-size:14px;line-height:1.5;color:${E.muted};">${note || `Questions? Email <a href="mailto:${MAIL_REPLY}" style="color:${E.purple};">${MAIL_REPLY}</a>.`}</p>
</td></tr>
<tr><td style="padding:24px 30px 26px;font-family:Helvetica,Arial,sans-serif;font-size:12px;line-height:1.6;color:${E.muted};border-top:1px solid ${E.soft};">
Run To Your Bets &middot; <a href="${SITE}" style="color:${E.muted};">runtoyourbets.com</a> &middot; <a href="${SITE}account/" style="color:${E.muted};">Your account</a><br>
21+ only. Gambling problem? Call 1-800-GAMBLER.
</td></tr></table>
</td></tr></table></body></html>`;
}
const P = (t) => `<p style="margin:0 0 18px;font-size:17px;line-height:1.55;color:${E.ink};">${t}</p>`;

function welcomeEmail() {
  const body = P("Thanks for joining Run To Your Bets. We cover the bets that settle first: first period, first quarter, first half and first five innings, across the NHL, NBA, NFL, MLB and college.") +
    P("Your free account unlocks:") +
    mailList([["Free Picks", "every day"], ["More of every list:", "Trends and Streaks go deeper than for guests"], ["Matchups and Odds", "for every game, with the best price marked"]], E.purple) +
    mailButton("See today&rsquo;s Free Picks", `${SITE}picks/`) +
    `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:26px 0 0;"><tr><td style="padding:16px 18px;border-radius:12px;background:${E.goldTint};border:1px solid #E9D48A;font-family:${E.body};font-size:15px;line-height:1.5;color:${E.ink};">` +
    `<strong>Want everything?</strong> Premium adds Premium Picks and Parlays, Due Factor &amp; Day Stats and Season Archives. From $9.99/month, auto-renews, cancel anytime. <a href="${SITE}pricing/" style="color:${E.purple};font-weight:700;">See Premium &rarr;</a></td></tr></table>`;
  return { subject: "You're in. Welcome to Run To Your Bets",
    html: mailShell({ preheader: "Your free account is ready: Free Picks, Trends, Streaks and more.", eyebrow: "Free account", eyebrowColor: E.purple, title: "You&rsquo;re in.", body }),
    text: `You're in. Welcome to Run To Your Bets.\n\nWe cover the bets that settle first: first period, first quarter, first half and first five innings.\n\nYour free account unlocks:\n- Free Picks every day\n- More of every Trends and Streaks list\n- Matchups and Odds for every game\n\nToday's Free Picks: ${SITE}picks/\n\nWant everything? Premium from $9.99/month, auto-renews, cancel anytime: ${SITE}pricing/\n\nQuestions? ${MAIL_REPLY}\n21+ only. Gambling problem? Call 1-800-GAMBLER.` };
}

function premiumEmail(p) {
  const comp = !ACTIVE.includes(p.subscription_status) || !p.stripe_subscription_id;
  const yearly = p.billing_interval === "year";
  const renew = p.current_period_end ? new Date(p.current_period_end).toLocaleDateString("en-US", { month: "short", day: "numeric", year: "numeric", timeZone: "America/New_York" }) : "";
  const planLine = comp
    ? `<strong>Your plan:</strong> Premium, on us. Nothing to pay and nothing renews.`
    : `<strong>Your plan:</strong> Premium ${yearly ? "Yearly, $99.99/year" : "Monthly, $9.99/month"}, auto-renews${renew ? ` on ${renew}` : ""}. Change or cancel anytime from <a href="${SITE}account/#billing" style="color:${E.purple};font-weight:700;">your account page</a>.`;
  const body = P(comp ? "You&rsquo;ve been given Premium on Run To Your Bets. Everything is unlocked." : "Thanks for going Premium, and welcome to the full Run To Your Bets. Everything is unlocked now.") +
    mailList([["Premium Picks and Parlays:", "every pick, every sport"], ["Every Trends and Streaks list,", "in full"], ["Due Factor &amp; Day Stats", ""], ["Season Archives", ""]], "#B8860B") +
    mailButton("See today&rsquo;s Premium Picks", `${SITE}picks/`) +
    `<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="margin:26px 0 0;"><tr><td style="padding:16px 18px;border-radius:12px;background:${E.lilac};border:1px solid #CFC3FA;font-family:${E.body};font-size:15px;line-height:1.5;color:${E.ink};">${planLine}</td></tr></table>`;
  const textPlan = comp ? "Your plan: Premium, on us. Nothing to pay and nothing renews." :
    `Your plan: Premium ${yearly ? "Yearly, $99.99/year" : "Monthly, $9.99/month"}, auto-renews${renew ? ` on ${renew}` : ""}. Change or cancel anytime: ${SITE}account/`;
  return { subject: comp ? "Premium is on, on us" : "Premium is on. Here's everything you just unlocked",
    html: mailShell({ preheader: "Premium Picks, Parlays, every list in full, Due Factor and Season Archives.", eyebrow: "RTYB Premium", eyebrowColor: "#8A5A00", title: "Premium is on.", body }),
    text: `Premium is on.\n\n${comp ? "You've been given Premium on Run To Your Bets." : "Thanks for going Premium."} Everything is unlocked:\n- Premium Picks and Parlays\n- Every Trends and Streaks list, in full\n- Due Factor & Day Stats\n- Season Archives\n\nToday's Premium Picks: ${SITE}picks/\n\n${textPlan}\n\nQuestions? ${MAIL_REPLY}\n21+ only. Gambling problem? Call 1-800-GAMBLER.` };
}

function followupEmail() {
  const body = P("You&rsquo;ve had your Run To Your Bets account for a few days. Thanks for sticking with us.") +
    P("One thing you haven&rsquo;t turned on yet: <strong>the Running Tab</strong>, our free newsletter. Each issue has:") +
    mailList([["Last night&rsquo;s results,", "how the early bets landed"], ["Tonight&rsquo;s best spots", "in the bets that settle first"], ["Streaks worth watching", "before the puck drops or the ball tips"]], E.purple) +
    mailButton("Join the Running Tab, free", `${SITE}#running-tab`, "purple");
  return { subject: "Get the Running Tab in your inbox",
    html: mailShell({ preheader: "Our free newsletter: last night's results, tonight's spots.", eyebrow: "The Running Tab", eyebrowColor: E.purple, title: "One more free thing.", body,
      note: `This is the only reminder we&rsquo;ll send about the newsletter. Questions? Email <a href="mailto:${MAIL_REPLY}" style="color:${E.purple};">${MAIL_REPLY}</a>.` }),
    text: `One more free thing.\n\nYou've had your Run To Your Bets account for a few days. One thing you haven't turned on yet: the Running Tab, our free newsletter: last night's results, tonight's best spots, streaks worth watching.\n\nJoin free: ${SITE}#running-tab\n\nThis is the only reminder we'll send about the newsletter.\n21+ only. Gambling problem? Call 1-800-GAMBLER.` };
}

async function sendMail(env, to, m) {
  const r = await fetch("https://api.resend.com/emails", {
    method: "POST",
    headers: { "Authorization": `Bearer ${String(env.RESEND_API_KEY).replace(/\s+/g, "")}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: MAIL_FROM, to: [to], reply_to: MAIL_REPLY, subject: m.subject, html: m.html, text: m.text }),
  });
  if (!r.ok) throw new Error(`Resend ${r.status}: ${(await r.text()).slice(0, 160)}`);
}

async function onNewsletter(env, email) {   // true / false, or null when Beehiiv can't say (try again next run)
  if (!env.BEEHIIV_API_KEY || !env.BEEHIIV_PUB_ID) return null;
  const r = await fetch(`https://api.beehiiv.com/v2/publications/${encodeURIComponent(env.BEEHIIV_PUB_ID)}/subscriptions/by_email/${encodeURIComponent(email)}`,
    { headers: { "Authorization": `Bearer ${String(env.BEEHIIV_API_KEY).replace(/\s+/g, "")}` } });
  if (r.status === 404) return false;
  if (!r.ok) return null;
  const j = await r.json().catch(() => ({}));
  return !!(j.data && ["active", "validating", "pending"].includes(j.data.status));
}

async function confirmedEmail(env, id) {   // the member's email if they've confirmed it (Supabase Auth), else ""
  const r = await fetch(`${SUPABASE_URL}/auth/v1/admin/users/${id}`, { headers: { "apikey": sbKey(env) } });
  if (!r.ok) return "";
  const u = await r.json();
  return u.email_confirmed_at || u.confirmed_at ? String(u.email || "") : "";
}

async function memberEmails(env) {
  if (!env.RESEND_API_KEY || !env.SUPABASE_SECRET_KEY) return;
  const h = { "apikey": sbKey(env) };
  const q = async (filter) => {
    const r = await fetch(`${SUPABASE_URL}/rest/v1/profiles?select=*&${filter}&limit=${MAIL_BATCH}`, { headers: h });
    if (!r.ok) throw new Error(`profiles ${r.status}: ${(await r.text()).slice(0, 120)}`);
    return r.json();
  };
  const now = () => new Date().toISOString();
  // 1. Premium welcome: anyone Premium (paid, comp or set by hand) who hasn't had it
  for (const p of await q("plan=eq.premium&premium_welcome_sent_at=is.null")) {
    const to = await confirmedEmail(env, p.id); if (!to) continue;
    try {
      await sendMail(env, to, premiumEmail(p));
      await updateProfiles(env, `id=eq.${p.id}`, { premium_welcome_sent_at: now(), welcome_sent_at: p.welcome_sent_at || now() });   // Premium first: no separate free welcome
      console.log(`mail: premium welcome -> ${p.id}`);
    } catch (e) { console.log(`mail: premium welcome ${p.id}: ${e.message}`); }
  }
  // 2. Welcome: confirmed members who haven't had one
  for (const p of await q("welcome_sent_at=is.null")) {
    const to = await confirmedEmail(env, p.id); if (!to) continue;
    try {
      await sendMail(env, to, welcomeEmail());
      await updateProfiles(env, `id=eq.${p.id}`, { welcome_sent_at: now() });
      console.log(`mail: welcome -> ${p.id}`);
    } catch (e) { console.log(`mail: welcome ${p.id}: ${e.message}`); }
  }
  // 3. Day 5: members 5+ days old who aren't on the Running Tab (once; checked with Beehiiv)
  if (!FOLLOWUP_ON || !env.BEEHIIV_API_KEY || !env.BEEHIIV_PUB_ID) return;
  const cutoff = new Date(Date.now() - FOLLOWUP_DAYS * 86400000).toISOString();
  for (const p of await q(`followup_sent_at=is.null&welcome_sent_at=not.is.null&created_at=lt.${encodeURIComponent(cutoff)}`)) {
    const to = await confirmedEmail(env, p.id); if (!to) continue;
    const on = await onNewsletter(env, to);
    if (on === null) continue;
    try {
      if (!on) await sendMail(env, to, followupEmail());
      await updateProfiles(env, `id=eq.${p.id}`, { followup_sent_at: now() });   // on the newsletter already: marked, never sent
      console.log(`mail: day 5 ${on ? "skipped (on the newsletter)" : "sent"} -> ${p.id}`);
    } catch (e) { console.log(`mail: day 5 ${p.id}: ${e.message}`); }
  }
}

// --- the 10-minute timer: start a refresh unless one is already queued or running ---
const REFRESH_WORKFLOW = "refresh.yml";

async function startRefresh(env, behind) {
  // behind: an admin save (the Goalies tab) queues a refresh even while one runs, so it waits and
  // builds with the save instead of the next timer's (only one waits at a time)
  for (const status of behind ? ["queued"] : ["in_progress", "queued"]) {
    const r = await ghRequest(env, `actions/workflows/${REFRESH_WORKFLOW}/runs?status=${status}&per_page=1`);
    if (r.ok && (await r.json()).total_count > 0) {
      console.log(`refresh already ${status}; skipping`);
      return;
    }
  }
  const r = await ghRequest(env, `actions/workflows/${REFRESH_WORKFLOW}/dispatches`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ref: BRANCH }),
  });
  if (r.status !== 204) console.log(`refresh dispatch failed: ${r.status} ${await r.text()}`);
}

export default {
  async scheduled(event, env, ctx) {
    if (event.cron === "*/2 * * * *") {   // Halftime Plays (Chris, Dec 20)
      ctx.waitUntil(halftimeScan(env).catch((e) => console.log(`halftime: ${e.message}`)));
      ctx.waitUntil(betsRecap(env).catch((e) => console.log(`recap: ${e.message}`)));   // night and morning (Dec 31)
      return;
    }
    ctx.waitUntil(startRefresh(env));
    ctx.waitUntil(memberEmails(env).catch((e) => console.log(`mail: ${e.message}`)));
    ctx.waitUntil(supabaseBackup(env).catch(async (e) => {   // Supabase backups (Dec 20): a failure pings Chris
      console.log(`backup: ${e.message}`);
      try { await tgSend(env, `⚠️ The Supabase backup failed: ${e.message}`); } catch (_) {}
    }));   // Welcome, Premium welcome, day 5 (Dec 4)
  },

  async fetch(request, env) {
    if (request.method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS_HEADERS });
    }
    if (request.method !== "POST") {
      return json({ ok: false, error: "Method not allowed" }, 405);
    }
    // Stripe signs its own requests (no admin secret)
    if (new URL(request.url).pathname === "/stripe/webhook") return stripeWebhook(request, env);
    // a member's own account page (their Supabase sign-in, no admin secret)
    {
      const path = new URL(request.url).pathname;
      if (path === "/account/device") {
        try {
          const user = await memberFromToken(env, request);
          if (!user) return json({ ok: false, error: "Sign in again" }, 401);
          let body = {};
          try { body = await request.json(); } catch { body = {}; }
          const r = await deviceCheckIn(env, user, body);
          return r.ok ? json(r) : json({ ok: false, error: r.detail }, r.status);
        } catch (e) { console.log(`devices: ${e.message}`); return json({ ok: false, error: "Unavailable" }, 502); }
      }
      if (path === "/news/join") {
        try { return await newsJoin(request, env); }
        catch (e) { console.log(`news: ${e.message}`); return json({ ok: false, error: "Unavailable" }, 502); }
      }
      if (path === "/premium/file") {
        try { return await premiumFile(request, env); }
        catch (e) { console.log(`premium file: ${e.message}`); return json({ ok: false, error: "Unavailable" }, 502); }
      }
      if (path === "/premium/h2h") {
        try { return await premiumH2h(request, env); }
        catch (e) { console.log(`premium: ${e.message}`); return json({ ok: false, error: "Unavailable" }, 502); }
      }
      if (path === "/account/summary" || path === "/account/portal") {
        try { return await accountRoute(request, env, path); }
        catch (e) { console.log(`account: ${e.message}`); return json({ ok: false, error: "Account is unavailable right now" }, 502); }
      }
    }

    const providedSecret = request.headers.get("X-Admin-Secret") || "";
    // 3 wrong passwords from one connection: locked out 15 minutes (Dec 4). Checked before the
    // password, so a locked connection can't keep guessing; a right password clears the count.
    const lock = await adminLock(env, request);
    if (lock.locked) {
      return json({ ok: false, error: `Too many wrong passwords. Try again in ${lock.minutes} min.`, locked: true }, 429);
    }
    if (!env.ADMIN_SECRET || providedSecret !== env.ADMIN_SECRET) {
      const after = await adminFail(env, lock);
      return json({ ok: false, error: after.locked ? "Too many wrong passwords. Try again in 15 min." : "Unauthorized",
        locked: after.locked, tries_left: after.left }, after.locked ? 429 : 401);
    }
    if (lock.fails) await adminClear(env, lock);

    let body;
    try {
      body = await request.json();
    } catch {
      return json({ ok: false, error: "Invalid JSON body" }, 400);
    }

    const url = new URL(request.url);
    let result;
    switch (url.pathname) {
      case "/matchups/save": {
        const err = validateMatchups(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await saveMatchupsDraft(env, body);
        break;
      }
      case "/matchups/publish": {
        const err = validateMatchups(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await publishMatchups(env, body);
        break;
      }
      case "/matchups/parse": {
        const err = validateParse(body);
        if (err) return json({ ok: false, error: err }, 400);
        const parseResult = await parseMatchupsWithAI(env, body);
        if (parseResult.ok) return json({ ok: true, matchups: parseResult.matchups });
        return json({ ok: false, error: parseResult.detail || "Parse failed", status: parseResult.status }, 502);
      }
      case "/results/save": {
        const err = validateResults(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await saveResultsDraft(env, body);
        break;
      }
      case "/results/publish": {
        const err = validateResults(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await publishResults(env, body);
        break;
      }
      case "/odds/parse": {
        const err = validateSportParse(body);
        if (err) return json({ ok: false, error: err }, 400);
        const parseResult = await parseSportOddsWithAI(env, body);
        if (parseResult.ok) return json({ ok: true, games: parseResult.games });
        return json({ ok: false, error: parseResult.detail || "Parse failed", status: parseResult.status }, 502);
      }
      case "/odds/save": {
        const err = validateOdds(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await saveSportOdds(env, body);
        break;
      }
      case "/settings/save": {
        if (!body || typeof body.bttsSourceBook !== "string" || !/^[a-z0-9]{1,20}$/.test(body.bttsSourceBook)) {
          return json({ ok: false, error: "bttsSourceBook must be a source id or \"consensus\"" }, 400);
        }
        result = await commitJsonFile(env, "data_admin/settings.json", `Admin: BTTS source book ${body.bttsSourceBook}`,
          (current) => ({ ...current, bttsSourceBook: body.bttsSourceBook }));
        break;
      }
      case "/site/get": {
        const got = await getFile(env, SITE_SETTINGS);
        if (!got.ok) { result = got; break; }
        try { return json({ ok: true, settings: JSON.parse(got.text) }); } catch { return json({ ok: false, error: "site_settings.json isn't valid JSON" }, 500); }
      }
      case "/site/save": {
        const clean = validateSite(body);
        if (typeof clean === "string") return json({ ok: false, error: clean }, 400);
        result = await putText(env, SITE_SETTINGS, "Admin: site settings", JSON.stringify(clean, null, 2) + "\n");
        break;
      }
      case "/goalies/save": {
        const clean = validateGoalies(body);
        if (typeof clean === "string") return json({ ok: false, error: clean }, 400);
        result = await putText(env, "data_admin/goalies.json", "Admin: NHL starting goalies", JSON.stringify(clean, null, 2) + "\n");
        if (result && result.ok !== false) await startRefresh(env, true).catch((e) => console.log(`goalies refresh: ${e.message}`));   // live in ~10 minutes, not the next timer's
        break;
      }
      case "/parlaystory/legs": {   // the Parlay Story tab (Chris, Dec 18): today's legs with their numbers, from the private repo
        const g = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/parlays/legs.json?ref=main`, { headers: {
          "Authorization": `Bearer ${String(env.PREMIUM_TOKEN || "").replace(/\s+/g, "")}`,
          "Accept": "application/vnd.github.raw+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
        if (g.status === 404) return json({ ok: true, legs: [] });
        if (!g.ok) return json({ ok: false, error: `GitHub ${g.status}` }, 502);
        return json({ ok: true, ...(await g.json()) });
      }
      case "/parlaystory/get": {
        const day = String(body && body.day || "");
        if (!ISO_DAY.test(day)) return json({ ok: false, error: "day required" }, 400);
        const got = await getFile(env, `${PS_DIR}/${day}.json`);
        if (!got.ok) return json({ ok: true, story: null });
        try { return json({ ok: true, story: JSON.parse(got.text) }); } catch { return json({ ok: true, story: null }); }
      }
      case "/parlaystory/save": {
        const r = await psSave(env, body);
        if (r.ok) return json({ ok: true, story: r.story });
        if (r.status === 400) return json({ ok: false, error: r.detail }, 400);
        result = r;
        break;
      }
      case "/edge/get": {   // RTYB Edge (Chris, Dec 11): tonight's NHL system spots, from the private repo
        const g = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/edge/nhl.json?ref=main`, { headers: {
          "Authorization": `Bearer ${String(env.PREMIUM_TOKEN || "").replace(/\s+/g, "")}`,
          "Accept": "application/vnd.github.raw+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
        if (g.status === 404) return json({ ok: true, spots: [] });
        if (!g.ok) return json({ ok: false, error: `GitHub ${g.status}` }, 502);
        return json({ ok: true, ...(await g.json()) });
      }
      case "/backup/run": {   // Supabase backups (Dec 20): admin's "Back up now"; and the latest backup's day and counts
        if (body.run) { const r = await supabaseBackup(env, true); return json(r, r.ok ? 200 : 500); }
        const lr = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/backups/supabase?ref=main`, { headers: {
          "Authorization": `Bearer ${ptoken(env)}`, "Accept": "application/vnd.github+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
        const files = lr.ok ? (await lr.json()).map((f) => f.name).filter((n) => /^\d{4}-\d{2}-\d{2}\.json$/.test(n)).sort() : [];
        return json({ ok: true, days: files.map((n) => n.slice(0, 10)), latest: files.length ? files[files.length - 1].slice(0, 10) : null });
      }
      case "/halftime/get": {   // Halftime Plays (Chris, Dec 20): a day's calls + the graded results, from the private repo
        const day = /^\d{4}-\d{2}-\d{2}$/.test(String(body.day || "")) ? body.day : etParts().day;
        const [d, r, f] = await Promise.all([premiumGet(env, `halftime/${day}.json`), premiumGet(env, "second_half/halftime_results.json"), premiumGet(env, "second_half/halftime_feed.json")]);
        // the month's credits: the results file sums every day file's `credits` (second_half.halftime_results)
        const rules = {}; Object.entries((f.data && f.data.sports) || {}).forEach(([k, v]) => { rules[k] = { label: v.label, rules: v.rules, games: (v.games || []).length }; });
        return json({ ok: true, day, plays: d.data || { games: {} }, results: r.data, rules, keys: { odds: !!env.ODDS_API_KEY, telegram: !!env.TELEGRAM_BOT_TOKEN } });
      }
      case "/second/get": {   // 2nd Half Spots (Chris, Dec 19): admin only, from the private repo's second_half/{sport}.json
        const sp = String(body.sport || "ncaab").replace(/[^a-z]/g, "");
        const g = await fetch(`https://api.github.com/repos/${PREMIUM_REPO}/contents/second_half/${sp}.json?ref=main`, { headers: {
          "Authorization": `Bearer ${String(env.PREMIUM_TOKEN || "").replace(/\s+/g, "")}`,
          "Accept": "application/vnd.github.raw+json", "User-Agent": "rtyb-admin-worker", "X-GitHub-Api-Version": "2022-11-28" } });
        if (g.status === 404) return json({ ok: true, missing: true });
        if (!g.ok) return json({ ok: false, error: `GitHub ${g.status}` }, 502);
        return json({ ok: true, ...(await g.json()) });
      }
      case "/rib/list": {
        const r = await ribList(env);
        if (r.ok) return json({ ok: true, nights: r.nights });
        result = r;
        break;
      }
      case "/rib/save": {
        const r = await ribSave(env, body);
        if (r.ok) return json({ ok: true, night: r.night });
        if (r.status === 400 || r.status === 404) return json({ ok: false, error: r.detail }, r.status);
        result = r;
        break;
      }
      case "/bestbets/list": {
        const r = await bbList(env);
        if (r.ok) return json({ ok: true, articles: r.articles, ids: r.ids });
        result = r;
        break;
      }
      case "/bestbets/save": {
        const r = await bbSave(env, body);
        if (r.ok) return json({ ok: true, article: r.article });
        if (r.status === 400) return json({ ok: false, error: r.detail }, 400);
        result = r;
        break;
      }
      case "/bestbets/delete":
      case "/recaps/delete": {
        const r = await (url.pathname === "/bestbets/delete" ? bbDelete : rcDelete)(env, body);
        if (r.ok) return json(r);
        if (r.status === 400 || r.status === 409) return json({ ok: false, error: r.detail }, r.status);
        result = r;
        break;
      }
      case "/recaps/list": {
        const r = await rcList(env);
        if (r.ok) return json({ ok: true, recaps: r.recaps });
        result = r;
        break;
      }
      case "/recaps/save": {
        const r = await rcSave(env, body);
        if (r.ok) return json({ ok: true, recap: r.recap });
        if (r.status === 400 || r.status === 409) return json({ ok: false, error: r.detail }, r.status);
        result = r;
        break;
      }
      case "/recaps/image": {
        let r;
        try { r = await rcImage(env, body); }
        catch (e) { return json({ ok: false, error: `Upload error: ${e.message}` }, 502); }
        if (r.ok) return json({ ok: true, v: r.v });
        if (r.status === 400) return json({ ok: false, error: r.detail }, 400);
        result = r;
        break;
      }
      case "/bestbets/image": {
        let r;
        try { r = await bbImage(env, body); }   // Dec 17: an error comes back as a message admin can show, not "Failed to fetch"
        catch (e) { return json({ ok: false, error: `Upload error: ${e.message}` }, 502); }
        if (r.ok) return json({ ok: true, v: r.v });
        if (r.status === 400) return json({ ok: false, error: r.detail }, 400);
        result = r;
        break;
      }
      case "/bestbets/draft": {
        result = await bbDraft(env, body);
        if (!result.ok && result.status === 400) return json({ ok: false, error: result.detail }, 400);
        break;
      }
      case "/bestbets/settings": {
        const clean = bbSettings(body);
        if (typeof clean === "string") return json({ ok: false, error: clean }, 400);
        result = await putText(env, BB_SETTINGS, "Admin: Best Bets settings", JSON.stringify(clean, null, 2) + "\n");
        break;
      }
      case "/books/save": {
        const clean = validateBooks(body);
        if (typeof clean === "string") return json({ ok: false, error: clean }, 400);
        result = await putText(env, "data_admin/books.json", "Admin: sportsbooks", JSON.stringify(clean, null, 2) + "\n");
        break;
      }
      case "/content/list": {
        const listed = await listContent(env);
        if (listed.ok) return json({ ok: true, files: listed.files });
        result = listed;
        break;
      }
      case "/content/save": {
        const err = validateContent(body, true);
        if (err) return json({ ok: false, error: err }, 400);
        result = await putText(env, body.path, `Edit ${body.path.split("/").pop()} (admin)`, body.text);
        break;
      }
      case "/content/redraft": {
        result = await startDraft(env, body);
        if (!result.ok && (result.status === 400 || result.status === 409)) return json({ ok: false, error: result.detail }, result.status);
        break;
      }
      case "/content/publish": {
        const err = validateContent(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await publishContent(env, body);
        break;
      }
      case "/rtyb101/get": {
        const got = await getFile(env, RTYB101);
        if (!got.ok) return json({ ok: true, doc: { pages: {} } });
        try { return json({ ok: true, doc: JSON.parse(got.text) }); } catch { return json({ ok: false, error: "rtyb101.json isn't valid JSON" }, 500); }
      }
      case "/rtyb101/save": {
        result = await saveRtyb101(env, body);
        break;
      }
      case "/definitions/save": {
        const err = validateDefinitions(body);
        if (err) return json({ ok: false, error: err }, 400);
        result = await saveDefinitions(env, body);
        break;
      }
      case "/members/set": {
        const r = await setMemberStatus(env, body);
        if (r.ok) return json({ ok: true });
        return json({ ok: false, error: r.detail }, r.status);
      }
      case "/members/delete": {
        const r = await deleteMember(env, body);
        if (r.ok) return json({ ok: true, canceled: r.canceled });
        return json({ ok: false, error: r.detail }, r.status);
      }
      case "/members/list": {
        const listed = await listMembers(env);
        if (listed.ok) return json({ ok: true, members: listed.members, note: listed.note });
        return json({ ok: false, error: listed.detail }, listed.status);
      }
      case "/definitions/draft": {
        const drafted = await draftDefinitions(env, body);
        if (drafted.ok) return json({ ok: true, drafts: drafted.drafts });
        return json({ ok: false, error: drafted.detail || "Draft failed", status: drafted.status }, drafted.status === 400 ? 400 : 502);
      }
      default:
        return json({ ok: false, error: "Unknown endpoint" }, 404);
    }

    if (result.ok) return json({ ok: true });
    return json({ ok: false, error: result.detail || "GitHub commit failed", status: result.status }, 502);
  },
};
