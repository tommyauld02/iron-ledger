# Architecture: storage, backup, undo, dates and the offline shell

Moved word for word from `CLAUDE.md` (issue #10), which keeps the seven
rules and the index of these docs. The rules apply here too.

**Storage is localStorage first.** That is the only store that works from a
phone home screen, where the page is served top-level and every Claude
capability resolves `null`. `db` is an opportunistic mirror when the app is
opened inside Claude, never a dependency. Backup/restore is copyable JSON,
and the Backup panel shows the build number and the last captured JS error —
that pair has turned an unreproducible bug into a five-minute fix twice.

**A failed write must never look like a successful one.** `save()` returns a
boolean and sets `saveError`; it used to be `catch (e) { /* quota */ }`, which
meant the app rendered the row, printed "✓ Added" and lost the entry on the
next load. Every caller that claims success — the add-food flash, the Add
button, the pantry `+` tick — is gated on that boolean, and while writes are
failing the `#savebar` says so until one succeeds. The reason is also written
into `lastError`, so the Backup panel names it. Storage being full is only one
trigger: the same path fires in private browsing and under iOS storage
pressure, which arrive long before the quota does.

**In the iPhone app the log lives in native storage.** Inside the Capacitor
shell (`docs/ios.md`) a WebView's localStorage is website data to iOS, which
may clear it when the phone runs low on space — and this log has no second
copy. So when `NATIVE` is true, `readLog()` and `writeLog()` go to
`@capacitor/preferences` (UserDefaults on iOS, SharedPreferences on Android)
under the same key, `iron-ledger-v1`, through
`Capacitor.nativePromise("Preferences", …)`, which the bridge provides with no
JavaScript bundled. On the web they are localStorage, exactly as before, and
the web build never touches the bridge. Preferences over SQLite because the
log is one JSON document under one key, which is a key-value store's whole
job; it is Capacitor's own plugin, released with it; and the community SQLite
plugin brings SQLCipher, an encryption library that would muddy the App
Store's export-compliance answer. At about 1.1 KB a day the log stays a few
megabytes for years, well within what UserDefaults holds; revisit if it ever
grows to tens of megabytes. `@capacitor/preferences` has no 5 MB ceiling,
unlike localStorage.

Native storage answers later and `save()` must answer now, which is why this
needs care. Startup waits: `openLog()` reads the log before `load()` and the
first render, and on the web runs them at once, so startup there is
unchanged. Until the log has been read, `writeLog()` refuses — a tap in that
moment would otherwise write an empty log over the real one — and if it
cannot be read at all, nothing is written for the whole session and the save
bar says the log could not be opened. Every write is sent the moment it is
made; the bridge runs plugin calls one after another, so the last write sent
is the last one kept. A write that fails comes back a moment later, possibly
after its own change said "✓ Added": that ✓ is taken back (`lastAdded`
cleared and redrawn), the bar goes up, `save()` returns false until a write
lands, and the newest log is sent again every five seconds. Every write is the
whole log, so the one that lands keeps everything before it. The one thing
that can still read wrong is the other way round: while writes are failing, a
change whose own write then lands says "Not saved" — the safe direction. A first open with nothing in native storage carries across a
log left in the WebView's own localStorage before writing anything. The look
key, `iron-ledger-look`, stays in localStorage: it is only the pre-paint
script's copy of `store.theme` and `store.accent`. `tests/native.py` covers
each of these against a stand-in bridge whose storage survives the browser.

**Nothing expires, and there is no cap.** No pruning, no cutoff, no bound on
the date or year arrows — `store.days` keeps every day forever. A fully logged
day costs about 1.1 KB, so a 5 MB origin holds roughly 4,700 days, about
thirteen years. Capacity is not the constraint; the write path is.

**Progress photos are kept beside the log, never in it (b90).** A photo is a
few hundred KB against about 1 KB a day of log, so it lives in IndexedDB on
the web and in the app's own files in the iPhone app; the log holds only its
id, on the day's `prog`. A backup therefore carries notes and weights but no
photos, and says so. How, and when a removed photo is really deleted, is in
`docs/progress.md`.

**On a phone there is no second copy.** `db` only exists inside the Claude
viewer, so on the Pages build `queueSync()` returns immediately and
localStorage is the only place the log lives. Nothing else notices if it goes.
The app therefore records `store.lastBackupAt` whenever a copy actually
reaches the clipboard, and after 14 days — or if no copy has ever been taken —
the header Backup button carries a dot and the panel says how long it has
been. The dot uses the accent, not `--miss`: nothing is broken, there is just
something worth doing. `lastBackupAt` is deliberately **not** merged on
restore, because a phone you have just restored onto has not taken a copy of
its own and should still be asked for one.

**Getting a copy off the phone is one tap where the phone allows it.** Copying
is three steps on a phone — copy, leave the app, find somewhere to paste — and
the backup is the only net under a week of logging. Where `navigator.share`
exists the sheet offers *Send a copy*, which hands over a real
`mntl-dt-<date>.json` file (`iron-ledger-<date>.json` before b74) (Files, Notes, AirDrop to a laptop) rather than
a wall of text. Copy stays, drops to `.ghost`, and is the only path where
sharing is not available; `saveWord()` keeps the instructions naming the button
that is actually on screen.

It is counted as a backup on the **same rule as Copy: only when it completed**.
Backing out of the share sheet rejects with `AbortError` and must not touch
`lastBackupAt` — recording a copy that was never taken is the same class of lie
as a failed write reporting success, and here it would silence the one nudge
that protects the log. `navigator.canShare({files})` is probed because a phone
without file sharing still takes the text.

**What's new: once, after an update.** Asked for by the owner. `NEWS` in the
app lists each build's changes in plain words, newest first. The build that
last saved this phone's data is read **before** startup stamps the current one
(`prevBuild`), and every entry newer than it is shown — four at most — with
*Got it*. Because the stamp happens on the same open, it shows once. A phone
with no `build` at all is opening the app for the first time, gets the welcome
instead, and is not told what changed. **Add a `NEWS` entry with every build
that changes something a person would notice**, written the way the owner
talks about the app, not the way the code does. `darkcheck`'s fixture carries
an older build so the pop-up is measured, and `sweep` checks once-only, the
cap and the first-open case. `darkcheck` dismisses the welcome by its own id:
`text=Got it` matched What's new's button too and closed it before it could be
measured.

**b69's walkthrough video is a one-off.** The redesign changed every screen, so
the owner recorded a walkthrough (`media/new-look-walkthrough.mp4`, phone screen
with their face in a corner) and asked for it this once; later builds go back
to words only. An entry carries `video`, `poster` and `vnote`. It plays inline
with `preload="none"`, so nothing downloads until it is tapped, and closing the
sheet pauses it, because a hidden sheet keeps playing. It is left out where it
cannot play: the artifact copy (no manifest, no `media/`) and offline, which
get the words. `sw.js` passes `/media/` straight to the network, since Safari
asks for video in byte ranges that a cached whole file cannot answer, and
`pages.yml` copies `media/`. Once that entry has aged out of the four shown,
the file and the `video` branch in `showNews()` can go.

**Rendering is a full redraw into `#view`, wrapped in try/catch.** Handlers are
delegated on `#view` and the tab bar, which are never replaced — an earlier
version wired handlers sequentially after a long render, so one throw left
every later button dead and silent. If `render()` throws on the Macros tab, a
plain fallback view still lets you log.

**The age check comes before anything else (b79).** Gemini's terms are for
adults, so the whole app is 18+ (decided 2026-10-28). `startUp()` reads the
log and applies the look, then either opens the app (`openApp()`: the build
stamp, the first render, What's new) or shows the age check over everything,
with `.app` inert, and opens the app only for someone 18 or older. Until then
nothing is drawn and nothing is saved, so closing the app on that screen asks
again next time. A phone that had the app before b79 is asked once, and its
What's new waits behind the check. A no is kept, so the sorry screen comes
back on every open; a log already on the phone is left exactly as it was.
`liveReady()` is called either way: the build has started, and the live
updater rolls back a build that stays quiet for 10 seconds. The answers live
in the log as `store.consent` — `adult`, `ai`, `aiAt` (when Ask an agent was
allowed), `terms` and `termsAt`, nothing else — under the same key. Like
`lastBackupAt`, `mergeInto()` does not carry them across a restore: they were
answered on this phone.

**A first open starts on the welcome (b129).** Tommy's wallpaper, which he
had made for MNTL (2026-12-17): a bodybuilder under a gym spotlight, chalk
dust in the light. It is `#ageHello`, the first card of the age check, so it
gets the check's handling for free: over everything, `.app` inert, nothing
saved, and back on the next open until the check is answered. MNTL and *Mind.
Nutrition. Training. Lifestyle.* are set in the app's own letters (Tommy:
keep MNTL, not MNTL D&T), and *Get started* goes to the birth date. Only on a
first open: not from Settings, not for a phone with a log on it (someone who
already knows the app, asked once as before), not over the sorry screen or
changed Terms. After it, the age check and the profile keep only the top of
the picture, the spotlight and the dust, fading into black behind their cards
(`.agegate::before`); the profile has room above its card for it. The gates
are black in both themes now, because the photo is.

The picture is `art/welcome.jpg`, made from the wallpaper by
`tools/make-welcome.py`, which paints the wallpaper's own lettering out under
the floor's black (about 215 KB; the 2.5 MB original is not in the repo). The
service worker keeps it with the shell, `make-www.mjs` ships `art/` in the
iPhone app and Pages deploys it, so a first open works offline in both. The
artifact builds have no `art/` and show plain black.

**It asks for a birth date, and gives a second chance (b81).** b79's two
buttons meant one wrong tap on *I'm under 18* shut a phone out for good, and
the only way back was clearing the app, log and all. Tommy chose the birth
date as the fix (2026-10-28): month by name, day and year (`dobFrom()` says
what is wrong with one that can't be right). A date under 18 is said back
first, *Is that right?* (`#ageCheck`), with *Change the date* keeping it to
fix; *Yes, that's right* keeps the no and drops anything given before (Ask an
agent's yes, the Terms, a birth date) and calls back a question on its way to
the relay. The sorry screen has *Wrong birth date? Enter it again*, from empty,
as many times as it takes — Tommy's call; the check is self-declared either
way, and a limit would be the dead end again. An adult's birth date is kept in
the profile (`store.profile.dob`), never in `consent`; under 18 only the no is
kept, no date. A first yes goes on to the profile, with What's new behind it.

**The profile sets the goals (b81).** Asked for by Tommy (2026-10-28) as a
"log in": a local account on this phone, with no server (accounts that share
and follow come later, with one). `showProfile()` draws it into `#profGate`,
the age check's card on its own ground: after a first yes, *About you* then
*Your goals*, each skippable, and from Settings → You both on one page with
Save and Cancel. `store.profile` is the person — `name`, `dob`, `sex` (`m`, `f`
or `o`, and for `o`, `calcSex`, the equation the calculator uses), height (`cm`,
or `ft` and `inch`), `act`, `aim`, `setup`. The goals are not copied into it:
they stay where the tabs already read them (`store.goal`, `waterOn` and
`waterGoalMl`, `cardioGoal`), with two new ones beside them, `gymGoal`
(workouts a week, under the week board on Gym) and `bwGoal` (a goal weight in
pounds, beside the trend on Log). From b111 `bwPlan` sits beside `bwGoal`: a plan
to reach it by a date (`docs/food.md`, *Get there by a date*). So the target editor, Settings and the
Cardio tab change the same goals, and the profile always opens on the ones in
force. Calories and protein apply from today on, as *Save target* does; the
weight box is the body weight card's number, so a changed one is today's
weigh-in. The goal calculator's arithmetic is `calcNumbers()`, shared by both,
and its *Use these numbers* writes into the profile, never over it. One Save is
one Undo. A birth date changed to under 18 goes to the age check, said back
first. `mergeInto()` brings the profile, the two new goals and a plan back, but keeps
this phone's birth date: it came with this phone's age check. Settings → You
sums the person up in one line, and from b106 the height is in it, beside the
weight: it was asked from b81 but showed only inside the edit screen, so the
owner did not know the app had it. From b107 the profile also keeps
`proPer` and `cfStyle` (the calculator's protein and carbs-and-fat choices)
and `bfOff`, and a day can carry a body fat reading (`bf`, `bfBy`) beside its
weigh-in; Undo on Save puts both back (`docs/food.md`, *Body fat %*).

**Pro or Beginner (b112).** Asked for by Tommy (2026-12-05) and designed
with him a tab at a time (mock-ups through 2026-12-14) before any of it was
built. Setup now opens on *How do you want to start?*: Pro is the app as it
was; Beginner is the same app and the same log, for someone new to the gym or
to tracking food. `profile.mode` is `"pro"` or `"beginner"`; none (a phone from
before b112, or Skip on the first step) is Pro, so `isBeginner()` is only true
when it was chosen. Settings → You switches it and changes nothing logged.
Beginner's About you leaves out *How active*; its third step, *Your numbers*,
asks it in plain words instead — what the weight should do (Lose, Stay the
same, Gain), how fast (Steady 1 lb a week, Slowly ½ lb, or By a date for
Lose), the day outside the gym (`profile.day`: `sit`, `feet`, `work`) and days
in the gym — and `begAct()` maps the last two onto `ACTIVITY`: an office day
with 4 gym days is 1.55, physical work with the same 4 is 1.9 (the owner's
construction worker). The numbers are `calcNumbers()`'s, and a date is
`planNumbers()`'s, kept as `bwPlan` exactly as Plan it keeps one. **Nothing
unsafe is offered** (the owner, 2026-12-06): a steady pace past 1% of the
weight a week or under the 1,500 / 1,200 floor is not shown at all, and a date
that asks too much offers only *Make it N weeks* and cannot be saved. **The
wording is information, never advice** (the owner, 2026-12-14, for liability):
"from published equations", "Estimates only, not medical advice", never "we
recommend". The working sits behind an i (`.why-i`, 44px), on Your numbers and
on Macros, where a Beginner sees today's target in words (`begTargetHtml()`);
a target changed by hand says so rather than explaining numbers it no longer
has. The rest — Progress's starting
check-in and the Log's — comes a tab at a time; the Gym plan came in b114
(`docs/gym.md`, *A plan for a Beginner*), Swap and the movement list in b115
(`docs/gym.md`, *The movement list*, *Swap*), the card in b116 (*A Beginner's
card*); Cardio's questions and line in b117 (`docs/cardio.md`, *Cardio for a
Beginner*); the goal following what they do in b118 (*The goal follows what
they do*); the usual day from Apple Health in b119 (*Your day from Apple
Health*).


**The end-of-build walk-through (b122).** Seven test beginners (the b113
subjects with training and cardio answers) were walked through setup and
every tab of b121 at phone size, as Tommy asked on 2026-12-16. What it
changed: a Beginner's own tour after setup (*Where everything is*) in place
of Pro's, which told them to set a target setup had just set (Pro's tour now
says the target is below once a profile has set it); the setup bar short
enough to read beside Undo; for someone with no room to eat less safely, what
2 gym days a week would allow, with a button (`begMostHtml`); and Settings →
You for a Beginner shows their own questions in place of the calculator
(`pr.beg` keeps the answers; a plan by a date comes back as what's left in
the weeks left), and Save works the numbers out again when an answer, the
weight, height or age changed (`pfBegSig()`). How active and the gym box are
not shown to a Beginner there: Your day and Days in the gym answer them.
**What to do first (b128).** The first screen after a Beginner's setup opened
on a tour of five tabs, which is a lot to read before doing anything. It is now
a day, a thing to do and one line on how (`firstHtml()`): today's food with the
numbers, the starting photo if it was put off, and the first workout on its day
and at its gym. Their own routine gets *add your days, or Build my plan*, and no
gym days gets their first cardio. The tour is folded under it, whole, as *Where
everything is*. It goes when something is logged or on *Got it*, as before.

**Beginner is tested with made-up people (b113).** The owner isn't a
beginner and follows his own schedule, so seven test subjects were walked
through setup and Macros on a phone (2026-12-15): an office worker, a
retail manager on his feet 6 days, a student gaining, someone keeping
steady, a construction worker, a small 58-year-old with a desk and no gym,
and a nurse in kilograms. Their numbers matched Mifflin-St Jeor worked by
hand, and they found three things b113 fixed. **Setup uses its own unit**:
`bwShow()` reads the saved unit, which a first setup in kilograms hasn't
saved yet, so b112 showed pounds marked "kg" and saved a by-a-date goal
weight 2.2 times over; `begAmt(lb, kg)` takes the unit, and `begWhyHtml()`
says kilo and 7,700 kcal for kilograms. **No dead end**: when no date for the
whole amount is safe within a year, `begMostHtml()` gives the most that is in
the weeks typed, a button that fills it in, and why the room is small.
**Only physical work reaches 1.9**: the published top level is a physical job
and hard training together, so on your feet with 6 or 7 gym days is 1.725.
Rerun the subjects after each Beginner stage.

**The yes to the age check is the yes to the Terms (b80).** The screen says
*By tapping Continue, you agree to the Terms of Use*, so a birth date of 18 or
older records `terms`, the version agreed to (`TERMS`, the effective date of the Terms as
published), and `termsAt`, when — what shows someone agreed, and Settings →
About shows the date. The Terms (section 13) promise that a significant change
is agreed to again, so changing `TERMS` asks every adult once, on the next
open, with `#termsAsk` (*The Terms of Use have changed*, one *I agree*, the
links) before the app opens. Change it for a significant change only, and
publish the new Terms first. A b79 yes has no version and counts as
`TERMS_FIRST`; it shows no date rather than a made-up one.

**`TERMS_FIRST` is older than the Terms as published, on purpose.** b79 to b83
asked people to agree while the links to the Terms led to a 404, so those
yeses are asked once more at b84, now there is something to read. `TERMS` is
the Terms' effective date, and `legal` fails if the page says otherwise.

**Days are judged against the goal in force when they were logged.**
`stampGoal()` snapshots it, so changing your target today never rewrites last
month's calendar.

**The app is installed, not just bookmarked.** `manifest.webmanifest` and
`sw.js` make it a real PWA: standalone display, home-screen icon, and an
offline shell. The service worker is **network-first for documents** and
cache-first for fonts and icons. That direction is deliberate and is the fix
for the iOS-serves-an-old-build problem this project kept hitting — online you
always get the current build, offline the cache answers. The worker reads its
version from its own `?v=` query, which the app sets from `BUILD`, so there is
no second version to bump.

**Only the app's own document is cached as the app.** The Privacy Policy,
Support and Terms pages (`privacy.html`, `support.html`, `terms.html`, copied
to the site by `pages.yml` and linked from App Store Connect) sit in the
worker's scope too. Before they existed, every page navigation was saved as
`./`, so one visit to the privacy policy would have made it what the app
opened offline. The worker now leaves any navigation that is not the scope
root or `index.html` to the network, and `legal` visits all three pages,
cuts the network and checks the app still opens. The pages carry their own
copy of the colour tokens and fonts, and follow `iron-ledger-look`, so a
phone set to dark in the app gets them dark.

**The open-source credits are a fourth page (b105).** `credits.html` names
what the app is built on (Tesseract.js, zxing-wasm and zxing-cpp, the USDA's
brands, Capacitor and its plugins, Capgo's updater, the five fonts), each with
its licence and source, and carries the full Apache 2.0, MIT, MPL 2.0 and OFL
1.1 texts, folded. The licences ask for their text and notices to go with the
app, and the fonts' own files carry only a link to the OFL, not the licence.
Settings → About links to it, and it is in every page's footer rather than the
header, which keeps to the three pages a reviewer looks for. `legal` treats it
like the others. A new library or font goes on this page in the same change.

Inside the iPhone app there is no service worker at all: the app ships its
own files, and on Android it would be served over https, which the protocol
test alone would let through, so registration also checks `!NATIVE`.

Registration is gated on the app's own `<link rel="manifest">`, not on the
protocol. Artifacts are https too, so a protocol test would send them chasing a
`sw.js` that isn't there and write a phantom error into the Backup panel;
`build.sh` strips the manifest link from both artifact copies, so they never
register.

**Fonts are self-hosted.** Google Fonts was the only outbound reference in the
whole file and there are no `fetch` calls anywhere, so removing it made the app
genuinely offline. Archivo is a variable font on two axes — one file per
subset spans weight 400–800 and width 100–125% — because the redesign's big
numbers are set at 800 and 125%, and a browser can fake a weight but never a
width. Do not re-add per-weight Archivo files. IBM Plex Mono is static, one
per weight. Latin and latin-ext only. `tools/make-fonts.py` regenerates
`fonts/` and prints the `@font-face` block that sits at the top of
`mntl-dt.html`; never hand-edit either. The Chalk and Iron look (b96,
`docs/ui.md`) adds three display faces the same way: Big Shoulders Display and
Big Shoulders Stencil Display, variable on weight, and Caveat Brush, static.
The tool leaves a family alone when its files are already in `fonts/`, so
adding a face does not re-download the ones the app has shipped; `--refresh`
fetches everything again. The service worker's list has to name every file.

**Dates re-check on wake.** iOS suspends a home-screen app rather than closing
it, so `TODAY` computed once at load meant food logged after midnight landed on
yesterday. `checkDayRollover()` runs on visibilitychange, focus and pageshow.

**Undo walks back, one press at a time, until the run ends.** Found using b45:
sorting several foods, only the last could be taken back, and only for nine
seconds. `offerUndo()` now pushes onto `undoStack`; the bar shows the newest,
Undo takes it back, and the bar moves on to the one before. Only a change that
cannot be undone — a set logged, a food added or saved — ends the run, and it
does not time out. Looking is not a change: the bar belongs to the screen the
run was made on (`screenKey()`, tab and day), so another tab hides it and
coming back brings it back, which is what someone who checks the calendar and
returns to undo expects — `sweep` and `share` both do exactly that. An undoable
change made on another screen starts a new run there. A notice from `notify()`
still goes after nine seconds, and hands the bar back to whatever can still be
undone on the screen showing.

The rule that ends a run is also what makes it safe. Every restore expects the
world exactly as its own change left it. Because anything that cannot be
undone ends the run, the stack only ever holds changes made one straight after
another, and taking them back newest first gives each restore precisely that
world. It is detected per tap: `save()` calls `noteSave()`, which looks, once
the tap's work is finished, for an `offerUndo()` made during the same tap; if
there was none, the change was not undoable and the run is over. A restore's
own `save()` is exempt (`undoing`). Every call site saves first and offers
second, in the same handler — keep it that way, or its own save ends its run.
