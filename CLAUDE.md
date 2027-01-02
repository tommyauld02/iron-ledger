# MNTL D&T

MNTL D&T — **D&T** is diet and training, **MNTL** is Tommy's personal
brand. A gym and macro log that runs as a web app on a phone home screen. One HTML
file, no build step, no dependencies. The one server is the food finder's
relay (`relay/`), which holds the AI key so the app needs none.

Started in cowork; it arrived in this repo at build `2026-09-05.19`. The
current build is whatever `BUILD` says in `mntl-dt.html` — do not restate
it here, because a stale number in the first file anyone reads is exactly what
sends someone chasing a phantom.

## The name

The app was **The Iron Ledger** until build `2026-10-21.74`; it was renamed
because the name was taken elsewhere. Use MNTL D&T in everything new — the app,
docs, issues, PRs, branch names, chat. The old name stays in exactly these
places, on purpose, because changing them would cost something real:

- storage keys `iron-ledger-v1` and `iron-ledger-look` — renaming strands
  every log already on a phone
- service worker caches `iron-ledger-<build>` and `iron-ledger-data` — a new
  prefix orphans old caches and re-downloads the 8 MB of grocery brands
- `window.IRON_LEDGER_*` globals, which the generated `vendor/` files set
- the relay's worker name and URL (`iron-ledger-finder`) — needs a redeploy
- the GitHub repo, the Pages URL and the local folder (`iron-ledger`) — the
  Pages URL is what installed home-screen icons open

Nobody using the app sees any of these. Do not "finish the rename" on them
without a migration and Tommy's say-so.

## The rules, in order of how much damage breaking them does

**1. Nothing ships without `./verify.sh` passing.** 43 suites, ~4,020 checks, 36
of which can fail the build (see Testing — the rest are diagnostics). Run
it after every change, including cosmetic ones — a colour token change once
broke WCAG contrast on every muted label in the app, in both themes.

**2. Test it as a phone, not a laptop.** Every suite runs with
`has_touch=True, is_mobile=True`. Nobody takes a laptop to the gym.

**3. A silent success reads exactly like a dead button.** The worst bug this
app has had was an Add button that saved correctly every single time and said
nothing, while the new row rendered off-screen. The user pressed it repeatedly
and made duplicates. Every action that changes data must visibly say so.

**4. iOS zooms the page on any field under 16px and never zooms back.** There
is a rule forcing every input, select and textarea to at least 16px (a field
may ask for more through `--field-size`, never less). Any new input must not
escape it. `tests/mobile.py` checks this.

**5. 44px minimum on anything tappable, 48px in the tab bar.** Measured, not
eyeballed — `tests/mobile.py` and `tests/handoff.py` enforce it, and
`tests/hittest.py` checks the tap actually reaches the control rather than
something on top of it. Calendar day cells are
the one exemption — a 12-month grid cannot give each day 44px — and both
`mobile` and `handoff` skip them deliberately rather than by accident. Destructive
controls have been the repeat offenders: a delete X at 30×30 near the screen
edge, set chips at 69×29, a Remove button at 52×15.

**6. Deletes offer undo, not a confirmation dialog.** Nobody wants to dismiss a
modal mid-set. Everything destructive calls `offerUndo()`.

**7. History is never silently reassigned.** Rename a training day and old
workouts follow it. Delete one and they say *"Logged under <name> — a day you
no longer train"* rather than being relabelled as a day the user still trains.
`store.retired` holds the names.

## Layout

```
mntl-dt.html    the whole app — source of truth, open it in any browser
vendor/tesseract/   the on-device label reader (see Reading a label below)
vendor/usda/        grocery brands for barcodes (tools/make-brands.py),
                    generated — never hand-edit
relay/              the food finder's relay, a Cloudflare Worker (README.md)
vendor/zxing/       the barcode reader (zxing-wasm 3.1.4), downloaded, not written
fonts/              self-hosted Archivo + IBM Plex Mono, and the three display
                    faces of the Chalk and Iron look (see Fonts below)
icons/              generated — run tools/make-icons.py, never hand-draw
art/welcome.jpg     the welcome screen's picture (tools/make-welcome.py)
ios/                the iPhone app's Capacitor shell (docs/ios.md); its web
                    files are copied from mntl-dt.html by tools/make-www.mjs
package.json, capacitor.config.json   Capacitor, pinned; www/ is generated
manifest.webmanifest, sw.js   the PWA shell
privacy.html, support.html, terms.html   the public pages App Store Connect
                    links to (tests/legal.py; docs/architecture.md)
credits.html        the open-source credits and their licences, linked from
                    Settings → About and every page's footer
store/app-store.md  the App Store listing, field by field (tests/legal.py
                    checks Apple's limits); store/screenshots/ is generated
tools/make-screenshots.py   the App Store screenshots, from the app itself on a
                    demo log, at 1320×2868 (never committed, never hand-edited)
tools/make-icons.py renders the icons from the app's own colour tokens
build.sh            generates dist/ for publishing (never hand-edit dist/)
verify.sh           runs every suite
tests/              42 Playwright suites, and relay.py, which runs the relay in Node
.github/workflows/  verifies, then deploys to GitHub Pages on push to main
```

**Nothing in `fonts/`, `icons/`, `dist/` or `www/` is hand-written.** Neither is the
deployed `index.html` — the Pages workflow copies `mntl-dt.html` to that
name at deploy time and does not commit it, because a second copy of the app in
the repo is precisely how this project once spent a while testing green against
a stale build.

## Where the detail lives

How each part of the app works is written up in `docs/`, moved there from this
file word for word so it loads only when it is needed. **Read the doc for an
area before you change it.** The words in *italics* below are the bold titles
of paragraphs in that doc, so searching for one lands on it. New detail goes
into the matching doc, not here: everything in this file is loaded into every
Claude chat.

The areas `TEAM.md` keeps for Nick, because a slip there loses someone's log:

- **Storage and saving** — localStorage first, the `db` mirror, `save()` and
  `saveError`, no expiry and no cap → `docs/architecture.md` (*Storage is
  localStorage first*, *A failed write must never look like a successful one*)
- **Backup and restore** — `lastBackupAt`, the backup dot, *Send a copy* →
  `docs/architecture.md` (*On a phone there is no second copy*)
- **Undo** — `offerUndo()`, `undoStack`, runs, `noteSave()`, `screenKey()` →
  `docs/architecture.md` (*Undo walks back, one press at a time*)
- **Dates** — `TODAY`, `checkDayRollover()`, the goal stamped on each day →
  `docs/architecture.md` (*Dates re-check on wake*, *Days are judged against
  the goal in force*); clocks left running past midnight → `docs/gym.md` (*A
  forgotten clock records nothing*) and `docs/cardio.md`
- **Service worker and PWA** — `sw.js`, network-first documents, cache
  versions, registration → `docs/architecture.md` (*The app is installed*);
  the data cache for brands and the barcode reader → `docs/food.md` (*The
  service worker keeps it across builds*)

Everything else:

- **The welcome** (b129) — a first open's MNTL screen on Tommy's wallpaper,
  then its spotlight behind the age check and profile →
  `docs/architecture.md` (*A first open starts on the welcome*)
- **The age check and Ask an agent's permission** — 18+ before anything
  else, asked as a birth date with a second chance, `store.consent`, the
  suites' stand-in (`tests/answered.py`) →
  `docs/architecture.md` (*The age check comes before anything else*),
  `docs/food.md` (*Ask an agent asks before it first sends*), `docs/testing.md`
- **The profile** — Settings → You: name, birth date, gender, weight, and
  every goal in the app; a local account, kept in the log → `docs/architecture.md`
  (*The profile sets the goals*)
- **Pro or Beginner** (b112) — setup's first question; Beginner works out the
  numbers from plain questions, offers only safe paces, and explains each
  number behind an i; built a tab at a time → `docs/architecture.md` (*Pro or
  Beginner*); the end-of-build walk-through and its fixes (b122) →
  `docs/architecture.md` (*The end-of-build walk-through*); the gym plan it builds from setup's training questions (b114) →
  `docs/gym.md` (*A plan for a Beginner*); the movement list (~150, with
  how-tos), Swap and finding a movement by what it works (b115) →
  `docs/gym.md` (*The movement list*, *Swap*); the card with its plan line,
  how-to and time to go up (b116) → `docs/gym.md` (*A Beginner's card*)
- **Where you train, and a gym for each day** (b125) — what each gym has, the
  plan fitted to it, Choose gym and Swap following it, a gym learning from what
  is logged → `docs/gym.md` (*Where you train*, *A gym for each day*); tested by
  `gyms`
- **Which days, missed workouts and extra sets** (b126) — the days they pick
  or Whenever I can, a missed workout done today or skipped, more of one or two
  parts, I already have a routine → `docs/gym.md` (*Which days*, *Whenever I
  can*, *A missed workout*, *Something specific*); cardio on its own step,
  started from what they do now, and Change my cardio → `docs/cardio.md`
  (*Cardio starts from what they do now*, *Change my cardio*); tested by
  `routine`
- **What's new and `NEWS`** — an entry with every build a person would notice
  → `docs/architecture.md`
- **Rendering** — the full redraw into `#view`, delegated handlers →
  `docs/architecture.md`
- **Fonts** → `docs/architecture.md` (*Fonts are self-hosted*)
- **Look and touch** — the dock, long press, sheets, Settings, theme and
  accent, teal means you can tap it, contrast, `darkcheck`'s fixture, the
  keyboard and a keyboard the WebView still thinks is up (b102) →
  `docs/ui.md`
- **Chalk and Iron** — the new look (b96), built in four steps; the black
  floor is a scope with its own palette; every feature and setting carries
  over; from b97 the header scrolls away and a slim bar takes its place;
  from b98 Macros, Cardio and Progress have one action button, the plate,
  where the bar was (Gym and Pantry keep their bars on purpose); from b99
  Pantry is a section of the Macros tab, not a tab →
  `docs/ui.md` (*Chalk and Iron*, *The stage and the sheet*, *The plate*,
  *Pantry inside Macros*)
- **Your week** — the day weeks start on, any of the seven (b104), which
  every week in the app follows; the week wrap-up, popped up once when a new
  week starts and kept on the Log tab → `docs/ui.md` (*Weeks start on the day
  you choose*, *The week wrap-up*); its went-well and worth-a-look lines, the
  scale's i, the quieter first week and a Beginner's How to read it (b121) →
  `docs/ui.md` (*The Log, easier to read*)
- **Gold, and the daily line** — gold means you earned it; one line at the
  top of Macros, Gym or Cardio about a goal that keeps being missed or a good
  week, with *Got it* → `docs/ui.md` (*Gold means you earned it*, *The daily
  line*)
- **Logging food** — the three ways in, the words box, folded boxes and
  pop-ups, grams and units, meals → `docs/food.md`
- **The food finder** — the free AI that answers what the pantry doesn't know,
  the relay that holds its key, the self-check, the stronger and lite models
  asked together (b101) → `docs/food.md` (*Better numbers for a count or a
  vague amount*, *Two lists of models, asked at once*); deploying the
  relay → `relay/README.md`
- **Reading a label**, grocery brands, barcodes → `docs/food.md`
- **Carbs and fat, water, body weight, the goal calculator** → `docs/food.md`;
  weigh-ins from Apple Health (b109, shell 1.6) → `docs/food.md` (*Weigh-ins
  from Apple Health*) and `docs/ios.md`
- **Your calories from your results** (b107) — the calculator's seven aims,
  protein and carbs-and-fat choices; body fat % typed, measured with a tape
  or picked from drawings; the real burn from the last three weekly summaries,
  and the Macros line that suggests a target when the weight isn't moving →
  `docs/food.md` (*The calculator, reviewed*, *Body fat %*, *Your real burn*,
  *When the weight isn't moving*)
- **Get there by a date** (b111) — lose so much by a date, the calories to
  stay under, someone else's numbers, the plan followed by the weigh-ins (not
  the trend) on the Log and a Macros line with Use and Move →
  `docs/food.md` (*Get there by a date*, *A plan is judged by the weigh-ins*),
  `docs/ui.md` (*A plan's line*)
- **Pantry** — a section of the Macros tab (b99), part-name matching, the `+` sheet, counts, saved and combined
  meals, sections → `docs/pantry.md`
- **Daily checklist** (supplements) → `docs/pantry.md`
- **Gym tab** — the workout clock, Done and laps, today's sets as rows with a
  check to log each (b100), the set sheet for changing one,
  techniques, supersets, the drag, the rest timer, movement lists, the
  week's plan, what a movement works and the recovery body map, a lift's
  history and Your lifts on the Log (b108) →
  `docs/gym.md`
- **Your plan changed a day at a time, and when it starts** (b128) — a day's
  time, swaps, additions and moves kept as what was done (`gymPlan.ed`), a plan
  that waits for its first day → `docs/gym.md` (*Your plan, a day at a time*,
  *When the plan starts*); the starting photo for later and a waist on
  check-ins → `docs/progress.md` (*The starting point, gone over*); What to do
  first → `docs/architecture.md` (*What to do first*); tested by `starting`
- **Pounds or kilograms** (b127) — one preference for every weight, typing in
  either one on a card, lifts from before asked about once → `docs/gym.md`
  (*Pounds or kilograms*); nothing reads a set's `w` directly, always `setW()`
- **Targets** — compare with last time, special day, notes, the set to beat,
  five pounds a rep, gyms, last time set by set → `docs/gym.md`
- **Cardio tab and cardio goals**, steps typed in or from Apple Health →
  `docs/cardio.md`; a Beginner's cardio questions, the eat-less-or-slower
  choice and Your cardio (b117) → `docs/cardio.md` (*Cardio for a Beginner*);
  the goal building up and the two-short-weeks offer (b118) → `docs/cardio.md`
  (*The goal follows what they do*); the usual day from Apple Health and
  steps toward a calorie goal (b119) → `docs/cardio.md` (*Your day from Apple
  Health*); 0 gym days gets the cardio questions (b122) → `docs/cardio.md`
  (*No gym days still gets the cardio questions*)
- **Calories burned** (b106) — an estimate for the gym, each cardio session
  and the day's steps, shown only and never added to the food target; how
  hard a cardio name the app doesn't know is → `docs/cardio.md` (*Calories
  burned are estimated*)
- **Progress tab** — check-ins (photo, note, weight), photos kept beside the
  log and never in it or a backup, the photo bin, Compare, the Log's camera
  and ring, photos in the iPhone app as files from shell 1.3 →
  `docs/progress.md`; a Beginner's starting point, check-in reminder, why the
  scale jumps and progress beyond it (b120) → `docs/progress.md` (*A
  Beginner's starting point*)
- **Testing in detail** — what each suite covers and the lessons behind them →
  `docs/testing.md`
- **Sharing a routine** — the Coach tab, `ILROUTINE1:` codes, the day-id trap,
  never through `mergeInto` → `docs/sharing-a-routine.md`
- **The iPhone app** — the Capacitor shell, the log in native storage, the
  bundle ID, running it from Xcode, live updates, TestFlight from GitHub, the
  shell's version and what needs a store build, steps from Apple Health
  (shell 1.4), the keyboard reset (shell 1.5) → `docs/ios.md`; how the log is kept
  there → `docs/architecture.md` (*In the iPhone app the log lives in native
  storage*)
- **Reminders** (b108) — no food logged by evening and a weigh-in, iPhone app
  only, booked two weeks ahead and again on every save → `docs/ios.md` (*What
  only the iPhone app does*); the rest timer on each set → `docs/gym.md`
- **Known and deliberate** — what is left as it is on purpose, including
  *Ask an agent* needing a connection → `docs/known-and-deliberate.md`

## Publishing

`./build.sh` writes two files. They differ only in title and build tag.

- `dist/mntl-dt.artifact.html` — the personal copy. Publish with
  capabilities `{db, sample}`.
- `dist/mntl-dt-test.artifact.html` — the copy shared with testers. Publish
  with `{sample}` **only**. Declaring `db` makes an artifact
  organisation-internal and unshareable, *and* its store is shared across
  viewers, so testers would overwrite each other's data.

Bump `BUILD` on every publish. It shows in the header (`b19`) and is stamped
into saved data, which is how you tell a real bug from a stale copy. It is also
what versions the service worker cache.

The old cache fix — delete the home-screen icon, refresh in Safari, re-add —
should no longer be necessary on the Pages build, because documents are fetched
network-first. If you ever find yourself needing it again, that is a service
worker bug, not an iOS quirk to work around.

## Testing

```
pip install playwright && playwright install chromium
./verify.sh          # everything
./verify.sh 8        # last 8 lines per suite
python3 tests/meals.py
```

`verify.sh` and `build.sh` find their own interpreter. Windows ships a `python3`
that satisfies `command -v` but only advertises the Microsoft Store, so they
probe candidates by running them, and `verify.sh` forces UTF-8 on the children —
a cp1252 console dies on the `✕` the suites print. The suites normalise
`os.getcwd()` into a `file:///C:/...` URL; that is a no-op on POSIX.

**Which suites can actually fail the build.** For a long time the answer was
"two". Every other suite printed `N passed, M FAILED` and exited 0, so
`verify.sh` said ALL SUITES PASSED with failures on screen — proven by
injecting a deliberate failure into `sweep` and watching CI stay green. That
is fixed, and it is worth keeping straight:

- **Gates** (exit non-zero on a failed check *or* a page error): `sweep`,
  `days`, `week`, `coach`, `meals`, `estmeal`, `touch`, `mobile`, `darkcheck`, `pwa`,
  `handoff`, `finder`, `relay`, `label`, `hittest`, `share`, `native`, `live`,
  `agecheck`, `profile`, `legal`, `keys`, `muscles`, `progress`, `weekwrap`,
  `burn`, `calc`, `history`, `remind`, `serving`, `goalplan`, `beginner`,
  `gyms`, `routine`, `units`, `starting`.
- **Diagnostics** (print only, always exit 0): `probe`, `commit`, `noclaude`,
  `yourwords`, `firstrun`, `photo2`, `taborder`. These are read by a human.
  Converting them needs judgement about what counts as a failure — `probe`'s
  standing "1 need a look" is the label photo button, which opens a native
  picker and so changes no DOM. It is alive; verified with the `filechooser`
  event.

Everything else about the suites — what each one covers, `hittest`, the
controls that only exist after a press, exit code 77, CI on Linux and the
lessons paid for the hard way — is in `docs/testing.md`.
