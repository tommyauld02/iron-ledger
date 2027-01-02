# The Gym tab

Moved word for word from `CLAUDE.md` (issue #10), which keeps the seven
rules and the index of these docs. The rules apply here too.

**The workout clock is a timestamp, not a counter.** `d.workoutStart` is when
you pressed Start; the elapsed time is always `now - workoutStart`, computed
fresh. Nothing counts up in a variable, which is the whole point — iOS suspends
the app the moment you put the phone in your pocket, and a counter would come
back reading two minutes for a ninety minute session. `d.workoutMs` is what has
been banked, and the two **add**, so a second session on the same day tops up
the first rather than replacing it.

The clock sits **above** *Today's split*, not below it. It is the first thing
you touch walking in and the last before you leave; it should not be something
you scroll to find.

*Lock in the day* is what stops it: `lockDay` calls `stopWorkout(d)` before
anything else, so the number the card shows is the number that gets stored. The
running clock is redrawn by a `setInterval` that writes into `#workoutClock`
directly rather than calling `render()` — a full redraw once a second would
fight anything being typed into a weight field. One interval, cleared and
restarted on every draw, and it clears itself if the element it writes to is
gone.

Discard exists because a mis-tap at nine in the morning otherwise becomes a six
hour session, and it goes through `offerUndo()` like everything else
destructive. The calendar and the Log tab's *Avg session* read **banked** time
only: a clock still running is not a finished session and must not drag the
average down all afternoon.

**Day complete says what the workout burned (b106).** Beside *Took 58:00*:
*burned about 200 kcal*, the banked time × the day's weight × 2.5 (lifting
with rests, 3.5 MET, less the resting 1), and a line naming the weight it used.
No weight, and the line says where to add one; no clock, and there is no
burn, for the same reason there is no time. It is shown only, never added to
the food target. The arithmetic and the rest of it are in `docs/cardio.md`
(*Calories burned are estimated*).

**The bottom bar: three boxes, the way Macros has them (b87).** Asked for by
the owner, to carry Macros' layout over: what you watch all session stays open
at the top — the workout clock, then the planned week, then *Today's split* —
and the rest is folded until pressed. The dock holds three buttons (`.ways3`,
`data-gymway`): *Choose gym*, *Add movement* (the filled one in the middle,
because it is used most) and *Rest timer*. Choose gym and Add movement open a
box at the foot of the page, under the movements, one at a time (`gymWay`),
with Close in its head; pressing the open one folds it. It survives redraws,
so adding a movement leaves the box open for the next, and `showGymWay()`
brings the box up to just above the dock, never past its own top, so the
movement just added — right above the box — is on screen too (rule 3).

The gym button reads *Choose gym*, the owner's words, not where the day is
marked (*At APT* was tried first): it says what it does, the way *Add
movement* does, and every movement already wears the gym's tag. Its spoken
label adds where today is. It carries a dot when the day needs a gym: today with gyms and none marked, a past day with
lifts and none, or the one-time question about earlier workouts still
waiting. Adding or editing a gym keeps its box open (`gymEdit` sets `gymWay`).
Add movement on a locked day opens to a line saying why there is no form,
because a press that shows nothing reads as a dead button.

The rest timer's box opens **in the dock**, above the three, not in the page,
because it is watched while the page is scrolled to the set being logged.
**One tap starts it** (`restGo(true)`): the box is only ever reached for after a
set, so opening it and pressing Start were two taps for one job. Opened on a
rest already running, it shows it and does not restart it; Stop is inside.
`restOpen` is that state; it is patched by `drawRest()` rather than a redraw,
so a half-typed weight survives it. Folded while it runs, the count goes on and
shows on the button itself (*Rest 1:23*, highlighted) — a rest in progress is
never hidden. The iPhone app's *Buzz at* row shows only with the box open and
the clock running; folding it does not cancel an alert already set.

**The week is one row of seven (b87)**, so *Today's split* is on the first
screen. A tile is the day over its date and the tag; the split's name went
with the room for it, and the tag's letter and colour (and the label, read
aloud) say which. *Clear plan* moved from an eighth tile to the board's
heading. A tile is about `(width − 78) / 7` wide — 46px on the owner's 402px
phone, 44px from 388px — so narrower phones (the SE, the 13 mini) keep two rows
rather than drop under rule 5's 44px.

The suites open each box the way a person would, through `tests/gymways.py`;
`mobile` and `hittest` walk the Gym three more times (`gym:gym`, `gym:move`,
`gym:rest`), and `darkcheck` checks each box and the folded running count.

**A forgotten Start is started by the first set.** Found in the gym: Start was
never pressed and a whole session went untimed. `addSet()` now starts the
clock at the first set of the day — at that set's own `t`, so the two agree to
the millisecond — when the day is today, has no clock running, no banked time
and no set on it. Each condition is doing work. A set typed into last Tuesday
is a record being filled in, not a session beginning. Banked time means the
day was already timed. And a set already on the day means the clock was either
not wanted or thrown away with Discard, so it stays thrown away. The first
movement's lap then runs from that set rather than from a Start that never
came. Start is still there, and still the more accurate of the two: the set is
logged after it is lifted.

It says so with `notify()`, which is the undo bar with no button. An Undo
there would sit directly above the rest timer's Start, and the thumb goes to
Start rest straight after logging a set — one wet miss from quietly taking
back the very thing that was just fixed. Discard, on the clock itself, is the
way out, with its own undo. `offerUndo()` now hides its button whenever there
is nothing to restore, because a dead Undo is a lie.

**A forgotten clock records nothing rather than a lie.** Nobody locks in the
day from the car park, so a clock is going to be left running overnight — and
`14:32:07` on a calendar day is precisely the confident wrong number rule 3
exists to stop. Two things handle it. `checkDayRollover()` stops the clock on
the day it started on, because a session belongs to the day you trained, not
the day you next opened the app. And `stopWorkout()` banks a run only if it is
under `MAX_SESSION_MS` — six hours, generous for the longest real day anyone
has in a gym. Past that the time is dropped, the way the label reader leaves a
field it could not read empty. The lifts are untouched; the day simply does not
claim a duration.

Dropping it silently would be the same bug from the other end, so the running
bar names the state before you get there: past the bound it goes `.is-stale`,
loses the accent, reads *Left running*, and says the time will not be saved.
The once-a-second tick only writes digits, so it hands over to one `render()`
at the moment the bound is crossed and stops.

**Each movement gets a Done, and a time.** Asked for after the first real
session: once you have moved on, the card you left is a target for misplaced
taps, and there was no way to see how long any one movement took. Done appears
once a movement has a set; tapping it folds the card down to what you did and
how long it took, with nothing left on it to hit but *Reopen*.

**Done brings the next movement up (b108).** From the list of improvements
of 2026-11-21: mid-workout the page is several screens of open cards, and
after Done the next set was a scroll away. `glideToNext()` slides the next
card still open (after the one finished, in order) up to sit just under the
bar, smoothly, or at once with Reduce Motion. *Done with superset* does the
same from the group's last member. With nothing open after it, the page stays
where it is. `history` checks it.

The time is a **lap**: from the last movement you finished — or from *Start
workout*, for the first — to this one's Done. `finishLift()` computes it once
and stores it as `lapMs` beside `doneAt`, so nothing afterwards (another
movement removed, the clock restarted, this one reopened) can quietly rewrite
it. Undo straight after Done puts back exactly what was there, for the Done
tapped a set early; *Reopen* later keeps the time, because it is for fixing a
number after you have moved on, not for re-timing.

It records **no time rather than a wrong one**, the same rule as a forgotten
workout clock, in three cases: no clock running; a lap past `MAX_SESSION_MS`;
and a movement whose first set came before the last Done — it was being worked
alongside another, a superset or a Done forgotten and tapped late, so the time
since that Done is not all its own. That last check is why sets now carry a `t`
timestamp. Only an earlier *Done* disqualifies: a first set logged just before
*Start workout* is the normal way to begin.

*Lock in the day* times the movement you were still on, because nobody taps
Done on the last one before locking in — but only when exactly one is open.
Several open means no telling whose time is whose, so none of them is given
one. Lock stays the thing that stops the clock, and it times the last movement
*before* `stopWorkout()` takes the anchor away.

The folded card only exists after a press, so it is in the fixtures of
`darkcheck`, `hittest` and `mobile` from the start rather than waiting to be
found. The lap tests run on a clock the suite moves by hand, pinned to noon, so
a seven minute set of rows takes seven minutes to the app and none to CI, and
the laps come out exact.

**A movement can be changed without losing its sets.** Picking Barbell Curl
when Dumbbell Curl was meant used to mean Remove and add again, and the sets
went with it. The name on an open card is a button with a ▾; it opens a picker
on that split's movements (plus whatever it is called now, in case that is no
longer on the list) and *+ New movement…*. Saving swaps `l.movement` and
nothing else. Undo puts the old name back — and takes a name typed in the
editor back out of the split's list, so a typo does not stay behind in the
library. The target is 44px tall without growing the card: the padding is
taken back with a negative margin. Closed and locked cards do not offer it;
the point of folding a card is that nothing on it can be hit by accident.

**How a set was done: a technique box beside weight and reps.** Drop set,
rest-pause, to failure, warm-up and the rest live in `TECHNIQUES`, and a set
carries `tech` **only when it is something other than normal** — most sets are
just sets, and never touching the box is the ordinary path all the way to Done.
The tag shows on the logged row, on the folded card and in next time's *Last*
box (*Last time, set by set*, below), which is where it pays off: you see which
set was the drop. `techShort()` answers an id it does not know with the id itself, so a
technique from a newer backup or a retired one still reads as itself rather
than vanishing.

A new set's technique comes **from last time's matching set, never from the
set before.** It used to be "normal for every new set", so that a drop tag
could not quietly ride along onto every set after it; the same worry holds,
which is why the set before is still never the source. Each row to do (*Today's
sets are rows*, below) starts on the tag of the set of last time it stands for
— set 1 was a warm-up, so row 1's box reads *warm-up* — and a row past last
time's sets, or with no last time, starts on normal as it always did. The box
is a native picker laid over the label (`.tech select`), so choosing one is a
tap and a pick.

**A tap on a set opens it; it no longer removes it.** Tapping a set used to
delete it outright — the same remove-and-add-again the owner called out for
movements. It now opens `#setEditSheet`: weight, reps, technique, Save, and
*Remove this set* set apart below the everyday actions. Reps are required and it
says so; weight may be nothing (bodyweight). Changing and removing both go
through `offerUndo()`. The sheet re-finds the set by day, movement and position
each time rather than holding the object, so a redraw or an undo in between
cannot leave it writing to a set that is no longer on the page.

**Today's sets are rows (b100).** The owner's own layout, from a sketch: last
time in a box of its own, then today as one row per set, so the sets he is
about to do are on screen before he does them. Before b100 a set was added one
at a time through the set sheet (b66 to b99), opened from an entry row of lb,
reps, the technique box and Set. Now `todayHtml()` draws, under *Last*:

- **the sets logged**, in the order they were done, each a button that opens
  it in the set sheet to change or remove, with how it went against last time
  beside it (`= Matched`, `↑ Beat`, `↓ Short`, below);
- **the sets still to do**, one row each: weight, reps, the technique box and a
  check. Last time's numbers sit in the boxes as grey placeholders (*Last time,
  set by set*, below), and the next row has the filled check;
- **a count with − Set and + Set** (`4 sets, as last time`, or `5 sets · 4 last
  time`).

A row to do is a plan and nothing more, which is the point of the check: a set
filled in for you but never lifted must not be in the log, and nothing else
could tell a set done from a set skipped. So the check is the one way a set
goes in. It takes what was typed, or the grey number where nothing was, and
calls `logSet()`. That is still the only way a set is added, so the first set of
the day still starts a forgotten clock (*A forgotten Start*, above). A set that
went as it did last time is one tap; before b100 it was two (Set, then Add set).
The row turning into the set, with its Matched or Beat, is what says it was
logged (rule 3). Reps are required: a check with none says *How many reps?*
through `notify()` and puts the cursor in the reps. Weight may be nothing
(bodyweight). Enter in the weight moves to the reps, and Enter in the reps logs
the row.

**Which rows, and how many.** `todayRows()` builds them. The rows to do are
last time's sets after the furthest one done today. That is `lastPlan()`'s
*next*, so a warm-up skipped today is not offered again once the working sets
have begun. With no last time there is always one row ready, holding the set
before's numbers. + Set adds a row after the last, holding the numbers of the
row above it on normal. − Set takes the last row to do off, and is disabled
when there is none: a logged set is never taken off by it, because that is a
delete and has its own Remove, with undo, in the set sheet. How many rows were
added or taken off is `rowAdj`, by movement, and what has been typed into a row
not yet logged is `rowDraft`. Neither is in the log, since a plan is not
history, so a reload starts again from last time. A draft is keyed by the row's
place on the card. That is what keeps it where it was when the row above is
logged, and when the grey numbers change under it (*The fields follow*,
below). Logging a row added with + Set uses it up, so the count stays.
Logging rows out of order is allowed and needs no special case: the set
goes in as the next one done, and pairs as any other would.

On a barbell lift the set sheet's *On the bar* picture (`barHtml()`) sits under
the rows for the next row's weight, and follows what is typed into it. The
sheet still shows it for a set being changed. Every row to do is one line on every
phone (a logged one grows when what was typed and how it was done don't fit beside it, b127): below 360px wide the columns narrow so the weight and reps boxes keep
room for a three-digit number (`mobile` checks both). The sheet's *Edit* still
changes the movement for a set being changed. The card's own ▾ does it for
everything else, and both go through `changeMovement()`. The suites log a set
through the row with their `log_set()` helpers.

**The set sheet has no steppers (b89).** b66 put −5 / +5 under the weight and
−1 / +1 under the reps. The owner asked on 2026-11-07 for them to go, to clean
the sheet up: the numbers are typed, and the sheet already opens on last
time's next set, so there is usually little to type. The five-pounds-a-rep rule
(*Five pounds is worth one rep*, below) is untouched — it never depended on the
buttons. `sweep` checks the sheet has no such button, so they cannot drift back
on unnoticed.

**Supersets are a tag, not a nesting.** `l.ss` marks the members; every loop
over `d.lifts` — totals, *Last*, laps, the calendar — keeps working untouched,
and only drawing, timing and the drag know about groups. `tidySupersets()` is
the one place the rules are restored after anything that moves or removes a
movement: members sit next to each other, a group has at least two, and a group
is open or finished as a whole. Removing a member snapshots every link first, so
undo puts the superset back and not just the movement.

A superset is **timed as one movement** — the owner's own description of one.
`finishUnit()` takes a single lift or a whole group; the members still to be
finished share one lap stored on the first of them, and a group's time is the
sum of its members'. That also comes out right for a superset put together
after the fact: sequential laps add up, and an overlapped partner was already
recorded untimed with its time on the other. Members have no Done of their own;
the bracket has *Done with superset*, then its time and *Reopen*, plus *Split*
while open. *Lock in the day* counts a superset as the one unit it is.

**Arranging is the Macros drag, adapted to cards.** A food row is one line; a
movement card is a quarter of the screen and full of buttons. So a card is
picked up by its **grip** (`touch-action: none`, which is the only thing keeping
a real touch from being taken over by the page as a scroll), not by a hold
anywhere, and the moment it is picked up **every card folds to one line** so the
whole list fits on screen and the page can be scrolled so the held card stays
under the finger. Where it lands decides: on another card's *superset* zone the
two become a superset; anywhere else it moves. The zones sit **left of the
grips**, so a thumb sliding straight up or down the grip column always moves and
never supersets by accident — `touch` drives exactly that with real finger
events, and a diagonal aim at the middle of a row does cross a zone.

Order inside a superset is the point of one, so a card dropped next to a member
of its own superset stays in it — that is what lets the order inside a
two-movement superset be swapped. Dropped strictly between two members of
another superset, it joins that one. Anywhere else it leaves.

Letting go expands the cards again, and the release is followed by a click on
whatever is under the finger by then — Done, Remove, a set. A capture-phase
listener on `#view` swallows clicks for 400 ms after a drag, before any card's
own handler can see one. Put straight back where it started, nothing changes
and nothing is offered to undo.

**The rest timer is start and stop, plus an alert in the iPhone app.** Asked
for as the simplest possible thing, and kept that way: it lives in the `.dock` above the
tab bar on the Gym tab only, so it is under the thumb wherever the page is
scrolled, and it saves nothing. Since b87 its box is folded until *Rest timer*
in the bottom bar is pressed (see *The bottom bar* above). It is a timestamp (`restStart`) and not a
counter, for the workout clock's reason — the phone goes in a pocket between
sets and iOS suspends the app. It keeps running while another tab is looked at.
Because it sits in the dock, **`hittest`'s usable band now ends at the dock's
top, not the tab bar's**, and the whole dock counts as chrome; otherwise
anything scrolled under the rest bar reads as covered.

**Or it starts on each set (b108).** Settings → *Rest timer starts*: *When I
press it* (the default, as it always was) or *On each set*, asked for from the
list of improvements of 2026-11-21: after every set the timer was a press, and
a press forgotten was a rest alert that never came. On each set, `logSet()`
starts it again from 0:00 (`restGo(false)` then `restGo(true)`) for a set
logged today, folded, so the count shows on the Rest timer button and nothing
on the page moves. A set typed into another day is a record, not a rest, and
starts nothing. A *Buzz at* time already picked goes with every rest.
`store.restAuto`; `remind` checks it.

**The rest alert tells a phone in a pocket.** iPhone app only (b85), because
only a notification reaches a locked phone; added to help the app pass Apple's
4.2 review as more than a website. While the clock runs, a row above it offers
*Buzz at* 1:00, 1:30, 2:00, 3:00 or Off. It starts Off, and the row is gone when
the clock is stopped, so a rest with no alert looks as it always did. The first
pick asks iOS's permission; refused, it says so and still buzzes with the app
open. The time is kept under `mntl-rest-alert` in native storage, not in the log:
backups have no use for it, and a `save()` would end the undo run for the set
just logged. With the app open the notification stays quiet (`foreground: false`)
and `drawRestAlert()` says it instead, so it never arrives twice.
`sound: "default"` is not decoration: iOS plays nothing without a sound, and with
no sound a phone in a pocket does not buzz. `schedule.at` must be a real `Date`;
the bridge passes it to iOS as a date, and a string is ignored, which would make
the notification go off at once.

**The movement lists are the owner's own names.** The app used to start every
split with a dozen movements of its own, and in real use the owner spent time
between sets scrolling past them for his — named his way. A new phone now
starts with empty lists: with nothing named yet, the field to name one is
simply there, Enter adds it, and it is on the list from then on.

A phone that had the old lists is cleaned once (`store.movesOwned` marks it
done): a starting name (`SEED_MOVES`, kept only for this) comes off a list
unless it was ever logged, under any split. Anything typed stays, anything
trained stays, history is untouched because every lift carries its own name,
and the app says how many it took off rather than letting them vanish. The
one case it cannot tell apart is a name someone typed that happens to match a
starting name exactly and was never logged — rare, and typed again in a moment.
Test fixtures that stand for a phone already on this build set `movesOwned`,
or the clean-up runs on them; `share`'s did not at first and lost a typed
"Hack Squat". The Coach tab's library is separate and stays: it only adds a
name when one is tapped.

**The Add movement list has a minus.** A native picker cannot hold a button per
option, so `#mDrop` sits beside it and takes out whichever movement is chosen,
with undo. It is disabled on *+ New movement*, where there is nothing to take.
Only the list of choices changes — every workout already logged keeps the
movement, because a lift carries its own name (rule 7).

**Compared with last time.** A sheet, from *Compare with last time* under the
movements. The session is set against the last session of the **same split**
(legs against yesterday's chest would say nothing), and each movement against
the last time it was done: top weight, sets, reps, volume and time. Up is
`--hit` and down is `--miss`, the macro colours, as the owner asked — and he
listed a longer session with the heavier weights, so time is coloured the same
way. A figure missing on either side is shown as *not compared* rather than
counted as a change.

**A lift's history (b108).** Asked for by the owner on 2026-11-21, from a
list of improvements he was shown: the app kept every set and still could not
answer "is my bench going up?". *History*, on an open card's *Last* box,
opens a sheet (`#histSheet`, filled by `histHtml()`; nothing in it is
stored): the movement's best set each time it was done (`topSet()`, so five
pounds is worth a rep and a warm-up never counts), a line through the last
twelve (`HIST_SHOWN`), the best ever as a gold badge, a gold dot and a gold
row, *▲ Up 20 lb in 6 weeks* from the first point on the line to the last,
then the sessions newest first, *Today* on top. A best ever older than the
twelve is said under them in words. Gold, because a best ever is earned.

To draw one line through 135×10 and 145×8, each best set is **counted at the
best ever's reps** by the same rule (`histMeasure()`): at 8 reps, 135×10 is
145. The sheet says so (*Counted at 8 reps: 5 lb is worth one rep*) only when
the reps on the line differ. A lift never done with weight (dips, pull-ups at
body weight) is counted in reps. Up is `--hit` and down `--miss`, as Compare
has them.

**A history is one gym's.** For the reason *To beat* is: the fly is 150 at one
gym and 110 at another, and a line through both zigzags for nothing. From a
card it opens at the gym the card takes its targets from (`data-histgym`);
from the Log, at the gym it was last done at (`histScope()`). When it was done
anywhere else, a switch lists each gym it was done at and *Every gym*, and
*Every gym* names the gym on each row. A movement set to *every gym* (the
card's gym tag) has no switch, and neither does a phone with no gyms. A card
that is a first time at this gym, done elsewhere, has History under its one
line, and opens at the gym it was done at. Warm-ups alone are no history: a
movement with nothing but warm-ups has no button.

The *Last* box was read-only by design ("nothing in it is teal"). History is
now its one teal thing, on the *To beat* line's right, so the box is no
taller. Folded cards have no History: a finished card keeps only *Reopen*,
so nothing on it is hit by accident.

**Your lifts, on the Log (b108).** A card under Body weight: each movement's
best set the last time it was done, and its change over the eight weeks
before that (`liftsCardHtml()`), newest first, six and then *Show all*. A row
is one button that opens the same sheet. Its best set is gold, with a star,
when the last time was the best ever (and not the only time). Once is no
change, so its change is blank. `history` covers both ways in.

**The planned week split: a board of this week, between the workout clock
and today's split** (between where you train and today's split until b87,
when where you train moved to the bottom bar). Asked for by the owner, for two kinds of people. Someone who
plans gives each day of the week a split — Mondays back, Tuesdays legs —
by tapping that day's tile and choosing a split, *Rest day* or *Open*; the
choice is for every week (`store.week`, seven entries indexed by `getDay()`,
Sunday first whichever day the week starts on: a split's id, `PLAN_REST`, or
null for Open), says what it did and
offers Undo (rules 3 and 6), and *Clear plan* does the same for all seven.
Someone who doesn't plan leaves every day Open and trains from *Today's
split* as always. *Today's split* stays exactly as it was for both. From b104
the board's seven tiles start on the day Settings → *Your week* says
(`weekStartsOn()`, Sunday unless changed); the plan is kept by weekday, so
moving the first day moves no plan (`docs/ui.md`, *Weeks start on the day you
choose*).

**A tile says what happened before what was meant to.** `weekTile()` decides:
a day trained shows its first movement's split, the way the week strip
colours it, with a ✓ and a filled tag — today only once it is locked in,
because until then it is still going, and a day gone by as soon as anything
is on it, locked or not, because a forgotten Lock in is not a rest day. A day
gone by with nothing on it is *Rest*, whatever was planned. Today and the days
ahead show the plan as a ringed tag, or *Open*. None of this is stored: Open
turns into Rest at midnight because the day is over, and a Rest turns into
what was trained the moment it is logged.

**A day forgotten is logged after the fact.** Tapping a day gone by (or today,
seen from another day) offers *Log Sunday, Oct 18* — or *Open* when something
is already on it — which goes to that day so it is logged the usual way under
Today's split and locked in. Planning a day gone by changes every week from
now on, never what that day was.

**A plan is not history.** Nothing logged ever reads `store.week`, so rule 7
has nothing to guard here: a split that is removed, or replaced by loading
someone's routine, simply reads as Open (`plannedFor()` resolves ids against
`cats()` every time), and undoing the removal brings the plan back with it.
`store.week` rides along in a backup and a restore. The special day is never
planned, the same as it is never scheduled.

**Opening a day picks its planned split — once.** A day with nothing logged
opens on its planned split; `planPickedFor` remembers the day so a split
tapped after that sticks through every redraw, and the plan is left alone. A
day with lifts on it is left alone too. The week strip across the top marks a
planned day ahead with a ring in its split's colour. A planned rest day with
nothing logged says so where the movements would be, and the chips stay there
for training anyway.

**A plan for a Beginner (b114).** Designed with the owner through
2026-12-12, who checked the framework against four people of his own and
said it "matched me completely": a beginner is assumed to know close to
nothing, so the app builds the week and they change it after. Beginner setup
goes on from Your numbers to three steps (unless no gym days): *Where you
train* (b125, below), the training questions, and Your plan. The questions start with **how many days**, which
decides the shape, and that answer is the same `bGym` as days in the gym on
Your numbers, so the two never disagree; then how long (30 min to 2 hours, or
Not sure: 3 days, an hour), what they want most (Build muscle, Keep my
muscle, Get stronger, Lose fat), what to work on most (All over, Upper body,
Lower body & glutes), the rest of them (grow a little, or keep), and whether
they have lifted before. Someone new who picks more than an hour is offered
*Make it 1 hour*, and keeping it is theirs: the extra time is a warm-up,
warm-up sets, longer rests and cardio (the owner, 2026-12-06). Never a block,
because it isn't unsafe.

`gpBuild()` turns the answers into the plan. `GP_T` holds fifteen weeks of
workouts — 2 to 6 days for each of all over, upper and lower — written for
building muscle with time to spare: 2–3 days are full body, 4 upper and
lower or the focus's version, 5 upper/lower plus push, pull, legs, 6 push,
pull, legs twice, and the four people's plans are among them (`at` says which
days of the week, rest spread between). Passes then take sets away, never
add: each muscle group's week has a ceiling — **22**, "near 20" because past
it more sets add little (the owner chose the trimmed shoulders, 2026-12-12);
**8** for Keep my muscle, about a third of the work of growing (6–8); **6**
for the rest when they asked to keep it — trimmed from isolations first, down
to nothing, then compounds, never under 2 sets while anything else can go (a
single set of squats is no way to keep legs), and never from a movement for
what they asked to grow when it is the rest being trimmed. Then
time: about 3 minutes a set and 5 to warm up, at most 20 hard sets a workout,
18 for someone new; what they want least and the small movements go first,
and a movement for what they want to grow keeps 2 sets. Someone new also gets
a machine for a barbell lift (`GP_NEW`), the heavy reps lighter, and 2
learning weeks of 2 sets each. Nothing at the hardest level goes to someone
new: Hanging Leg Raise was missing from `GP_NEW` until b124 and was in 69 of
their 225 plans, so `beginner` now checks the level of every movement in every
plan. A plan already in use keeps it; Swap changes it. Reps and rest come from the movement's kind
(`GP_KIND`) and the goal: Get stronger is heavier for fewer reps. The bars
count sets the way the recovery map does, from `worksOf()`, helpers half, in
ten groups a beginner knows (`GP_GROUPS`); a press's front shoulders are left
off Shoulders, since pressing covers them and counting them would cut the
raises. Lose fat keeps the full workouts, said so: lifting keeps the muscle,
and the weight comes off through what you eat.

Your plan shows the week as rows (*Your plan, a day at a time*, below), the sets
each week as bars with marks at 10 and 20, and why in a few sentences, both
folded since b128, all worded as information ("from published training guidelines", "not medical
advice"). It says which splits it replaces. **Use this plan** (`gpApply()`)
makes each workout a split with its movements on its list, the week's plan
(`store.week`, the other days Rest), `gymGoal` the days, and keeps the sets,
reps and rest in `store.gymPlan` (`at`, the answers, `days` by split id) for
the Gym tab; the splits it replaces keep their names in `store.retired` for
anything logged under them (rule 7). One Undo puts back the splits, their
lists, the week, the plan and the gym days. On the Gym tab a Beginner sees,
under the planned week, *Your plan* with the week it is (*Week 1 of 2
learning weeks*), an i, and the day's planned movements with sets × reps and
rest — only those still on the split's list, and 2 sets in learning weeks —
with *Change my plan*; with no plan, *Build my plan*, both opening the two
steps alone (`showProfile("plan")`). Pro sees none of it. The plan travels in
a backup with the routine and the week. Swaps and the movement list came in
b115 and the card in b116 (below).

**Your plan, a day at a time (b128).** Agreed on 2026-12-24 as pictures. Each
row says what the day works in plain words (`gpDayWords()`, read from its
movements, so a swap changes them; "heavier" said nothing to someone new), the
gym when there is more than one, and about how long with that day's cardio
(`pfPlanCardio()`; calories show as the longest they can take). A day opens on
everything in it: *Where*, *How long* for that day alone (`gpBuild()`'s third
argument, a budget of its own), each name opening its how-to (`howToHtml()`,
the card's own words), *Swap* in place with what that gym has, *Take it off*,
*+ Add a movement* by what it works or typed, and *Move to another day*, where
a day that has a workout trades with it. Two alike back to back are said,
never stopped.

Changes are kept as what was done, not as a finished plan: `pf.ed` holds a
day's time and a list of swaps, additions and removals, and `pfPlan()` builds
the plan from the answers and makes them again. So another gym or another
length for that day keeps them, and one that no longer fits (the gym can't do
it) is passed over. They belong to the answers (`pfEdSig()`): different answers
are a different plan and start clean. They are saved as `gymPlan.ed`, so
*Change my plan* opens on the plan as it is, days included. A swap made on the
Gym tab later isn't in there; using the plan again builds without it, as
before, with Undo.

**When the plan starts (b128).** Today, Monday or a day within 60, asked where
the plan isn't under way. It is `gymPlan.at`, and a later one also keeps the
day it was made (`set`). Until then `gpWaits()` is true and `plannedFor()` of a
date gives nothing, which is what keeps every screen from calling a day before
the start missed or behind: the Gym tab says when it starts with *Start today
instead* (today gets its workout, or the first one if it would rest), Cardio
starts with it (`cardioPlan.at`), a week wholly before it has no goal
(`gymWeekIdle()`), and the week it starts in counts from that day. Asked with a
weekday number, `plannedFor()` still answers, because the board is the plan.

**The movement list (b115).** Asked for by the owner on 2026-12-08: assume
a beginner knows little to nothing about movements, so the app keeps its own
list of about 150 common ones, offline, and he reviewed it before it shipped.
`MOVE_INFO` holds each one's pattern (the way the body moves, which is what
makes two give the same result: a hip thrust and a glute bridge both drive
the hips up), kind (the reps: heavy, compound, isolation, light, abs, or a
hold that is timed), level (1 a machine or the floor, 2 some balance or
control, 3 a barbell lift or a hard bodyweight one), equipment and what you
need in words, and whether it is one side at a time (its reps are then *each
side*). `MOVE_HOW` is the how-to in three parts — the steps, where you should
feel it, the one thing to watch for — for the card in a later build. Every
movement on it is in `MOVE_WORKS` too, and `GP_KIND`, the plan's kinds, is
read from it. Conditioning stays off it: cardio is its own tab. A name the
list doesn't know stays the owner's own and is never matched to it by guess.

**Swap (b115).** A Beginner's plan on the Gym tab has *Swap* on each of the
day's movements, and a card with nothing logged on it has *Swap* beside
Remove. There is no question about why: no machine, it's taken, it hurts or
you don't like it all get the same list (the owner, 2026-12-08), and one quiet
line says what to do about pain. `swapOptions()` puts the same pattern first,
tagged *Same result* — up to four from the gym, then one needing nothing or a
band, so someone with no machine free still has a way — then movements for
the same main muscles, tagged *Close*, the more of them shared the closer;
never the movement itself, never one already in that workout, and no timed
hold standing in for reps outside the abs. Each keeps the planned sets; one
done with a band or your body alone gets the light reps (12–20) instead.
*Just today* (or *Just Saturday*, for a day ahead) is the day's: `d.swaps`
maps the planned name to the new one, the plan's list shows it in its place
(*instead of Hip Thrust*), and Add movement offers it without adding it to
the split. *From now on* changes the split's list in place and the plan's
sets and reps. Either way a card for it that day with nothing on it takes the
new name; sets already logged keep theirs (rule 7). The toast puts when
first — *Today: Glute Bridge for Hip Thrust* — so it says it before it runs
out of room, and one Undo puts it all back. Pro sees none of it.

**Finding a movement by what it works (b115).** Under Add movement a Beginner
also gets *Or find one by what it works*: ten chips, the groups of the plan's
bars, and a tap lists that group's movements — those working it most, alone,
first, then the easiest to learn — each with what it needs and how hard it is
to learn. A tap adds it to the day and to the split's list, says so, and the
card appears just above the box.

**A Beginner's card (b116).** Any movement on the list gets it, for a
Beginner, on a day not locked in (`begCardPlan()`, `begCardHtml()`). Under
what it works: the plan's sets × reps and rest (a movement added by hand gets
3 sets of the list's reps; in the learning weeks, 2), with an i saying what
the numbers mean. Then, never done before, a tip for the first weight —
about three reps past the top of the range, stopping at the top — or, for a
hold or a bodyweight movement, its own words; the card's old *First time
logging this one* line goes, since the tip says it. *How to do it* and *Swap*
sit side by side; the how-to is `MOVE_HOW`'s steps as a list, where you
should feel it, what to watch for, and to ask the staff, and it starts open
in the learning weeks (`howOpen` keeps what was tapped). Today starts with a
row for each planned set (`todayRows`'s `want`), the technique box hidden
(still there, for a card's sets to keep theirs), and a hold's row asks for
*sec*. **Time to go up:** when every working set last time was at one
weight, at least the planned count (two in the learning weeks), each at the
top of the reps, the card says so and fills the rows with the next weight: 10
lb more for a barbell squat, hinge, hip thrust or lunge, 5 for the rest, the
smallest steps most gyms have. One set short of the top, and it waits. **The
rest timer starts on its own** for a Beginner (`restAutoOn()`) until they
choose in Settings; Pro's default stays off. Pro's card is unchanged.


**The learning weeks start with the first workout (b124).** `gpWeekNo()`
counted from `gymPlan.at`, the day of setup, so someone who set up and went
to the gym two weeks later was in week 3, on the full sets, having had no
learning weeks. It now counts from the first day on or after `at` with a set
logged, worked out from the log each time (so Undo needs nothing), and is week
1 until then. A row put on with no set is not a workout.

**Where you train (b125).** Asked for by the owner on 2026-12-21, setting
himself up as the example Beginner: he goes to 24 Hour Fitness and to an
apartment gym with dumbbells, a barbell and a cable, and a plan of machines
the second doesn't have *may cause more harm than good, because I'll spend a
lot of time switching*. So setup has a step before the training questions
(`PF_WHERE`, `pfWhereHtml()`): lifted before or not (moved here, because it
decides whether a squat rack is worth asking about), then every place they go.
A commercial gym is taken to have everything, his call, with *Missing
something here?* for the one that doesn't. A small one is ticked: dumbbells,
barbell, pull-up bar, bands, the bench, the cable, five machines, and *+
Something else*, a page with search, the rest by body part, and a machine of
their own with what it works. That page exists because of his question *what
if my apartment has a machine, like a leg extension?* — **a trimmed list always
keeps a way to add what's missing**. Only things that change a plan are asked;
a spotter, a straight bar and *some machines* were cut for changing nothing.
No equipment at all is a later build: for now it says to skip the plan.

A gym in `store.gyms` gains `kind` (`big` or `small`), `have` (a small one's
ticks), `no` (what a big one lacks) and `own` (names, their muscles in
`store.muscles`). A gym with no `kind` has never said, and is treated exactly
as before b125. `GEAR` names the equipment, and `MOVE_GEAR` says what each
movement needs: a list of alternatives, each a set of keys, so a goblet squat
is a dumbbell *or* a kettlebell. `gymHas(g, name)` answers for any name; one
the list doesn't know is taken as possible, unless it is another gym's own
machine. **A tick never blocks logging anything.** `beginner` and `gyms` fail
if a new movement is added to `MOVE_INFO` without its gear.

`gymFit()` finds the stand-in: the same pattern first, then a near one
(`GEAR_NEAR`), weighted before bodyweight, never the hardest level for someone
new, never one already in the workout. `gpFitDay()` fits a day and keeps what
the plan meant in `x.o`, so moving the day to a gym that has it brings it back.
A movement nothing there can stand in for leaves, and its sets go to one that
trains the same muscle; a workout left with one or two movements is filled
(`gpFillDay()`). When some muscle can't be worked at all, Your plan says which,
and what would. Five movements were added for gyms without the machines:
Dumbbell Floor Press, Bent-Over DB Row, Cable Leg Curl, Dumbbell Leg Curl and
Hanging Knee Raise.

**A gym for each day (b125).** With two gyms, `gpSpots()` puts each day where it
changes least, the small one getting a day when fewer than half its movements
would be swapped, and every gym at least one. `gymPlan.gyms` maps split id to
gym id; `planGym(key)` reads it, and `dayGym(TODAY)` asks it before
`store.gymLast`, so today's targets come from the gym the plan has it at. It
is changed on Your plan and on the week's board (*Lower is at*): `gpMoveDay()`
refits the day for good.

**Choose gym on a planned day** swaps, for that day only, what the gym can't
do (`dayRefit()`), through the same `d.swaps` as *Just today*. `d.gymSwaps`
remembers which ones the gym changed, so going back removes those and keeps a
swap they made themselves. A movement with a set logged stays as it is, and so
does a workout under way when the *plan* is changed (`todayGoing()`), both
rule 7. *From now on* in Swap drops `x.o`: that movement is theirs, and no gym
puts the old one back.

**What's there** in Edit gyms (`showProfile("gear", null, gid)`) opens one gym's
list, for Pro too. Saving it refits the plan's days there. Logging a movement
the gym hadn't said it could do adds the fewest ticks that explain it
(`gymLearn()`), said, with an Undo that keeps the set. For Pro nothing changes
until a gym says what it has; then Swap appears on an empty card there.
`swapOptions()` and *find one by what it works* put what's there first, their
own machines among it, and mark the rest *Not at Apartment* rather than hide
them. A plan from before b125 is asked once, on its card (`#gpWhereAsk`);
*Not now* sets `store.whereAsked`. Saying where then fits the plan as it is,
edits and all, and never rebuilds it.

Removing a gym the plan uses moves its days to one that's left and refits them
(`gpLeaveGym()`), in the same Undo.

Barbell squats and bench presses say in their how-to to set the safety bars or
ask for a spot. The training questions end with a line to check with a doctor
when pregnant, with a heart condition, or after an injury or surgery.

**Which days (b126).** The plan questions were gone over with the owner on
2026-12-21 for *different possibilities*: a nurse on shifts, someone with a
routine already, one part wanted most. How many days comes from *Your
numbers* and is said, not asked again (`#pfGSays`, *Change* opens 1 to 6);
under it are the seven days with the usual ones picked. Tapping one changes
the count too (`pfDayTap()`), one at least and six at most, and says why at
either end. Two workouts for a lot of the same muscles on days in a row
(`gpTight()`, `gpShare()`) are said, never blocked, with *Space them out*. Six
upper-body days are alike in a row whichever six they are, so nothing is said
when the usual week has the same trouble. The answers are `ans.when` and
`ans.on`, and `gpInOrder()` puts the workouts on the days in their order.

**Whenever I can (b126).** No days at all: `gymPlan.flex`, an all-null
`store.week`, and `plannedFor()` answers for today alone with the split
trained longest ago (`gpNext()`), so one done out of turn doesn't lose the one
that was owed. The board says *In order, whenever you train*; a tap on today
picks another as next (`[data-setnext]`, kept in `gymPlan.on` for that date).
Nothing is ever missed, cardio goes *After each workout*, and the week's count
is still theirs. The day after a workout it says resting first is fine.

**A missed workout (b126).** `gpMissed()` looks back three days (`GP_BACK`)
for a planned day with nothing logged, oldest first, and *Your plan* asks
once: **Do it today** or **Skip it**, both with Undo. Do it today
(`gpCarry()`) puts it on today, moves what today had to tomorrow and so on
until a rest day takes the last of them; two alike keep a day between when
there is room. It is written as dates in `gymPlan.on`, never into
`store.week`, so the next week starts as planned, and the board says why a
date differs (`#wbMoved`). Not asked: once today has begun, when it was
trained since or something else was logged that day, before the plan began, a
day whose split was changed by hand (`setPlan()` puts recent ones in
`gymPlan.skip`), or a second one the same day. Pro is never asked. Both lists
drop dates older than four weeks.

**Something specific (b126).** *What do you want to work on most?* has
*Something specific*: one or two of six parts (`GP_EXTRA`: chest, back, shoulders, arms, glutes, abs), kept in
`ans.extra` with a whole-body plan. `gpAddExtra()` aims each at half as many
sets again and at least 10 a week, 20 at most, turn about between the two,
adding no more than a quarter of a workout and giving them no more than half
of one; the trims for time then take from the rest first. The words
(`pfExtraSay()`) read the real before and after off the built plan, so when a
short workout can't hold two parts it says which one gets less. The first
version gave biceps nearly every added set and halved other muscles at 30
minutes; `routine` builds 2,016 of these plans. Abs say they show more as body
fat comes down, because no number of sets does that.

**I already have a routine (b126).** Folded under the plan questions: no plan
is built, cardio is still asked, and the Gym tab's tour says how to add their
own days or load a routine code.

**Goals and time, trimmed (b126).** *Lose fat* and *Keep my muscle* made the
same workouts as others, so the goals are Build muscle, Get stronger and Stay
fit and healthy (`keep`); 90 minutes and 2 hours became *1 hour or more*. A
plan saved with an old answer still reads, and `pfTimeFix()` maps it when the
questions open again.

**One gym day, and seven (b124).** *Your numbers* offers None to 7 days and the
training questions offered 2 to 6, so 1 or 7 arrived with nothing picked. One
day is now a plan (`GP_T[focus][1]`, the whole body in one workout, saying a
second day is the first thing to add); 7 arrives as 6 with a line on why there
is a rest day. The two questions are one answer, so a change on *Your numbers*
comes along too.

**Start workout puts the plan's day on (b122).** From the end-of-build
walk-through: a Beginner's plan card listed today's movements, but logging
them meant Add movement five times, and the hint under it was Pro's *Pick a
split above*. Now, on a planned day with nothing logged, the hint says to tap
Start workout, and Start workout puts the day's movements on
(`gpDayMoves()`, the day's own swaps kept), each card with a row for every
planned set, said on the bar with Undo. Learning weeks are 2 sets of every
movement, as setup says, even one the plan gives 1. A plan started midweek
counts only its days left that week (`gymWeekTarget()`), on the Gym tab and
in the week wrap-up, and says the day it began.
**A special day is outside the routine on purpose.** Asked for from home:
two pairs of dumbbells and no machines, so no Back / Bi / Tri day — biceps and
shoulders instead — and the same for yoga, or a friend's workout. `SPECIAL` is
a built-in day, not a split: its chip sits after the splits, `cat()` always
knows it, and it is never renamed, removed, scheduled or exported with a
routine. Its Add movement list offers every split's movements, grouped by
split, plus its own; borrowing one leaves the splits' lists alone
(`allMoves()`), a new name typed there is kept as the special day's own, and
the minus only takes off its own.

**Its lifts still count, because history is by name.** "Hammer Curl" at home
is "Hammer Curl" at the gym: `lastTime()` never looked at the split, so the
home session is next time's *Last* and its *To beat* — which by the owner's
five-pounds-a-rep rule makes a light, high-rep home set a real target: 25×20
is worth more than 35×10. What it must not do is stand in for a split's
session: `compareHtml()` leaves special lifts out when it finds the last
session of the same split, so the next back day is set against the last real
back day, while each movement is still set against the last time it was done,
wherever that was. On the special day itself there is no session to compare,
and it says so. A day with only a clock — yoga — can be locked in, which banks
its time, and the calendar calls it a session rather than "no gym".

**Notes: one for the day, one on each movement.** Asked for from the gym:
*at home* or *hotel gym* for the day (`d.gymNote`), and *last set was really
hard* on a movement (`l.note`). They are the context that explains a number when
you look back at it, so both come back in next time's *Last* box — the day's
in brackets after its date, the movement's in quotes under its sets — and the comparison and the calendar day's title name the day's.
The day's note is offered under the clock and stays writable after *Lock in
the day*: "trained at the hotel" is often only worth saying afterwards, and it
changes no lift. A movement's is written on its open card, just above Done,
and read everywhere else. Saving an emptied note is how one is taken away, and
every save says what it did through `offerUndo()`. Their quiet labels are
`--ink-2`, not `--ink-3`: the day's sit on the page's ground, where ink-3
measures 4.3:1.

**The set to beat.** Asked for from the gym: starting a movement, what is the
number to pass? Every open card carries it under *Last* — last time's best
set, never a warm-up — as *To beat · 145×8*. When one of today's sets goes past
it the line turns gold (`--hit` green until b108) and reads *↑ Beaten · 145×9 over 145×8*, and the
folded card keeps it, so tapping Done does not take the moment away.

**Five pounds is worth one rep — the owner's rule, not a formula from a
book.** In his words, 150×7 is the same as 145×8, and 145×10 beats 150×7. So
`setWorth()` counts a set as its reps plus one for every `LB_PER_REP` pounds,
`topSet()` takes the set worth most (the heavier of two worth the same,
because that is the one that was on the bar), and `beats()` means worth more.
Worth the same is a match, not a win, so 150×7 against 145×8 stays *To beat*.
The same rate settles what he did not spell out: 145×9 beats 150×7, because it
is worth 150×8. And it picks the target as well as judging it — 30×12 is last
time's best over a heavier 35×6 — because a target chosen by weight alone
could be "beaten" by a set worth less than one already done last time.

The first version was stricter: more weight for at least the same reps, or
more reps for at least the same weight, and anything else was a trade it
would not call either way. He answered that with the exchange rate, which is
the better rule because it decides every case.

**Pounds or kilograms (b127).** Asked for by the owner on 2027-01-01: a
preference in Settings, and a weight typed in the other one turning into it on
the way in. (He also asked for a converter; it waits for later, his call the
same day.) Settings → *Weights* is `store.bwUnit`, the switch the Log's weight
card and the profile already had, so there is one preference and not three;
`setUnit()` is behind Settings and the Log's.

A set's `w` is **always pounds**, like `d.bw`. One typed in kilograms also keeps
the number typed, as `s.kg`, so 82.5 kg is never 82.4 after a trip through
pounds. Everything that shows, adds up or compares a set's weight goes through
`setW()`, its weight in the preference; nothing reads `s.w` directly but the
code beside it. Comparing the number *shown* is on purpose: 63.5 kg is
139.99 lb, and a card that reads 140 against 140 has to say *Matched*. In
kilograms `perRep()` is 2.5 kg, the same step of plates as five pounds.

**What a card is typed in** is its own switch, *lb / kg* beside *Today*:
`typeUnit(movement, gym)`, because a stack marked in kilograms stays marked in
kilograms whatever anyone prefers. `store.typeIn` holds only the ones that
differ from the preference, by gym and movement, so a card nobody touched
follows the setting. Typing in the other unit puts *65 kg = 143.3 lb* under the
row (`.teq`) as it is typed. Tapping the switch keeps a number already typed and
reads it the new way: it came off the machine, and only its unit was wrong. The
profile's switch converts instead, because there the weight is the person's own.
The set sheet has the same switch, for a set logged in the wrong one. *On the
bar* follows what the card is typed in (a 20 kg bar and `KG_PLATES`), and so
does a Beginner's *go up*: 2.5 or 5 kg, and a weight typed in the other unit
lands on the nearest real step rather than on 148.3.

Every box for a weight reads a comma as a decimal point (`numW()`): a phone set
to one types 82,5, and `parseFloat` alone makes that 82.

**Lifts from before had no unit.** The box said lb, and someone who thinks in
kilograms may have typed kilograms into it. So the first time the app is in
kilograms with such a lift in the log, a sheet shows a few of them and asks
which they were (`maybeLiftAsk()`): once, with Undo, and only an answer closes
it. *Kilograms* keeps every number as typed and gives it its unit
(`setsToKg()`'s rule); *Pounds* changes nothing. `store.liftsIn` is the answer,
and from then on a set with no `kg` is pounds. Nobody in pounds is ever asked.
`mergeInto()` reads a backup with no `liftsIn` the way this phone answered, or
an old backup would bring kilograms back in as pounds. A phone in kilograms with
no lifts of its own settles the question by itself, so a backup like that
brought onto one is asked about then. `units` covers all of it.

**Every way past it counts — but it is no longer spelled out.** One number was
not enough: a light, high-rep day at home made the gym's target 25×20, and
"beat that" read as "outdo it with heavier dumbbells". The owner's answer was
the three ways a lifter actually progresses, each of which counts: the next
tier of weight at the same reps (`LB_PER_REP`), one more rep, or one more set
at that level. All three are still how a movement is *Beaten* — `beats()` and
`setsAtLeast()` are unchanged, so a light home day's 25×21 still beats 25×20.
The set is counted by the same rule: any set worth at least the target is a set
at that level, so 140×9 counts toward "a 3rd set of 145×8". An extra set beats
it only when no single set already has, and reads *↑ Beaten · a 3rd set of
145×8*.

What went is the line that listed them under *To beat* (*+5 lb 150×8 · +1 rep
145×9 · +1 set a 3rd set of 145×8*, `.beat-ways`, and the same text in the set
sheet, `#seWays`). The owner asked on 2026-10-14 for it to go, because the card
was too busy; *To beat · 145×8* and the *↑ Beaten* lines stay exactly as they
were. The rows of *Last time, set by set* do that line's job a different way:
they show the set to match, set by set, instead of three ways to pass one. The
checks that looked for the line now assert it is gone (`sweep`, `darkcheck`),
so it cannot drift back on unnoticed.

Any tag rides along with the number, so `120×12 rest-pause` never passes for
a straight set of twelve. A finished day shows *Beaten* where it was and
nothing where it was not: *To beat* with nothing left to do about it is a nag.

**The target is from the same gym.** The owner trains in two places, and the
same movement on different machines is a different number: the fly goes 150
for reps at the apartment gym and 110 at 24 Hour Fitness, so one target was
wrong at both. `store.gyms` holds `{id, name, tag}` (and from b125 what is
there, *Where you train*), chosen under the clock
(*Training at*), and a day carries `d.gym`. `lastTime(movement, before, gym)`
then counts only days trained there. Today with nothing chosen is wherever he
trained last (`store.gymLast`, via `dayGym()`), and `stampGym()` writes it onto
the day the moment anything is logged, so the record says where even if the
default moves on. Choosing on a past day puts that day right and leaves
tomorrow's default alone.

The gym is a **tag beside the name** (`Pec Fly · APT`), never part of it.
That was his choice over a suffix in the name: with a suffix every movement is
in the list twice, a new tag means renaming history, and dumbbells could not
share numbers. That last point is what **Every gym** is for: a dumbbell weighs
the same everywhere, so the gym tag on an open card is a switch (b100; it was
the set sheet's *Targets from* row, which a logged set still shows): one tap
takes a movement's numbers from any gym (`store.gymShared`, by name), the tag
reads *every gym*, and the change says so with undo, because it changes what
*To beat* means. New movements stay separate per gym. He picked that default because
it is the safe one: a machine nobody flips never shows another gym's target.

Never done at this gym, the card shows where it was done, with the numbers,
and says *not a target here*. It never shows them as *To beat*. A day nobody
marked is the same: never a target at a gym, only a reference. When the first
gym goes in, the app asks once where the earlier workouts were
(`store.gymAsked`). Marking them is one undo; leaving them unmarked is too.

Rule 7 with a third noun: a removed gym's name goes into `store.gymsRetired`,
and its days say *a gym you no longer train at* on the Gym tab and the
calendar. Renaming keeps the id, so history follows. *Compare with last time*
looks for the last session of the split **at the same gym**. With no gyms at
all, nothing changes from before, so a phone that never adds one never
notices the feature.

**Last time, set by set.** Asked for by the owner (issue #5): *To beat* gives
one number, but in the gym the question is "what did I do on this set last
week?". He was shown four ways to answer it on the card, picked one, and
changed one thing of his own: keep *To beat*, take the suggestions line away.
Since b100 (his layout, *Today's sets are rows*, above) it is a box of its own
on an open card with a last time at this gym (`prev`): *Last at APT · Oct 7 ·
1h 37m session (felt strong)* (the gym, the date, how long that whole session
took from the day's banked `workoutMs`, and the day's note), then one line per
set, `Set 2 · 100×15` (a tag reads `60×15 warm-up`, and normal says nothing),
then the movement's own note in quotes, then *To beat*. Nothing in it is
tappable and nothing is teal, because teal means you can tap it. Today's
numbers are not in it any more: they are the rows under it, each logged row
with its label (`= Matched` grey, `↑ Beat` gold, `↓ Short` grey). From b108 a
beaten set is gold as well, its numbers, fill and edge (`docs/ui.md`, *Gold
means you earned it*); it was `--hit` green before.
`lastPlan()` still does the pairing, and the rows and the labels both read it.

**A first time at this gym** still shows only the other gym's numbers, on one
line ending *not a target here*, and no box: another gym's numbers are never a
target, and laid out as sets they would read as one. Its one row to do is empty
(*lb*, *reps*). A folded card has no box and no rows. A locked day closes every
movement that has sets, so the one left open has none. It keeps its *Last* box,
to read, and has no rows to fill in and no − Set or + Set.

**Pairing is by kind, in order.** The i-th warm-up today pairs with the i-th
warm-up last time, and the i-th working set (anything that is not `warmup`)
with the i-th working set. Paired by position instead, one extra warm-up today
would shift everything below it by one: a Matched becomes a Short, and the rows
to do hold the wrong sets. By kind, the extra warm-up is a logged row with
nothing to measure it against, and the working sets still meet their own. The
label is `setWorth()`, the owner's five-pounds-a-rep rule, so more is Beat,
equal is Matched, less is Short. *Next*, the first row to do, follows
progress: the set after the furthest one done today. It was first written as
the first set with no partner, which offered a skipped warm-up again after the
working sets had begun, and filled the pop-up with it. Lexi caught it in
review. A logged row always shows its own tag, since it is today's record.

**The rows start where last week did.** Each row to do holds the numbers of
the set of last time it stands for, as grey placeholders, and starts on its
tag: row 4 reads `200 × 10`, row 1 `60 × 15` and *warm-up*. With nothing typed,
its check logs exactly that, which is the one-tap set. Without one (past last
time's sets, or no last time) a row holds the numbers of the row above it, as
the set sheet's weight-of-the-set-before always did, since sets so often
repeat. From b100 that includes the reps, because the check now logs whatever a
row holds. Before b100 this was the set sheet's pre-fill, with a line naming
the set it came from (*Last time, set 4: 200×10 · APT · Oct 7*). The line went
with the sheet's add mode: each row now sits under the *Last* box it was
filled from.

**Typing replaces what is in the box.** Typing 12 over 15 gave 1512, because a
focused field puts the caret at the end. Focusing a row's weight or reps selects
what is in it (`selectAll()`, in a timeout, because the tap places its caret
after the focus event). What is typed before the timeout runs is the start of
the new number and is left alone: the box is selected only if it still holds
what it held when it was focused. Selecting it regardless had the next digit
typed over the first, 185 going in as 85, which only a machine is quick enough
to do (`sweep`, 2026-11-16; `docs/testing.md`). A grey placeholder is not in the box, so
typing over one is just typing. A set being *changed* in the sheet keeps the
old behaviour, a caret where it was tapped, to fix one digit.

**The grey numbers follow, and a typed number stays.** *Every gym* (the gym
tag, below) and changing the movement (the card's ▾) both change which last
time applies. The grey numbers are placeholders, so they simply follow the new
last time, and a number typed into a row is kept because drafts are keyed by
the row's place on the card. Typing the weight, then switching to *every gym*,
fills the reps in grey and keeps the weight. Switching back to a gym with no
last time leaves *lb* and *reps* in grey and keeps the weight typed. Before b100
the set sheet did this with `setEditing.put`, which remembered what it had
written into each field.

`sweep` covers all of it with one four-set history, as `Leg Extension`: the
*Last* box's head, sets, note and *To beat*; four rows holding 60×15 warm-up,
100×15, 150×15 and 200×10; one tap logging the warm-up as a warm-up; Enter from
the reps logging; typing replacing a typed 15; matched / matched / short; a draft
kept through a redraw; + Set and − Set and the count; a set worth more reading
Beat in `--hit`; − Set never taking a logged set; an extra warm-up not shifting
the working sets; a skipped warm-up not offered again; two gyms giving a *Last*
box only from the gym you are at; the gym tag switching with undo; a typed
number kept through *every gym* and through changing the movement; and folded
and locked cards. `darkcheck`'s fixture paints matched, beat, short, a next
row, a row to do and the count, and fails if one is missing; `mobile` fits a
six-set history and today's rows on every phone size.

**What a movement works (b88).** For the recovery body map, every movement
needs its muscles: the main ones and the ones that help. Movements are the
owner's own names, so there are three ways to know, in this order, and
`worksOf()` says which it used: what he has said (`store.muscles`, keyed by
`moveKey()` — case, hyphens and spacing do not make a different movement),
the built-in `MOVE_WORKS` (every name the Coach library and the starter lists
suggest), or a guess from the words in the name (`MOVE_GUESS`, first match
wins, so the narrow rules come first: a dumbbell kickback is triceps before
"kickback" is glutes, a leg curl hamstrings before "curl" is biceps, a rowing
machine cardio before "row" is back). A guess says so on the card — *a guess
from "row"* — because a guess passed off as fact is how a wrong number gets
trusted. A name none of the three place asks, once: *What does this work? Tap
to say*. The sheet's sixteen muscles cycle main → helps → off; nothing is
written until Save, which says what it saved and can be undone (rules 3 and
6). The answer is kept by name, so it holds for every day the movement was
or will be logged, and a restore adds the backup's answers without
overwriting this phone's. *Change* on any card starts from what the app
believes and wins over the list from then on.

**The recovery body map (b88).** Asked for by the owner: after a workout, the
body coloured by what needs recovery. Locked in, *Day complete* shows the
figure front and back, and under it each muscle with its sets and roughly how
long until it is ready — colour alone says nothing to a colour-blind eye, and
the list gives the numbers. Counting (`dayMuscles()`) is in working sets:
warm-ups are out; a helping muscle counts half, the fractional counting that
matched results best across 67 studies (Pelland et al. 2024, a preprint); a
set to failure, drop, rest-pause, myo-reps, forced, negatives or AMRAP counts
one and a half, because going to or past failure is what the recovery studies
tie to a slower recovery (Pareja-Blanco et al. 2017, 2020). Red from 6 sets
(about 3 days), yellow from 3 (about 2), green under 3 (about 1), untrained
grey. No study gives a "this many sets, this many days" chart, so these are a
reasoned estimate and the card says so: *a guide from your sets, not a
measurement*. A movement nobody has placed is named on the card rather than
silently left out, and counts once answered.

The figures are drawn for this app (`BODY`, `HAIR`, `bodySvg()`): a
200 x 432 box, each shape the left half and mirrored, muscle shapes carrying
their muscle id. The female figure is the same shapes narrowed through the
shoulders and waist and widened at the hips, with its own chest and hair.
The profile picks the figure (`bodyFig()`: male, female, or Other's chosen
equation); with nothing to go on, the card asks once and keeps the answer in
`store.bodyFig`. Colours are the app's own tokens, so both themes follow.
`muscles` is the suite.
