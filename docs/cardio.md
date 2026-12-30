# The Cardio tab

Moved word for word from `CLAUDE.md` (issue #10), which keeps the seven
rules and the index of these docs. The rules apply here too.

**Cardio has a tab of its own.** Asked for by Nygle, a tester, and placed
where Coach used to sit, between Gym and Log (Coach, when switched on, follows
it). It is the Gym tab's shape kept simple. `renderCardio()` draws it, and a
day carries `d.cardio`, a list of `{id, type, min, dist?, cal?, t}`. The types
are the owner's own names (`store.cardioTypes`), added from the picker's *+ New
type…* and taken off with its minus. Like movements, a session carries its
own name, so taking a type off the list leaves history alone.

*Start cardio* (the plate above the tabs from b98, named *Start cardio
session* for a screen reader) asks what it is, then runs a clock (`d.cardioStart`,
`d.cardioType`) that is a timestamp for the workout clock's reason. *Stop and
log it* turns it into a session (`stopCardio()`) under the same rules as the
workout clock. Over `MAX_SESSION_MS` it was forgotten, so nothing is logged,
and the bar goes *Left running* first. Under a minute it was a mis-tap, and
the app says nothing was logged. Midnight stops it on the day it started and
says so. Sessions can also be added by hand: minutes are required and say so;
miles and calories are optional. Calories typed from the machine or a watch
always win; left empty, the app estimates them from the weight (b106, see
*Calories burned are estimated* below). Until b81 there was no weight to go
on, and the app said it never guessed. *Finish cardio* is *Lock in
the day*: a *Cardio complete* card, `celebrate()`, and *Unlock*. There is no
rest timer here; it stays a Gym-tab thing.

**The goal counts what the owner chooses.** Minutes a week is the default
(the owner's call). He asked for distance and calories burned as goals too,
each daily, weekly or monthly, so `store.cardioGoal` is `{kind, period, v}`
over `CARDIO_KINDS` × `CARDIO_PERIODS`, and `cardioTotals(key, period)` sums
the day, its week (from the day Settings → *Your week* says since b104;
Sunday before), or its month. Switching what is counted or how
often goes to that pairing's starting number (`CARDIO_GOAL_START`) rather than
re-reading the old one, which is the unit picker's rule. The editor flips its
buttons in place, so a number being typed survives. Met, the line turns
`--hit`. On the Log tab, `cardioTrackerHtml()` draws the last eight of the
goal's own periods against a dashed goal line, grey under it and green on it
(never teal, which means *tap*), with an even number of tiles. It draws
nothing until something has been logged. Calendar colours are untouched, and a
day's title names its cardio.

**Steps are the goal's fifth choice (b92).** Asked for by the owner, who counts
steps rather than minutes, as an alternative to minutes rather than a goal of
its own: Minutes, Distance, Calories and Sessions stay exactly as they were for
everyone who uses them, and Steps sits beside them in `CARDIO_KINDS`, by the
day, week or month (10,000, 70,000 and 300,000 to start; the source is beside
`CARDIO_GOAL_START`). Five buttons go three over two (`.seg.five`), on the
Cardio tab and in Settings → You. A day's steps are the day's own number,
`d.steps` with `d.stepsAt`, not any session's, because a phone counts them all
day; so the lap has one stretch a day rather than one a session
(`cardioPeriodVals()`), and `cardioTotals()` adds `steps` and `stepDays`.
Steps are not turned into minutes or miles: that would mean guessing a
stride, the confident wrong number. While the goal counts steps, the lap has
*Enter today's steps* (*Change…* once there are some), a sheet with one box.
The number typed **replaces** the day's, since it is what the phone or watch
shows for the whole day, and the sheet says so; Save says *Steps for today:
6,240* (and *(was …)* when it replaced one) with Undo, and *Take off today's
steps* is there once there are some, with Undo too. "8,432" is 8432: a comma
in a step count is never a decimal point (`stepsFrom()`, and `pfCardioV()` in
the profile, where `num1()` would read it as one). The box shows only while the
goal counts steps, but steps can still be typed once the day's cardio is
finished, because they keep coming until midnight. A day's steps stay in the
log whatever the goal counts later; a day's title names them, the week strip
marks and counts days with steps while the goal counts them, and the Log's
tracker becomes *Steps · last 8 …* with the year's steps in its tiles. As with
the other four, past periods are drawn against the goal in force now, not one
stamped on each day. Steps travel in a backup, since they are part of the day.

**Steps from Apple Health fill in by themselves in the iPhone app (b93,
shell 1.4).** No browser can read Health, so the web app, and phones still on
shell 1.3 or older, keep typing; the page asks `shellHas("HealthSteps")`
first, so an older shell is never asked. Steps only: the owner was asked
whether workouts from Fitness or Strava should come in as cardio sessions too
and chose steps only for now (2026-11-09); that would be another shell, with
its own permission.

- **Asked once, while the goal counts steps.** A card above the lap, *Steps
  from Apple Health*, says what is read and that nothing is written or sent,
  with *Connect Apple Health* and *Not now*. Connect shows iOS's own sheet
  (read steps, share nothing), then reads and says *Apple Health filled in
  steps for 3 days*. Not now, with Undo, puts the card away for good, and the
  steps box keeps *Fill in from Apple Health* for later. The answer is
  `store.healthSteps` (`{on, at}`), this phone's own: a backup never brings it,
  since a new phone has not been asked.
- **What is read.** Each day's total as Health adds it up (an iPhone and a
  watch counting the same walk count it once, as the Health app shows),
  from the start of the eight periods the Log's tracker draws (and the period
  of the day on show) to today, at most 400 days. Health is read on opening,
  on coming back to the app and when the Cardio tab is drawn, at most once a
  minute, and only while the goal counts steps.
- **A typed number is never written over.** A day Health filled carries
  `d.stepsBy = "health"` and follows Health as its count grows. A day without
  it was typed (every b92 day looks like that) and stays as typed. The lap
  says which: *Today's steps come from Apple Health · 9:41 pm*, or *You typed
  today's steps, so Apple Health leaves them be*. In the steps box a Health
  day's box starts empty, saying *Apple Health says 6,800 so far today*, so
  Save never freezes Health's own number as a typed one; typing one replaces
  it, with Undo. A typed day offers *Use Apple Health's 7,000 instead*, with
  Undo, in place of *Take off*. *Stop filling in from Apple Health*, with
  Undo, stops the reading; the numbers so far stay.
- **Filling a day never touches its `updated`**, so a backup restored later
  still wins for that day's food and sets in `mergeInto`, and its steps fill
  in again on the next read.
- **Nothing is redrawn over something half typed.** A read that lands while a
  sheet is open, a field has focus, or the goal or a session is being edited
  changes the log and waits for the next redraw.
- **iOS never says whether reading was allowed.** A no reads exactly like a
  phone with no steps in Health. So when a read finds no steps on any day, the
  lap says *Nothing from Apple Health yet. If steps never come, check Settings
  → Health → Data Access & Devices → MNTL D&T*, rather than claiming either.
  A failed read (the phone locked, Health busy) changes nothing and is tried
  at the next look. A log that says yes on a phone iOS never asked (the log
  came over in the phone's own backup) gets the card again.

**Cardio for a Beginner (b117).** Setup's training step ended with the
cardio questions until b126 gave them a step of their own (setup only; *Build my plan* from the Gym tab leaves cardio
be). *Count it in*: Minutes, Steps, Calories or No cardio, nothing chosen for
them (the owner, 2026-12-14), each explained behind an i. The goal comes from
published guidelines: 150 minutes a week of moderate cardio (WHO, ACSM) for
every goal; 8,000 steps a day (Paluch et al. 2022); or calories, what those
150 minutes burn at their weight at a net 4 MET (`bcWeekKcal()`, about 930 a
week at 206 lb, inside ACSM 2009's 1,200–2,000 for weight loss). Minutes and
Calories go on to *What cardio do you like?* (any of `BC_TYPES`, named so
`CARDIO_BY_NAME` knows them) and *When suits you?*: after workouts, on rest
days (one kept free), or both (`bcDays()`). Calories shows what a session
takes in minutes of each kind picked (`bcKcalMin()`, the same costs as
`cardioEst()`), so harder cardio takes fewer minutes — the owner's
replacement (2026-12-13) for counting hard minutes double. Saved, the answer
is `store.cardioPlan` `{count, likes, when, at, none?}`, the goal is the
ordinary `store.cardioGoal`, so the lap and the Log count it as they always
have, and the kinds join `store.cardioTypes`.


**No session over 45 minutes (b124).** *On rest days* with 5 gym days left one
day (the other rest day is kept free), and the app asked for all 150 minutes on
it. `bcDays()` now takes the goal: when the days they picked would make a
session longer than `BC_MOST`, other days join, the furthest from the ones it
has first, and the free rest day stays free. For calories the length is that of
the gentlest cardio they like (`bcMins()`). Setup says how many sessions, how
long, and where the others went (`#pfCShare`); the i on the Cardio tab says the
other days share it. Past six days there is nowhere left, so a goal set by hand
well over 250 minutes can still go over.

**No gym days still gets the cardio questions (b122).** Found by the
end-of-build walk-through (2026-12-17): a Beginner who answered None for gym
days went straight to Your starting point and never set any cardio, though
for someone small at a desk, moving more is the only thing that makes room.
Setup now has a step 4 of 5, *Your cardio*, with the same questions and no
*When suits you?* (every day is a rest day, so `cWhen` is `rest`). A Beginner
who chose No cardio sees no lap on the Cardio tab until they log a session
that week, so nothing counts down a goal they didn't take on.
**No cardio while losing.** The owner's point (2026-12-12): cardio is an
alternative to eating less. Picked with *Lose* on Your numbers, No cardio
says what 150 minutes would have burned and offers *Eat a little less* (the
target less that a day, same pace; not offered under the 1,200 / 1,500
floor, and it says so) or *Go a little slower* (the same food, and how much
slower a week). One of them is needed to go on. Other goals get one line:
fine for your muscles, and cardio is still the best thing for your heart.

**Your cardio on the Cardio tab.** For a Beginner with a cardio plan,
`bcLineHtml()` puts the goal in words above the lap, *From published
guidelines*, with an i (the talk test; at your weight; lift first, then
cardio, when it's after workouts). On a day the plan has cardio, it shows
that day's share — minutes, or about so many kcal — and a row for each kind
they like with its minutes and, on today, a *Start* that runs the clock
straight away, with the same toast as the plate's. On a day without, *no
cardio planned*. Steps show the goal alone. Pro sees none of it.

**Cardio starts from what they do now (b126).** The questions left the
training step for one of their own, *Your cardio* (`PF_CARDIO`), after it. The
new one is *How much do you do now?* (`BC_NOW`): little or none starts at 60
minutes a week, about an hour at 90, most days at 150 (`bcGoalFor()`; calories
the same share of the 150's), and the build-up (*The goal follows what they
do*, below) takes it on to the 150 in published guidelines, 20 a week. Asking
all 150 of someone who does none was a goal to fail in week one. The starting
amounts are the app's own choice, not a guideline's, and the words say only
that 150 is. While losing, the i on *Count it in* says how much slower the
weight may come off until then. Steps are as they were. *When suits you?* now
shows what each choice comes to before it is picked.

**Something else (b126).** The eight kinds stay on the step; *+ Something else*
opens sports, classes, outside and sitting down (`BC_MORE`), and one of their
own with how hard it is, which goes into `store.cardioTypes` and
`store.cardioEffort` like one added on the Cardio tab. A name the list already
has is picked, not added twice. The wheelchair uses the arm bike's cost: no
published figure for everyday pushing was found when this was written.

**Cardio follows a workout that moved (b126).** With *After workouts* or
*Both*, a missed workout done today brings its cardio, and a day that gave its
workout up drops it (`gymPlan.on`). Found on the last walk-through: Upper was
today, and the Cardio tab said no cardio was planned.

**Change my cardio (b126).** On Your cardio, the step alone
(`showProfile("cardio")`). The goal they have built up to stays, and so does
its history, unless they pick *Start over* or count it another way. Going to
No cardio while losing asks for the same food choice as setup, and coming back
gives the food back; the toast says so, and one Undo puts back the goal, the
kinds, how hard and the target together. A Beginner from before b117 sees
*Set up my cardio* there.

**The goal follows what they do (b118).** Approved 2026-12-14. Once a
week, at the first look at the Cardio tab after the week starts
(`bcWeekly()`, `cardioPlan.seen`), last week is judged against the goal —
only while the goal is still the kind setup gave it (`bcOurs()`), so a goal
changed by hand under the lap is theirs, and only for weeks wholly after
setup or the last change (`cardioPlan.since`). Steps need four days with a
number and are judged on their average. **Reached:** losing weight
(`profile.aim` below 0, or a plan to a date), minutes go up 20 to 250 (ACSM's
amount for weight loss) and calories 20 minutes' worth to 250 minutes'
worth; steps go up 500 to 10,000 for everyone; otherwise it stays. The rise
is said on Your cardio in gold (earned), *You reached 150 min last week*,
with **Keep 150**, which puts it back and stops it going up by itself
(`cardioPlan.noUp`), with Undo. **Two short weeks in a row** (each under
two-thirds of the goal) offer to start from what they really did — the two
weeks' average rounded down, never under 30 min, 30 minutes' worth or 4,000
steps — and go up a step after each week they reach it, back to the goal
(`cardioPlan.home`). Losing, on minutes or calories, the offer is the food
choice from setup: **eat a little less** (what the missing cardio burned, a
day, off the target from today; not offered under the 1,200 / 1,500 floor)
or **go a little slower** (the same food, so much a week less). The amount
taken off is `cardioPlan.less`, and each rise gives back its share, all of
it on reaching the old goal — the owner's *"your food goes back up"*.
**Keep** instead says it won't be asked for 4 weeks (`cardioPlan.quiet`).
Macros' i explains a target lowered this way. The Macros missed-cardio line
was folded into this offer (the owner, 2026-12-14), so it is not a second
line. Pro's goal is never moved.

**Your day from Apple Health (b119).** Approved 2026-12-14 with the
owner's construction worker and office manager: in the iPhone app, Beginner
setup's *Your day* has **Count my steps for me**. Connect Apple Health asks
iOS for steps, then weigh-ins (two sheets, the shell's two plugins), reads
the 28 days before today (`healthSteps.recent()`, today being half a day)
and picks the usual day from the average over the days with steps, by
Tudor-Locke's bands (`begBand()`): under 7,500 mostly sitting, 7,500–12,500
on your feet, over 12,500 physical work. Fewer than 7 days says it can't
tell and picks nothing; no Health says so. They can still pick another day.
Saved: `profile.day`, and `dayBy: "health"`, `daySteps`, `dayHs` (what
Health said, even if they picked another). From then on steps are read
whatever the goal counts (`begStepsWanted()`), 28 days back. **When it
shifts:** with 14 days of steps in the last 28, a band that is neither their
day nor what Health last said (`begDayShift()`) is offered on Macros, under
the target: *Make it On your feet* with the target it gives from today
(the calculator at the new activity, less any cardio food taken off; the
target stays when a plan to a date sets it), or *Keep*, which isn't asked
again for that change. Both with Undo. **Steps toward a calorie goal:**
counting cardio in calories with a usual day from Health, steps above
`daySteps` count toward the goal (`bcStepBase()`, `stepCal`), the sessions'
walking and running taken off first. Kept apart from the sessions' own
calories, which the wrap-up's burned line adds to the whole day's steps
itself, so nothing is counted twice; the goal's lap, the daily line and the
wrap-up read it through `cgHave()`. Pro never counts it.

**Calories burned are estimated (b106).** Asked for by the owner
(2026-11-20): what a workout, each cardio session and the day's steps burned,
everywhere it fits. Shown with a proposal page of mock-ups first; he chose
*shown only*: the burn is never added to the food target, because *How
active* already counts training in that target, and adding it would count it
twice. Everything here is arithmetic on the phone; nothing is stored but how
hard an unknown type is.

- **Always the extra.** Each number is what was burned on top of the resting
  burn (Apple's Active Energy), rounded to ten and said as *about* or *~*.
  Expect it to read lower than a watch, which usually shows the total.
- **The weight on the day** (`burnKg()`): the last weigh-in on or before it,
  the first after it for an older day, so a session keeps its number when the
  weight moves on and the number named is one the person typed. No weigh-in
  at all, no estimate anywhere, and each place says what it needs.
- **The gym** (`gymBurn()`): the banked clock time × weight × 2.5, lifting with
  rests at 3.5 MET (Compendium 02054) less the resting 1. Day complete reads
  *Took 58:00 · burned about 200 kcal*, with a line naming the weight. No
  clock, no time and no burn, the clock's own rule.
- **A session** (`cardioEst()`): typed calories always win. A walk and a run go
  by distance (ACSM: 0.5 and 1 kcal per kg per km), from the miles typed or
  the minutes at 4.8 and 9 km/h. Anything else by the first match in
  `CARDIO_BY_NAME` (so *Incline walk* is uphill and *Spin bike* is spin), at
  (MET − 1) × weight × hours. The card marks it *~250 · kcal · est.* and the
  foot says *about 250 kcal*; the heading gives the day's total.
- **A name it doesn't know** asks once on its card, *How hard is …?*, Easy,
  Steady or Hard (4, 6, 8 MET). The answer is the type's
  (`store.cardioEffort`), like its name on the picker, said on the bar
  (*Treadmill counts as steady*, short enough for 320px; the card shows the
  number) and undoable; *Change* can change it. A restore adds the types
  this phone hasn't answered, never overriding one it has.
- **Steps** (`stepsBurn()`), only while the goal counts them: steps × 41.5% of
  the height = km, at the walking cost, less every walk or run session's own
  km (`footKm()`), so a run's steps are not counted twice. A line under the
  lap says *12,240 steps burned about 380 kcal*, or *on top of your Run*, or
  where to add a height.
- **Totals include estimates**: `cardioTotals().cal` and the lap's values, so a
  Calories goal counts them, Cardio complete, the Log's year tile and the
  wrap-up's cardio tile, each with *~* when any of it is estimated. The
  wrap-up gains a *Burned* section (`docs/ui.md`). A calendar day's title
  still says only the calories typed: it is a record of what was logged.

`tests/burn.py` checks all of it.

The shell's side, and what the store build needs, is in `docs/ios.md` (*Steps
from Apple Health*). `tests/native.py` checks all of the above with a stand-in
for the plugin, and `tests/darkcheck.py` the card and the lap's line in both
themes.
