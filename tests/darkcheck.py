"""WCAG contrast, measured off the rendered page.

Two passes. The first follows the phone's own light/dark setting with the
default accent, which is the media-query path. The second chooses every accent
in both themes through Settings, which is the data-theme / data-accent path —
the one a person who picks a colour actually runs.

The fixture carries every state that sits on the soft accent tint: a combined
meal, a checklist with one item ticked, a running workout clock, and an open
estimate review. It used to carry none of them, and "5 g" on a ticked checklist
row shipped at 4.08:1 in b36 because nothing ever ticked one. A contrast suite
only measures the states its fixture puts on screen.
"""
import fakeai
import answered   # every page has said 18 or older: tests/answered.py
import rooms      # Pantry is a section of Macros since b99: tests/rooms.py
import logways   # Macros' ways in are on the plate's sheet: tests/logways.py
import gymways    # the Gym's bottom bar opens its boxes: tests/gymways.py
from playwright.sync_api import sync_playwright
import os, time, datetime, json

d = os.getcwd().replace("\\", "/"); d = "/" + d if d[1:2] == ":" else d
T = datetime.date.today().isoformat()
G = {"cal": {"dir": "-", "v": 2000}, "pro": {"dir": "+", "v": 150}}


def fixture(theme=None, accent=None):
    s = {"days": {T: {
            "food": [
                {"id": "a", "cal": 520, "pro": 46, "note": "Eggs and oats"},
                {"id": "m1", "note": "chicken and rice", "items": [
                    {"id": "i1", "cal": 284, "pro": 53, "note": "Chicken breast · 172 g", "est": True},
                    {"id": "i2", "cal": 205, "pro": 4, "note": "White rice · 158 g", "est": True}]}],
            # an open movement, a finished one with its time, and one finished
            # untimed — the folded card only exists after Done is tapped
            # a superset: its bracket, label and Split sit on their own ground
            "lifts": [{"id": "g1a", "cat": "back", "movement": "Dumbbell Curl", "ss": "g1",
                       "sets": [{"w": 30, "r": 12}]},
                      {"id": "g1b", "cat": "back", "movement": "Barbell Curl", "ss": "g1",
                       "sets": [{"w": 60, "r": 10}]},
                      {"id": "l", "cat": "back", "movement": "Barbell Row", "note": "Grip gave out on the last set",
                       "sets": [{"w": 135, "r": 10}, {"w": 95, "r": 8, "tech": "drop"}]},
                      {"id": "l2", "cat": "back", "movement": "Lat Pulldown", "note": "Slow negatives", "sets": [{"w": 120, "r": 10}, {"w": 120, "r": 9}], "doneAt": 1, "lapMs": 452000, "closed": True},
                      {"id": "l3", "cat": "back", "movement": "Seated Cable Row", "sets": [{"w": 100, "r": 12}], "doneAt": 2, "lapMs": None, "closed": True},
                      # a special day's movement: its own colour on the spine, tag and Done
                      {"id": "l4", "cat": "special", "movement": "Hammer Curl", "sets": [{"w": 25, "r": 20}]}],
            "supps": {"s1": True},                       # one ticked, one not: both states
            "workoutStart": int(time.time() * 1000) - 45 * 60000,
            "gymNote": "Hotel gym, dumbbells only",
            "gym": "gA",
            "cardio": [{"id": "c1", "type": "Incline walk", "min": 30, "dist": 3.1, "cal": 265, "t": 1}],
            # a check-in on the Progress tab: its row, its sheet, and the Log's marks
            "prog": {"at": 1, "note": "Felt lean today"},
            "updated": 1, "goal": G}},
         "gyms": [{"id": "gA", "name": "Apartment gym", "tag": "APT"}, {"id": "g24", "name": "24 Hour Fitness", "tag": "24"}],
         "gymLast": "gA", "cardioTypes": ["Incline walk", "Bike"], "moves": None, "coachOn": True, "goal": G, "region": "United States",
         "supps": [{"id": "s1", "name": "Creatine", "dose": "5 g"},
                   {"id": "s2", "name": "Zinc", "dose": "50 mg"}],
         # sorted and not: the tabs, a heading, the hint and Sort in the
         # accent all exist only once the pantry has sections in it
         "pantry": [{"id": "p", "name": "protein coffee", "serveQty": 1, "serveUnit": "bottle",
                     "serveG": None, "sCal": 130, "sPro": 30, "aliases": []},
                    {"id": "p2", "name": "Eggs", "serveQty": 1, "serveUnit": "egg",
                     "serveG": None, "sCal": 72, "sPro": 6, "aliases": [], "secs": ["breakfast", "dinner"]},
                    {"id": "p3", "name": "Ice cream sandwich", "serveQty": 1, "serveUnit": "piece",
                     "serveG": None, "sCal": 180, "sPro": 3, "aliases": [], "sec": "desserts"}], "v": 1}
    P = (datetime.date.today() - datetime.timedelta(days=3)).isoformat()
    s["days"][P] = {"food": [], "updated": 1, "goal": G, "workoutMs": 40 * 60000, "gymNote": "At home", "gym": "gA",
        # last time's sets decide the line under each open card: Barbell Row
        # is beaten today, Dumbbell Curl still to beat, and the folded Lat
        # Pulldown keeps its "Beaten" — every state of it on screen
        #
        # The same sets are laid out as rows under each open card, and each row
        # has a state of its own: Barbell Row is beat, Barbell Curl matched,
        # Dumbbell Curl short with the next set still to do, and since b100 a
        # third set after it, so a row to do that is not the next one is on
        # screen too. A state the fixture stops painting is a state this suite
        # stops measuring, so the walk fails if any of them is missing.
        "lifts": [{"id": "p1", "cat": "back", "movement": "Barbell Row", "note": "Last set was really hard", "sets": [{"w": 115, "r": 10}]},
                  {"id": "p2", "cat": "back", "movement": "Dumbbell Curl", "sets": [{"w": 40, "r": 12}, {"w": 40, "r": 12}, {"w": 40, "r": 10}]},
                  {"id": "p3", "cat": "back", "movement": "Lat Pulldown", "sets": [{"w": 110, "r": 10}]},
                  {"id": "p4", "cat": "back", "movement": "Barbell Curl", "sets": [{"w": 60, "r": 10}]}]}
    # an earlier workout nobody has said the gym of: the one-time question
    P2 = (datetime.date.today() - datetime.timedelta(days=6)).isoformat()
    s["days"][P2] = {"food": [], "updated": 1, "goal": G,
        "lifts": [{"id": "q1", "cat": "back", "movement": "Face Pull", "sets": [{"w": 40, "r": 15}]}]}
    if theme: s["theme"] = theme
    if accent: s["accent"] = accent
    s["build"] = "2026-10-09.58"        # last opened on an older build: What's new is drawn
    # carbs and fat, water, and a few weigh-ins: each paints something of its own
    s["cfOn"] = True
    s["waterOn"] = True
    s["days"][T]["water"] = 600
    for i, w in enumerate([184.0, 183.2, 183.6, 182.8]):
        k = (datetime.date.today() - datetime.timedelta(days=10 - i * 2)).isoformat()
        s["days"].setdefault(k, {"food": [], "updated": 1, "goal": G})["bw"] = w
    return s


# The age check and Ask an agent's permission sheet are measured while hidden:
# every page here has already answered both, so neither is ever on screen, and
# computed colours read the same hidden as shown (docs/ui.md).
LOW = """() => {
  const bad = [];
  const lum = c => { const m=c.match(/\\d+/g); if(!m) return null;
    const [r,g,b]=m.slice(0,3).map(n=>{n/=255; return n<=.03928? n/12.92 : Math.pow((n+.055)/1.055,2.4);});
    return .2126*r+.7152*g+.0722*b; };
  document.querySelectorAll('main *, .topbar *, .dock *, .sheet:not([hidden]) *, #ageGate *, #aiSheet *').forEach(el=>{
    if(!el.textContent.trim() || el.children.length) return;
    const s=getComputedStyle(el); const f=lum(s.color);
    let p=el, bgc=null;
    while(p && p!==document.documentElement){ const c=getComputedStyle(p).backgroundColor;
      if(c && !c.includes('rgba(0, 0, 0, 0)')){ bgc=c; break; } p=p.parentElement; }
    const bl=lum(bgc||'rgb(255,255,255)');
    if(f===null||bl===null) return;
    const ratio=(Math.max(f,bl)+.05)/(Math.min(f,bl)+.05);
    const size=parseFloat(s.fontSize), bold=parseInt(s.fontWeight)>=700;
    const need=(size>=24||(size>=18.66&&bold))?3:4.5;
    if(ratio<need) bad.push(el.textContent.trim().slice(0,28)+' | '+ratio.toFixed(2)+':1 need '+need);
  });
  return [...new Set(bad)];
}"""

# The palette itself, read off the page, independent of which elements a
# fixture happens to put on screen: every pairing the accent is used in.
PAIRS = """() => {
  const v = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const hex = h => { h = h.replace('#',''); if (h.length===3) h=h.split('').map(c=>c+c).join('');
    return [0,2,4].map(i=>parseInt(h.substr(i,2),16)); };
  const lum = h => { const [r,g,b] = hex(h).map(n=>{n/=255; return n<=.03928? n/12.92 : Math.pow((n+.055)/1.055,2.4);});
    return .2126*r+.7152*g+.0722*b; };
  const ratio = (a,b) => { const x=lum(a), y=lum(b); return (Math.max(x,y)+.05)/(Math.min(x,y)+.05); };
  const t = { accent: v('--accent'), soft: v('--accent-soft'), on: v('--on-accent'),
              surface: v('--surface'), surface2: v('--surface-2'), ground: v('--ground'),
              ink: v('--ink'), ink2: v('--ink-2'),
              gold: v('--gold'), goldInk: v('--gold-ink'), goldSoft: v('--gold-soft'), onGold: v('--on-gold'),
              hitBg: v('--hit-bg') };
  const out = {
    'accent on surface': ratio(t.accent, t.surface),
    'accent on surface-2': ratio(t.accent, t.surface2),
    'accent on ground': ratio(t.accent, t.ground),
    'button text on accent': ratio(t.on, t.accent),
    'accent on soft': ratio(t.accent, t.soft),
    'ink on soft': ratio(t.ink, t.soft),
    'ink-2 on soft': ratio(t.ink2, t.soft),
    // gold means you earned it (b94): the streak chip is gold words on the
    // gold tint over the ground, the note is ink on the tint, the star sits
    // on the gold itself, and a won protein figure is gold on the card
    'gold words on surface': ratio(t.goldInk, t.surface),
    'gold words on gold tint': ratio(t.goldInk, t.goldSoft),
    'ink on gold tint': ratio(t.ink, t.goldSoft),
    'ink-2 on gold tint': ratio(t.ink2, t.goldSoft),
    'star on gold': ratio(t.onGold, t.gold),
    // the winning food's confirmation: gold words on the green "Added" tint
    'gold words on hit tint': ratio(t.goldInk, t.hitBg)
  };
  const bad = Object.keys(out).filter(k => out[k] < 4.5).map(k => k+' '+out[k].toFixed(2));
  // a ticked row has to look different from an unticked one
  const sep = ratio(t.soft, t.surface);
  if (sep < 1.12) bad.push('soft tint indistinguishable from surface '+sep.toFixed(2));
  // gold plates are a picture, not words: 3:1 against the card they sit on
  const plate = ratio(t.gold, t.surface);
  if (plate < 3) bad.push('gold plates on surface '+plate.toFixed(2)+' need 3');
  return { accent: t.accent, bad: bad };
}"""

FAILS = []


def walk(p, label):
    """Every tab, plus the states and panels that only exist after a press."""
    found = []
    # What's new only exists on the first open after an update: the fixture
    # carries an older build so that it is drawn, and it is measured first
    if not p.is_visible("#newsSheet") or not p.locator("#newsBody h3").count():
        found.append("what's new: the pop-up is not on screen")
    else:
        low = p.evaluate(LOW)
        if low: found.append("what's new: %s" % low)
        p.click("#newsDone"); p.wait_for_timeout(200)
    for tab in ["macros", "gym", "pantry", "cardio", "coach", "progress", "log"]:
        rooms.go(p, tab); p.wait_for_timeout(350)
        if tab == "coach" and p.locator("[data-openday]").count():
            p.locator("[data-openday]").first.click(); p.wait_for_timeout(300)
        if tab == "macros" and p.locator(".meal-open").count():
            p.locator(".meal-open").first.click(); p.wait_for_timeout(300)
        low = p.evaluate(LOW)
        if low: found.append("%s: %s" % (tab, low))
        if tab == "progress":
            # one check-in and the editor only exist after a press (b90)
            if not p.locator("[data-pgday]").count():
                found.append("progress: no check-in on screen to open")
            else:
                p.locator("[data-pgday]").first.click(); p.wait_for_timeout(300)
                low = p.evaluate(LOW)
                if low: found.append("progress (a check-in): %s" % low)
                p.click("#pgClose"); p.wait_for_timeout(200)
            p.click("#pgNew"); p.wait_for_timeout(300)
            if not p.locator("#pgSheet .pg-said").count():
                found.append("progress: the editor's already-has-one line is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("progress (new check-in): %s" % low)
            p.click("#pgX"); p.wait_for_timeout(200)
        if tab == "pantry":
            # the sections have looks of their own: the tabs, a chosen one,
            # the meals named under a food, and Meals itself
            painted = p.evaluate("""()=>({
              tabs: document.querySelectorAll('[data-pantab]').length,
              chosen: document.querySelectorAll('[data-pantab][aria-pressed=true]').length,
              tags: document.querySelectorAll('.pan-item .tags').length,
              meals: document.querySelectorAll('.pan-item .pan-open').length})""")
            for k, n in painted.items():
                if not n: found.append("pantry: the %s state is not on screen" % k)
            # a chosen one in the form sits on the form's ground, and a food's
            # own choices only exist once its Meals is pressed
            p.click("#panNew"); p.wait_for_timeout(250)
            p.click('[data-pansec="snacks"]'); p.wait_for_timeout(100)
            low = p.evaluate(LOW)
            if low: found.append("pantry (new food): %s" % low)
            p.click("#panNewClose"); p.wait_for_timeout(250)
            p.locator("[data-panmeals]").first.click(); p.wait_for_timeout(250)
            if not p.locator('[data-pansecfor][aria-pressed="true"]').count():
                found.append("pantry: a food's chosen meals are not on screen")
            low = p.evaluate(LOW)
            if low: found.append("pantry (choosing meals): %s" % low)
            p.click("#panEditDone"); p.wait_for_timeout(150)
            # editing the sections themselves only exists after a press
            p.click("#editPanSecs"); p.wait_for_timeout(250)
            low = p.evaluate(LOW)
            if low: found.append("pantry (editing sections): %s" % low)
            p.click("#editPanSecs"); p.wait_for_timeout(150)
            # combining foods: a draft with a food in it, only after presses
            p.click("#combStart"); p.wait_for_timeout(250)
            p.locator("[data-addpan]").first.click(); p.wait_for_timeout(250)
            p.click("#panAddBtn"); p.wait_for_timeout(250)
            p.click("#combSave"); p.wait_for_timeout(250)    # one food: the warning shows
            if not p.locator(".comb-part").count() or not p.locator("#combWarn").count():
                found.append("pantry: the combination draft is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("pantry (combining): %s" % low)
            p.click("#combCancel"); p.wait_for_timeout(150)
            # the checklist is folded until its header is pressed (b86): the
            # open header, its rows and the add form only exist after that
            p.click("#suppToggle"); p.wait_for_timeout(250)
            if not p.locator(".supp-item").count() or not p.locator("#suppNameIn").count():
                found.append("pantry: the open checklist is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("pantry (checklist open): %s" % low)
            p.click("#suppToggle"); p.wait_for_timeout(150)
            # and the list folded away by pressing the section on show
            p.click('[data-pantab="all"]'); p.wait_for_timeout(200)
            if not p.locator("#panShutLine:not([hidden])").count():
                found.append("pantry: the folded list is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("pantry (list folded): %s" % low)
            p.click('[data-pantab="all"]'); p.wait_for_timeout(150)
        if tab == "cardio":
            # every look of it: the goal met and not, its editor, the chooser,
            # a running clock, a session being changed, and finished
            if not p.locator(".cardio-card").count():
                found.append("cardio: no session on screen to measure")
            for step, sel, undo in [("goal editor", "#cgOpen", "#cgCancel"), ("choosing a session", "#cardioStart", "#cPickCancel"),
                                    ("changing a session", "[data-cedit]", "#ceCancel"), ("logging by hand", "#cardioByHand", "#cAddCancel")]:
                p.locator(sel).first.click(); p.wait_for_timeout(250)
                low = p.evaluate(LOW)
                if low: found.append("cardio (%s): %s" % (step, low))
                p.click(undo); p.wait_for_timeout(200)
            p.click("#cardioStart"); p.wait_for_timeout(200); p.click("#cPickGo"); p.wait_for_timeout(300)
            low = p.evaluate(LOW)
            if low: found.append("cardio (running): %s" % low)
            p.click("#cardioDiscard"); p.wait_for_timeout(200)
            p.click("#cardioFinish"); p.wait_for_timeout(300)
            low = p.evaluate(LOW)
            if low: found.append("cardio (finished): %s" % low)
            p.click("#cardioUnlock"); p.wait_for_timeout(200)
            # counting steps (b92): the steps box, and the lap with steps on it
            p.click("#cgOpen"); p.wait_for_timeout(250); p.click('[data-cgkind="steps"]'); p.click("#cgSave"); p.wait_for_timeout(300)
            p.click("#stepsOpen"); p.wait_for_timeout(250)
            if not p.locator("#stepsIn").count():
                found.append("cardio: the steps box is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("cardio (typing steps): %s" % low)
            p.fill("#stepsIn", "6240"); p.click("#stepsSave"); p.wait_for_timeout(300)
            low = p.evaluate(LOW)
            if low: found.append("cardio (counting steps): %s" % low)
            p.click("#cgOpen"); p.wait_for_timeout(250); p.click('[data-cgkind="min"]'); p.click("#cgSave"); p.wait_for_timeout(300)
        if tab == "log" and not p.locator(".cardio-track").count():
            found.append("log: the cardio tracker is not on screen")
        if tab == "log" and not p.locator("#bwCard svg polyline").count():
            found.append("log: the body weight trend is not on screen")
        # Get there by a date (b111): a sheet, open only after a press. Someone
        # else's side paints the big number and the answer with any profile.
        if tab == "log":
            if not p.locator("#planOpen").count():
                found.append("plan: the card's Plan it is not on screen")
            else:
                p.click("#planOpen"); p.wait_for_timeout(250)
                low = p.evaluate(LOW)
                if low: found.append("plan (sheet): %s" % low)
                p.click("#planOther"); p.wait_for_timeout(200)
                for sel, v in [("#plAge", "30"), ("#plWt", "200"), ("#plFt", "6"), ("#plIn", "0"), ("#plLose", "6"), ("#plWeeks", "3")]:
                    if p.locator(sel).count(): p.fill(sel, v)
                p.wait_for_timeout(150)
                if not p.locator("#planBig").count(): found.append("plan: the big number is not on screen")
                low = p.evaluate(LOW)
                if low: found.append("plan (someone else): %s" % low)
                p.fill("#plWeeks", "1"); p.wait_for_timeout(150)
                if not p.locator("#planBig.is-low").count(): found.append("plan: the too-fast box is not on screen")
                low = p.evaluate(LOW)
                if low: found.append("plan (too fast): %s" % low)
                p.click("#planBack"); p.wait_for_timeout(150); p.click("#planClose"); p.wait_for_timeout(200)
        if tab == "gym":
            # the set to beat has three looks, and a state the fixture stops
            # painting is a state this suite stops measuring — so say so
            painted = p.evaluate("""()=>({
              toBeat: document.querySelectorAll('.lift:not(.is-closed) .beat:not(.is-beaten)').length,
              beaten: document.querySelectorAll('.lift:not(.is-closed) .beat.is-beaten').length,
              folded: document.querySelectorAll('.lift.is-closed .beat.is-beaten').length})""")
            for k, n in painted.items():
                if not n: found.append("set to beat: the %s state is not on screen" % k)
            # the suggestions line (+5 lb / +1 rep / +1 set) was taken off on
            # 2026-10-14; it must not be on screen, in either theme
            if p.locator(".lift .beat-ways").count():
                found.append("set to beat: the suggestions line is back on the card")
            # last time's box, and today's rows (b100): every state a row can be
            # in is measured, so the fixture has to paint each of them
            rows = p.evaluate("""()=>({
              lastbox: document.querySelectorAll('.lift .lastbox .lb-set').length,
              logged: document.querySelectorAll('.lift .trow.is-logged button.tset').length,
              matched: document.querySelectorAll('.lift .ls-mark.ls-matched').length,
              beat: document.querySelectorAll('.lift .ls-mark.ls-beat').length,
              short: document.querySelectorAll('.lift .ls-mark.ls-short').length,
              next: document.querySelectorAll('.lift .trow.is-next .tlog').length,
              todo: document.querySelectorAll('.lift .trow.is-plan:not(.is-next)').length,
              count: document.querySelectorAll('.lift .tc-step button').length})""")
            for k, n in rows.items():
                if not n: found.append("last time, set by set: the %s state is not on screen" % k)
            # Beat is the one coloured label, in the macro green; the rest are grey
            tones = p.evaluate("""()=>{const c=s=>{const e=document.querySelector(s);return e?getComputedStyle(e).color:null;};
              return {beat:c('.ls-mark.ls-beat'), matched:c('.ls-mark.ls-matched'), short:c('.ls-mark.ls-short'),
                      hit:getComputedStyle(document.querySelector('.beat.is-beaten b')).color};}""")
            if tones["beat"] != tones["hit"]: found.append("last time, set by set: Beat is not in the macro green")
            if tones["matched"] == tones["beat"] or tones["short"] == tones["beat"]:
                found.append("last time, set by set: Matched or Short is coloured like Beat")
            # and the notes: the day's, one on an open card, one on a folded
            # card, and last time's riding on the Last line
            notes = p.evaluate("""()=>({
              day: document.querySelectorAll('.day-note').length,
              open: document.querySelectorAll('.lift .lift-note').length,
              folded: document.querySelectorAll('.lift .lift-note-done').length,
              last: document.querySelectorAll('.lift .lastbox .lb-note').length})""")
            for k, n in notes.items():
                if not n: found.append("notes: the %s note is not on screen" % k)
            # the set sheet, opened from a logged set with the target in it, then
            # its Edit (adding a set is on the card's rows since b100)
            p.locator(".lift button.tset").first.click(); p.wait_for_timeout(250)
            if p.evaluate("()=>document.getElementById('setEditSheet').hidden"):
                found.append("set sheet: a logged set did not open it")
            low = p.evaluate(LOW)
            if low: found.append("set sheet (changing a set): %s" % low)
            p.click("#seMoveBtn"); p.wait_for_timeout(200)
            low = p.evaluate(LOW)
            if low: found.append("set sheet (changing the movement): %s" % low)
            p.click("#seCancel"); p.wait_for_timeout(200)
            # the special day chosen: its chip pressed, its own movement list
            p.click('[data-cat="special"]'); p.wait_for_timeout(250)
            low = p.evaluate(LOW)
            if low: found.append("gym (special day): %s" % low)
            p.click('[data-cat="back"]'); p.wait_for_timeout(200)
            # where you train: a chosen gym, the tag on a card, the one-time
            # question, the sheet's Targets row — then the editor, which only
            # exists after a press. All of it is in Training at's box (b87).
            if not gymways.gym(p): found.append("gym: Training at's box did not open")
            low = p.evaluate(LOW)
            if low: found.append("gym (training at): %s" % low)
            gyms = p.evaluate("""()=>({
              chosen: document.querySelectorAll('[data-gym][aria-pressed=true]').length,
              tag: document.querySelectorAll('.lift h3 button.gymtag').length,
              ask: document.querySelectorAll('[data-gymask]').length})""")
            for k, n in gyms.items():
                if not n: found.append("gyms: the %s is not on screen" % k)
            p.locator(".lift button.tset").first.click(); p.wait_for_timeout(250)
            if not p.locator("#seGym").is_visible():
                found.append("gyms: the set sheet's Targets row is not on screen")
            p.click("#seCancel"); p.wait_for_timeout(200)
            p.click("#editGyms"); p.wait_for_timeout(250)
            low = p.evaluate(LOW)
            if low: found.append("gym (editing gyms): %s" % low)
            p.click("#editGyms"); p.wait_for_timeout(200)
            # Add movement's box, open from the bar (b87)
            if not gymways.move(p): found.append("gym: Add movement's box did not open")
            low = p.evaluate(LOW)
            if low: found.append("gym (adding a movement): %s" % low)
            # the rest box lives in the dock, and running looks different —
            # folded while running too, when the count is on the bar's button
            if not gymways.rest(p): found.append("gym: the rest timer's box did not open")
            p.wait_for_timeout(200)           # one tap opened it counting (b87)
            low = p.evaluate(LOW)
            if low: found.append("gym (resting): %s" % low)
            p.click('#ctxMain [data-gymway="rest"]'); p.wait_for_timeout(1100)
            low = p.evaluate(LOW)
            if low: found.append("gym (resting, folded): %s" % low)
            p.click('#ctxMain [data-gymway="rest"]'); p.wait_for_timeout(150)
            p.click("#restBtn"); p.wait_for_timeout(150)
            # the comparison is a sheet, open only after a press
            if p.locator("#openCompare").count():
                p.click("#openCompare"); p.wait_for_timeout(300)
                low = p.evaluate(LOW)
                if low: found.append("compare: %s" % low)
                p.click("#cmpDone"); p.wait_for_timeout(200)
            # a lift's history (b108): a sheet, open only after a press
            if p.locator(".lift [data-hist]").count():
                p.locator(".lift [data-hist]").first.click(); p.wait_for_timeout(300)
                if not p.locator("#histBody .hist-row").count():
                    found.append("history: the sheet has no rows")
                low = p.evaluate(LOW)
                if low: found.append("history: %s" % low)
                p.click("#histDone"); p.wait_for_timeout(200)
            else:
                found.append("history: no card offers History")
            # What a movement works (b88): the question sheet, chips in all
            # three states, then the recovery card, which only a locked day has
            if p.locator("[data-works]").count():
                p.locator("[data-works]").first.click(); p.wait_for_timeout(250)
                mc = p.locator("[data-musc]")
                if mc.count() >= 3:
                    mc.nth(0).click(); mc.nth(1).click(); mc.nth(1).click(); p.wait_for_timeout(100)
                if not p.locator('[data-musc][data-state="p"]').count() or not p.locator('[data-musc][data-state="s"]').count():
                    found.append("muscles: the sheet's main and helps states are not on screen")
                low = p.evaluate(LOW)
                if low: found.append("muscles (what it works): %s" % low)
                p.click("#worksCancel"); p.wait_for_timeout(200)
            else:
                found.append("muscles: no movement offers what it works")
            if p.locator("#lockDay").count():
                p.click("#lockDay"); p.wait_for_timeout(500)
                if not p.locator("#recovery").count():
                    found.append("recovery: the card is not on screen once the day is locked")
                elif p.locator("[data-bodyfig]").count():
                    p.locator('[data-bodyfig="male"]').click(); p.wait_for_timeout(300)
                low = p.evaluate(LOW)
                if low: found.append("recovery (day complete): %s" % low)
                if p.locator("#unlockDay").count():
                    p.click("#unlockDay"); p.wait_for_timeout(300)
            # The held state only exists mid-drag — the superset zones and the
            # lit one under the finger. Put on screen and measured, because a
            # state no test paints is a state no test measures.
            p.evaluate("""()=>{document.body.classList.add('arranging');
              const z=document.querySelectorAll('.ss-zone'); if(z[1]) z[1].classList.add('is-over');}""")
            low = p.evaluate(LOW)
            if low: found.append("gym (held): %s" % low)
            p.evaluate("""()=>{document.body.classList.remove('arranging');
              document.querySelectorAll('.ss-zone.is-over').forEach(z=>z.classList.remove('is-over'));}""")
        if tab == "macros":
            # both boxes are folded until a press: open each and measure it
            logways.press(p, "numbers")
            if not p.locator("#fCal").count(): found.append("macros: the numbers box is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("macros (log numbers): %s" % low)
            logways.press(p, "estimate")
            if not p.locator("#estText").count(): found.append("macros: the Ask an agent box is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("macros (ask an agent): %s" % low)
            # and as pop-ups, chosen in Settings, then back to in place; the
            # open box is folded first, or it would come back as a pop-up over
            # the very button the next step presses
            logways.press(p, "estimate", 200)
            p.click("#setBtn"); p.wait_for_timeout(250)
            p.click('[data-pick-logopen="popup"]'); p.wait_for_timeout(200)
            p.click("#setDone"); p.wait_for_timeout(250)
            for w in ("numbers", "estimate"):
                logways.press(p, w)
                if not p.locator('[data-waysheet="%s"]' % w).count():
                    found.append("macros: the %s pop-up is not on screen" % w)
                low = p.evaluate(LOW)
                if low: found.append("macros (%s pop-up): %s" % (w, low))
                p.click('[data-wayclose="%s"]' % w); p.wait_for_timeout(200)
            p.click("#setBtn"); p.wait_for_timeout(250)
            p.click('[data-pick-logopen="inplace"]'); p.wait_for_timeout(200)
            p.click("#setDone"); p.wait_for_timeout(250)
            logways.press(p, "estimate")
            # the review header sits on the soft tint too
            p.fill("#estText", "chicken and rice"); p.click("#runEst"); p.wait_for_timeout(900)
            low = p.evaluate(LOW)
            if low: found.append("estimate review: %s" % low)
            # saving it as a meal opens a row of sections, one of them chosen
            p.click("#estSave"); p.wait_for_timeout(250)
            p.click('[data-estsec="lunch"]'); p.wait_for_timeout(100)
            low = p.evaluate(LOW)
            if low: found.append("meal save row: %s" % low)
            p.click("#estSaveCancel"); p.wait_for_timeout(200)
            p.click("#discardEst"); p.wait_for_timeout(300)
            # the food finder's flags, each only on screen after an answer: numbers
            # that don't add up, and a food left waiting when the finder was busy
            p.fill("#estText", "cava harissa avocado bowl"); p.click("#runEst"); p.wait_for_timeout(900)
            if not p.locator(".est-flag .why").count(): found.append("macros: the doesn't-add-up flag is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("macros (doesn't add up): %s" % low)
            p.click("#discardEst"); p.wait_for_timeout(300)
            p.fill("#estText", "lasagne"); p.click("#runEst"); p.wait_for_timeout(900)
            if not p.locator("[data-reask]").count(): found.append("macros: a food waiting for the finder is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("macros (waiting for the finder): %s" % low)
            # a scanned barcode only exists after presses; grocery brands first
            p.click("#openScan"); p.wait_for_timeout(500)
            if p.locator("#scanBrands").count():
                p.click("#scanBrands")
                try: p.wait_for_selector("#scanType", timeout=40000)
                except Exception: found.append("macros: grocery brands did not download for the scanner")
            # With the brands in, the sheet asks for the camera, and the answer
            # redraws it — wiping a number typed before the answer lands. This
            # browser has no camera, so the answer is a refusal some 400 ms
            # later, which is about when this used to type: once in a while
            # the number was gone by Look up, and the card never came
            # (2026-10-17, on Windows). So type once the answer is on the sheet:
            # a message drawn, and no camera view still waiting for its stream.
            if p.locator("#scanType").count():
                try: p.wait_for_function("""()=>{const m=document.getElementById('scanMsg'), v=document.getElementById('scanVideo');
                    return !!(m && m.textContent.trim()) && (!v || !!v.srcObject);}""", timeout=10000)
                except Exception: pass      # still waiting: type anyway, and the card says whether it worked
                p.fill("#scanType", "894700010038"); p.click("#scanGo")
            try: p.wait_for_selector(".scan-card", timeout=5000)
            except Exception:
                msg = p.locator("#scanMsg").inner_text() if p.locator("#scanMsg").count() else ""
                found.append("macros: a scanned product is not on screen" + (" (the sheet says: %s)" % msg if msg else ""))
            low = p.evaluate(LOW)
            if low: found.append("macros (barcode): %s" % low)
            p.click("#scanClose"); p.wait_for_timeout(200)
            # carbs and fat, and water, are in the fixture: their lines must be painted
            if not p.locator(".cf-line").count(): found.append("macros: the carbs and fat line is not on screen")
            if not p.locator("#waterRow").count(): found.append("macros: the water line is not on screen")
            # the goal calculator, filled in so its answer shows
            p.click("#openGoal"); p.wait_for_timeout(200)
            p.click("#gcOpen"); p.wait_for_timeout(200)
            p.click('[data-gcsex="f"]'); p.fill("#gcAge", "31"); p.fill("#gcFt", "5"); p.fill("#gcIn", "6"); p.wait_for_timeout(100)
            low = p.evaluate(LOW)
            if low: found.append("macros (goal calculator): %s" % low)
            p.click("#cancelGoal"); p.wait_for_timeout(200)
            p.click("#discardEst"); p.wait_for_timeout(300)
    p.click("#setBtn"); p.wait_for_timeout(350)
    low = p.evaluate(LOW)
    if low: found.append("settings: %s" % low)
    # b107: the profile, and body fat's sheet with each way of finding it,
    # which exist only after a press (docs/testing.md)
    p.click("#setProfile"); p.wait_for_timeout(300)
    low = p.evaluate(LOW)
    if low: found.append("settings (profile): %s" % low)
    p.click("#pfBfHow"); p.wait_for_timeout(250)
    for way in ["tape", "look", "other"]:
        p.click('[data-bftab="%s"]' % way); p.wait_for_timeout(200)
        if way == "look" and p.locator("[data-bflook]").count():
            p.locator("[data-bflook]").nth(2).click(); p.wait_for_timeout(150)
        low = p.evaluate(LOW)
        if low: found.append("settings (body fat, %s): %s" % (way, low))
    p.click("#pfBfClose"); p.wait_for_timeout(200)
    p.click("#pfCancel"); p.wait_for_timeout(250)          # back to Settings, by design
    p.click("#setDone"); p.wait_for_timeout(250)
    for f in found:
        FAILS.append("%s %s" % (label, str(f)[:110]))
    return found


# The food finder's two flags: an answer whose numbers still don't add up
# after the relay's second look, and Gemini too busy to answer at all.
def dark_reply(q):
    t = q["food"]
    if "cava" in t:
        return {"items": [{"food": "Cava harissa avocado bowl", "amount": "1 bowl", "grams": 450, "calories": 1900,
                           "protein": 20, "carbs": 60, "fat": 30, "basis": "rough"}], "note": "Assumed a full bowl."}
    if "lasagne" in t:
        return (429, {"error": "busy"})
    return None


with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---- pass 1: following the phone, default accent ----
    for scheme in ["light", "dark"]:
        ctx = b.new_context(viewport={"width": 393, "height": 852}, has_touch=True,
                            is_mobile=True, color_scheme=scheme)
        ctx.add_init_script("delete window.claude;")
        fakeai.phone(ctx, reply=dark_reply)
        p = ctx.new_page(); errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto("file://" + d + "/mntl-dt.html"); p.wait_for_timeout(400)
        p.evaluate("s=>localStorage.setItem('iron-ledger-v1',JSON.stringify(s))", fixture())
        p.reload(); p.wait_for_timeout(800)
        try: p.click("#dismissWelcome", timeout=1500)     # the welcome only; What's new is measured first
        except Exception: pass
        found = walk(p, "phone-%s" % scheme)
        print("phone %-5s  teal      %s" % (scheme, "; ".join(found) if found else "clean"))
        if errs: FAILS.append("phone-%s: page errors %s" % (scheme, str(errs[:2])[:80]))
        ctx.close()

    # ---- pass 2: every accent, both themes, chosen in Settings ----
    for accent in ["teal", "blue", "violet", "orange", "graphite"]:
        for theme in ["light", "dark"]:
            # the phone deliberately set the opposite way, so the choice has to win
            ctx = b.new_context(viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True,
                                color_scheme=("dark" if theme == "light" else "light"))
            ctx.add_init_script("delete window.claude;")
            fakeai.phone(ctx, reply=dark_reply)
            p = ctx.new_page(); errs = []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto("file://" + d + "/mntl-dt.html"); p.wait_for_timeout(400)
            p.evaluate("s=>localStorage.setItem('iron-ledger-v1',JSON.stringify(s))", fixture(theme, accent))
            p.reload(); p.wait_for_timeout(800)
            try: p.click("#dismissWelcome", timeout=1500)     # the welcome only; What's new is measured first
            except Exception: pass
            pairs = p.evaluate(PAIRS)
            for x in pairs["bad"]:
                FAILS.append("%s/%s palette: %s" % (accent, theme, x))
            found = walk(p, "%s/%s" % (accent, theme))
            print("chosen %-5s %-9s %s  %s" % (theme, accent, pairs["accent"],
                  "; ".join(pairs["bad"] + found) if (pairs["bad"] or found) else "clean"))
            if errs: FAILS.append("%s/%s: page errors %s" % (accent, theme, str(errs[:2])[:80]))
            ctx.close()

    # ---- pass 2b: gold, which only a won day paints (b94) ----
    # The main fixture is short of protein on purpose, so its Macros card is
    # the everyday one. This is the same day with the protein in and three
    # days on target behind it: gold plates, the gold note, the gold figure
    # and the gold streak chip. The pass fails if any of them is not painted,
    # so it cannot turn into a measurement of nothing.
    for theme in ["light", "dark"]:
        ctx = b.new_context(viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True,
                            color_scheme=("dark" if theme == "light" else "light"))
        ctx.add_init_script("delete window.claude;")
        fakeai.phone(ctx, reply=dark_reply)
        p = ctx.new_page(); errs = []
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto("file://" + d + "/mntl-dt.html"); p.wait_for_timeout(400)
        s = fixture(theme)
        s["build"] = p.evaluate("()=>document.documentElement.innerHTML.match(/var BUILD = \"([^\"]+)\"/)[1]")
        s["days"][T]["food"].append({"id": "gold", "cal": 300, "pro": 60, "note": "Shake"})
        # every day of last week on target as well: the daily line's gold one
        # (b95) on Macros. And one short ride last week against the weekly
        # minutes goal: its red one on Cardio. Both looks of the line.
        today = datetime.date.today()
        sunday = today - datetime.timedelta(days=(today.weekday() + 1) % 7)
        lastweek = [(sunday - datetime.timedelta(days=i)).isoformat() for i in range(1, 8)]
        for k in [(today - datetime.timedelta(days=i)).isoformat() for i in (1, 2, 3)] + lastweek:
            day = s["days"].setdefault(k, {"updated": 1, "goal": G})
            day["food"] = [{"id": "w" + k, "cal": 1800, "pro": 160, "note": "Whole day"}]
        s["days"][lastweek[2]]["cardio"] = [{"id": "lw", "type": "Bike", "min": 30, "t": 1}]
        p.evaluate("s=>localStorage.setItem('iron-ledger-v1',JSON.stringify(s))", s)
        p.reload(); p.wait_for_timeout(800)
        try: p.click("#dismissWelcome", timeout=1500)
        except Exception: pass
        found = []
        painted = p.evaluate("""()=>({
          'gold plates': document.querySelectorAll('.today-card .barbell.is-won .bb-plate').length,
          'gold note': document.querySelectorAll('.today-card .hit-note').length,
          'gold protein figure': document.querySelectorAll('.today-card .tc-n b.is-won').length,
          'gold streak chip': document.querySelectorAll('#dateChip.is-earned svg').length,
          'daily line, a good week': document.querySelectorAll('.dayline.is-win .dl-got').length})""")
        for k, n in painted.items():
            if not n: found.append("gold: the %s is not on screen" % k)
        low = p.evaluate(LOW)
        if low: found.append("gold (macros): %s" % low)
        rooms.go(p, "pantry"); p.wait_for_timeout(350)
        # Pantry stands under Macros' own card since b99; its small bar is gone.
        if not p.locator(".today-card .barbell.is-won").count(): found.append("gold: the bar over the Pantry is not gold")
        low = p.evaluate(LOW)
        if low: found.append("gold (pantry): %s" % low)
        p.click('.tabs button[data-tab="cardio"]'); p.wait_for_timeout(350)
        if not p.locator(".dayline.is-miss .dl-got").count(): found.append("daily line: the reminder is not on screen")
        low = p.evaluate(LOW)
        if low: found.append("daily line (cardio): %s" % low)
        # The week wrap-up (b104): last week's seven days on target are its
        # gold line. Its card on the Log, then the sheet the card opens.
        rooms.go(p, "log"); p.wait_for_timeout(350)
        if not p.locator("#wrapOpen").count(): found.append("wrap-up: the Log's card is not on screen")
        else:
            low = p.evaluate(LOW)
            if low: found.append("wrap-up card (log): %s" % low)
            p.click("#wrapOpen"); p.wait_for_timeout(300)
            if not p.locator("#wrapSheet .wr-line.is-won svg").count(): found.append("wrap-up: the gold line is not on screen")
            if not p.locator("#wrapSheet .wr-tiles b").count(): found.append("wrap-up: its tiles are not on screen")
            low = p.evaluate(LOW)
            if low: found.append("wrap-up (sheet): %s" % low)
            p.click("#wrapDone"); p.wait_for_timeout(200)
        print("gold   %-5s            %s" % (theme, "; ".join(found) if found else "clean"))
        FAILS.extend("gold/%s: %s" % (theme, x) for x in found)
        if errs: FAILS.append("gold/%s: page errors %s" % (theme, str(errs[:2])[:80]))
        ctx.close()

    # ---- pass 3: Apple Health steps, iPhone app only (shell 1.4) ----
    # The card, the lap's "where these came from" line and the steps box exist
    # only in a shell with the HealthSteps plugin, so a stand-in for the shell
    # holds the log and answers for Health. `empty` is Health with no steps,
    # which draws the line saying where the switch is.
    SHELL = """(() => {
      const prefs = { 'CapacitorStorage.iron-ledger-v1': %s }, steps = %s;
      window.Capacitor = {
        isNativePlatform: () => true, getPlatform: () => 'ios',
        isPluginAvailable: (n) => n === 'Preferences' || n === 'HealthSteps',
        nativePromise: (plugin, method, o) => {
          o = o || {};
          if (plugin === 'Preferences') {
            if (method === 'set') prefs['CapacitorStorage.' + o.key] = o.value;
            return Promise.resolve(method === 'get' ? { value: prefs['CapacitorStorage.' + o.key] || null } : {});
          }
          if (method === 'status') return Promise.resolve({ available: true, asked: false });
          if (method === 'days') return Promise.resolve({ days: steps });
          return Promise.resolve({});
        }
      };
    })();"""
    for scheme in ["light", "dark"]:
        for empty in (False, True):
            ctx = b.new_context(viewport={"width": 393, "height": 852}, has_touch=True,
                                is_mobile=True, color_scheme=scheme)
            ctx.add_init_script("delete window.claude;")
            log = fixture(); log["cardioGoal"] = {"kind": "steps", "period": "week", "v": 70000}
            ctx.add_init_script(SHELL % (json.dumps(json.dumps(log)), json.dumps({} if empty else {T: 6240})))
            p = ctx.new_page(); errs = []
            p.on("pageerror", lambda e: errs.append(str(e)))
            p.goto("file://" + d + "/mntl-dt.html"); p.wait_for_timeout(900)
            for sel in ("#newsDone", "#dismissWelcome"):
                try: p.click(sel, timeout=600)
                except Exception: pass
            p.click('.tabs button[data-tab="cardio"]'); p.wait_for_timeout(300)
            found = []
            if not empty:
                if not p.locator("#hsCard").count(): found.append("the Apple Health card is not on screen")
                low = p.evaluate(LOW)
                if low: found.append("the Apple Health card: %s" % low)
            p.click("#hsConnect"); p.wait_for_timeout(500)
            if not p.locator(".cg-src").count(): found.append("the lap's Apple Health line is not on screen")
            low = p.evaluate(LOW)
            if low: found.append("the lap, connected%s: %s" % (" and empty" if empty else "", low))
            if not empty:
                p.click("#stepsOpen"); p.wait_for_timeout(250)
                low = p.evaluate(LOW)
                if low: found.append("the steps box on an Apple Health day: %s" % low)
            print("health %-5s %-9s %s" % (scheme, "empty" if empty else "steps", "; ".join(found) if found else "clean"))
            FAILS.extend("health %s: %s" % (scheme, x) for x in found)
            if errs: FAILS.append("health %s: page errors %s" % (scheme, str(errs[:2])[:80]))
            ctx.close()
    b.close()

print('\n' + "=== VERDICT ===")
for x in FAILS: print("  FAIL", x)
print("  %d contrast problems" % len(FAILS))
raise SystemExit(1 if FAILS else 0)
