"""The end of a Beginner's setup, and the days right after it (b128), on a phone.

Your plan can be changed a day at a time, a plan can start later, the starting
photo can wait, and the first screen says what to do first. It checks:

- Your plan: what each day works in plain words, where, how long with cardio,
  and the sets and the reasons folded
- a day opened: its gym, its own length, how to do a movement, Swap, Take it
  off, + Add a movement (from the list or typed), Move to another day, and
  Put back; each says what it did, and Save keeps exactly what was on screen
- when to start: today, Monday or a day picked; before it nothing is planned,
  missed or behind, on the Gym tab, Cardio, the board and the daily line;
  Start today instead, with Undo
- Your starting point: the weight shown, a waist, the photo for later
- What to do first, for a plan, for their own routine and for no gym days
- Progress: the photo waiting, and a waist on a check-in to compare with
"""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os, io, re, json, datetime, threading, functools, sys, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "iron-ledger-v1"
PHONE = {"width": 393, "height": 852}
SMALL = {"width": 320, "height": 640}
FRI = datetime.date(2027, 1, 1)          # setup is done on a Friday
def day(n): return (FRI + datetime.timedelta(days=n)).isoformat()
T = day(0)
PHOTO = os.path.join(ROOT, "icons", "icon-192.png")

res = []
errs = []
def check(n, ok, det=""):
    res.append(("PASS" if ok else "FAIL", n, det))

class H(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        p = path.split("?", 1)[0].split("#", 1)[0]
        if p in ("/", "/index.html"):
            return os.path.join(ROOT, "mntl-dt.html")
        return super().translate_path(path)
    def log_message(self, *a): pass


srv = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(H, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:%d/" % srv.server_address[1]



def open_phone(b, stored=None, size=PHONE, scheme=None, now=None):
    """A phone on the day `now` (a date), at ten in the morning."""
    ctx = b.new_context(viewport=size, has_touch=True, is_mobile=True, color_scheme=scheme or "light")
    ctx.add_init_script("delete window.claude;")
    ctx.add_init_script("(() => { const D = Date, o = new D('%sT10:00:00').getTime() - D.now(); class X extends D { "
                        "constructor(...a) { a.length ? super(...a) : super(D.now() + o) } static now() { return D.now() + o } } window.Date = X })()" % (now or day(0)))
    if stored is not None:
        ctx.add_init_script("if (location.protocol !== 'about:' && !window.name) { window.name = 'seeded'; "
                            "localStorage.getItem(%r) || localStorage.setItem(%r, %s) }"
                            % (KEY, KEY, json.dumps(json.dumps(stored))))
    p = ctx.new_page()
    p.set_default_timeout(8000)
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(BASE)
    p.wait_for_timeout(700)
    if shown(p, "#wrapDone"): p.click("#wrapDone"); p.wait_for_timeout(200)
    return ctx, p


def text(p, sel):
    return p.evaluate("s => { const e = document.querySelector(s); return e ? e.innerText : '' }", sel)
def shown(p, sel):
    return p.evaluate("s => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0 }", sel)
def saved(p):
    return p.evaluate("k => { try { return JSON.parse(localStorage.getItem(k)) } catch (e) { return null } }", KEY) or {}
def bar(p):
    return p.evaluate("() => document.getElementById('undobar').hidden ? '' : document.getElementById('undoLabel').textContent")


def past_welcome(p):
    """Past the welcome (b129), which tests/agecheck.py checks; this suite
    starts at the question after it."""
    if p.evaluate("() => { const e = document.getElementById('ageHello'); return !!e && e.getClientRects().length > 0 }"):
        p.click("#helloGo"); p.wait_for_timeout(300)


def born(p, y="1992", m="3", dd="14"):
    past_welcome(p)
    p.select_option("#dobM", m); p.fill("#dobD", dd); p.fill("#dobY", y)
    p.click("#ageGo"); p.wait_for_timeout(400)


TARGETS = """sel => [...document.querySelectorAll(sel)].filter(e => e.getClientRects().length && !e.disabled).map(e => {
  e.scrollIntoView({ block: 'center' });
  const r = e.getBoundingClientRect();
  const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
  return { t: (e.innerText || e.getAttribute('aria-label') || e.id || '').trim().slice(0, 30),
           w: Math.round(r.width), h: Math.round(r.height), reached: !!hit && (hit === e || e.contains(hit)) };
})"""

def targets(p, sel, what):
    got = p.evaluate(TARGETS, sel)
    small = [x for x in got if x["w"] < 44 or x["h"] < 44]
    blocked = [x["t"] for x in got if not x["reached"]]
    check("%s: every control is 44px or more (%d)" % (what, len(got)), got and not small, small)
    check("%s: a tap at each control's centre reaches it" % what, got and not blocked, blocked)


def fields16(p, scope, what):
    small = p.evaluate("""s => [...document.querySelectorAll(s + ' input, ' + s + ' select')]
        .filter(e => parseFloat(getComputedStyle(e).fontSize) < 16).map(e => e.id)""", scope)
    check("%s: every field is 16px or more, so iOS doesn't zoom" % what, not small, small)


CONTRAST = """sel => {
  const lum = c => { const m = c.match(/[\\d.]+/g); if (!m) return null;
    const [r, g, b] = m.slice(0, 3).map(n => { n /= 255; return n <= .03928 ? n / 12.92 : Math.pow((n + .055) / 1.055, 2.4); });
    return .2126 * r + .7152 * g + .0722 * b; };
  const bad = []; let n = 0;
  document.querySelectorAll(sel).forEach(el => {
    if (!el.getClientRects().length || el.disabled) return;
    const own = [...el.childNodes].some(c => c.nodeType === 3 && c.textContent.trim());
    if (!own) return;
    n++;
    const s = getComputedStyle(el); let p = el, bg = null;
    while (p && p !== document.documentElement) { const c = getComputedStyle(p).backgroundColor;
      if (c && !c.includes('rgba(0, 0, 0, 0)')) { bg = c; break; } p = p.parentElement; }
    const f = lum(s.color), b = lum(bg || 'rgb(255,255,255)');
    const ratio = (Math.max(f, b) + .05) / (Math.min(f, b) + .05);
    const size = parseFloat(s.fontSize), bold = parseInt(s.fontWeight) >= 700;
    const need = (size >= 24 || (size >= 18.66 && bold)) ? 3 : 4.5;
    if (ratio < need) bad.push(el.innerText.trim().slice(0, 30) + ' ' + ratio.toFixed(2));
  });
  return { n, bad };
}"""

def contrast(p, sel, what):
    got = p.evaluate(CONTRAST, sel)
    check("%s: every line reads at 4.5:1 or better (%d measured)" % (what, got["n"]), got["n"] > 2 and not got["bad"], got["bad"])

def q(s): return s.replace('"', '\\"')
def rows(p): return p.evaluate("() => [...document.querySelectorAll('#profCard .wp-week .wp-row')].map(r => r.innerText.replace(/\\n+/g, ' | '))")
def moves(p): return p.evaluate("() => [...document.querySelectorAll('#profCard .wp-moves li')].map(l => l.dataset.pfmv)")
def sets(p): return p.evaluate("() => [...document.querySelectorAll('#profCard .wp-mv > div > span')].map(l => l.innerText)")
def focus(p): return p.evaluate("() => { const e = document.activeElement; return e ? JSON.stringify(Object.assign({ id: e.id }, e.dataset)) : '' }")
def no_sideways(p, what):
    over = p.evaluate("() => { const c = document.getElementById('profCard') || document.body; return [document.documentElement.scrollWidth - innerWidth, c.scrollWidth - c.clientWidth] }")
    check("%s: nothing runs off the side" % what, max(over) <= 1, over)


def setup(p, gyms=2, days="5", when="set", cardio="min", cwhen="after", want="lose", bf=""):
    """As far as Your plan."""
    born(p)
    p.click("#pfPickBeg")
    p.click('[data-pfsex="m"]'); p.fill("#pfWt", "196"); p.fill("#pfFt", "5"); p.fill("#pfIn", "11")
    if bf: p.fill("#pfBf", bf)
    p.click("#pfNext"); p.wait_for_timeout(100)
    p.click('[data-pfbwt="%s"]' % want)
    if want != "same": p.click("[data-pfbpace] >> nth=0")
    p.click('[data-pfbday="sit"]'); p.click('[data-pfbgym="%s"]' % days)
    if days == "0": p.click("#pfCardioGo"); p.wait_for_timeout(150); return
    p.click("#pfGymNext"); p.wait_for_timeout(150)
    p.click('[data-pfglift="new"]')
    p.click('[data-pfwhere="big"]')
    if gyms == 2:
        p.fill("#pfPN0", "24 Hour Fitness"); p.click('[data-pfwhere="small"]'); p.fill("#pfPN1", "Apartment")
        for k in ("db", "bb", "bar"): p.click('[data-pfgear="1|%s"]' % k)
        p.click('[data-pfbench="1|tilt"]'); p.click('[data-pfcable="1|both"]')
    p.click("#pfWhereNext"); p.wait_for_timeout(100)
    if when == "flex": p.click('[data-pfgwhen="flex"]')
    for s in ('[data-pfgtime="60"]', '[data-pfggoal="build"]', '[data-pfgfocus="all"]', "#pfPlanNext"): p.click(s)
    p.wait_for_timeout(100)
    cardio_step(p, cardio, cwhen)

def cardio_step(p, count="min", when="after"):
    p.click('[data-pfccount="%s"]' % count); p.wait_for_timeout(60)
    if count == "none":
        if shown(p, "[data-pfcnone]"): p.click("[data-pfcnone] >> nth=0")
    else:
        if shown(p, "[data-pfcnow]"): p.click('[data-pfcnow="none"]')
        p.click('[data-pfclike="Walking"]'); p.click('[data-pfclike="Bike"]')
        if shown(p, "[data-pfcwhen]"): p.click('[data-pfcwhen="%s"]' % when)
    p.click("#pfCardioNext"); p.wait_for_timeout(150)

def done(p):
    p.click("#pfPlanUse"); p.wait_for_timeout(150); p.click("#pfStartSave"); p.wait_for_timeout(500)
def go(p, tab): p.click('.tabs [data-tab="%s"]' % tab); p.wait_for_timeout(250)


with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---- Your plan: the week ----
    ctx, p = open_phone(b); setup(p)
    r = rows(p)
    check("each day: what it works in plain words, its gym, and how long with cardio", any("Upper | Chest, back, shoulders, arms | Apartment | about" in x and "min + 12 cardio" in x for x in r)
          and any("Pull | Back, biceps |" in x for x in r) and any("Legs, glutes, abs | 24 Hour Fitness" in x for x in r), r)
    check("nothing says heavier", "heavier" not in text(p, "#profCard"))
    check("the sets and the reasons are folded", not shown(p, ".wp-bar") and "Sets each week for each muscle" in text(p, "#pfFoldBars") and "Why your plan looks like this" in text(p, "#pfFoldWhy"))
    p.click("#pfFoldBars"); p.wait_for_timeout(80)
    check("a fold opens in place and keeps its place", shown(p, ".wp-bar") and '"pfFoldBars"' in focus(p) and p.get_attribute("#pfFoldBars", "aria-expanded") == "true")
    p.click("#pfFoldBars")

    # ---- a day, opened ----
    p.click('[data-gpday="0"]'); p.wait_for_timeout(80)
    m0 = moves(p)
    check("a day opens on where, how long, and what you'll do", shown(p, '[data-pfgat^="0|"]') and shown(p, "[data-pfdayt]") and len(m0) >= 5 and "Fitted to Apartment" in text(p, ".wp-fit"), m0)
    n = int(re.search(r"(\d+) movement", text(p, ".wp-fit")).group(1))
    targets(p, "#profCard button", "a day opened"); contrast(p, "#profCard *", "a day opened, light"); no_sideways(p, "a day opened")
    p.click('[data-pfhow="%s"]' % m0[0]); p.wait_for_timeout(80)
    check("tapping a name shows how to do it", "Where you should feel it" in text(p, ".bc-howto") and "Watch for" in text(p, ".bc-howto") and '"pfhow"' in focus(p), text(p, ".bc-howto"))
    contrast(p, "#profCard .bc-howto *", "how to do it, light")
    p.click('[data-pfswap="%s"]' % m0[0]); p.wait_for_timeout(80)
    opts = p.evaluate("() => [...document.querySelectorAll('[data-pfswapto]')].map(b => b.dataset.pfswapto)")
    check("Swap closes the how-to and offers what that gym can do", not shown(p, ".bc-howto") and len(opts) >= 2 and "with what’s at Apartment" in text(p, "#pfSwapList")
          and "Machine Chest Press" not in opts and m0[0] not in opts, opts)
    targets(p, "#pfSwapList button", "Swap"); contrast(p, "#pfSwapList *", "Swap, light")
    # every movement of a day at the apartment: nothing it hasn't got
    off = []
    for m in m0[1:]:
        p.click('[data-pfswap="%s"]' % m); p.wait_for_timeout(40)
        off += p.evaluate("""() => [...document.querySelectorAll('#pfSwapList .sw-opt')].filter(b => /machine|smith|kettlebell|band/i.test(b.querySelector('.need').innerText.replace(/cable machine/ig, '')))
            .map(b => b.dataset.pfswapto)""")
        p.click("#pfSwapKeep")
    check("Swap never offers what the apartment hasn't got", not off, off)
    p.click('[data-pfswap="%s"]' % m0[0]); p.wait_for_timeout(60)
    p.click('[data-pfswapto="%s"]' % opts[0]); p.wait_for_timeout(80)
    m1 = moves(p)
    check("the swap is made in the same place, and said", m1 == [opts[0]] + m0[1:] and text(p, "#pfGDid") == opts[0] + " is in for " + m0[0] + ".", (m1, text(p, "#pfGDid")))
    check("and the next tap starts from there", json.loads(focus(p)).get("pfswap") == opts[0], focus(p))
    # take one off
    last = m1[-1]; p.click('[data-pfswap="%s"]' % last); p.click("#pfSwapOff"); p.wait_for_timeout(80)
    check("Take it off: gone, and said", moves(p) == m1[:-1] and "Took off " + last in text(p, "#pfGDid"), moves(p))
    # add one, from the list
    p.click("#pfAddGo"); p.click('[data-pfaddg="abs"]'); p.wait_for_timeout(80)
    adds = p.evaluate("() => [...document.querySelectorAll('[data-pfaddm]')].map(b => b.dataset.pfaddm)")
    check("+ Add a movement: by what it works, six at first, and the rest one tap away", len(adds) == 6 and "Show all" in text(p, "#pfAddAll"), adds)
    targets(p, "#pfAddBox button", "+ Add a movement"); fields16(p, "#pfAddBox", "+ Add a movement"); contrast(p, "#pfAddBox *", "+ Add a movement, light"); no_sideways(p, "+ Add a movement")
    p.click("#pfAddAll"); p.wait_for_timeout(80)
    alln = p.evaluate("() => document.querySelectorAll('[data-pfaddm]').length")
    check("Show all shows them all", alln > 6 and not shown(p, "#pfAddAll"), alln)
    p.click('[data-pfaddm="%s"]' % adds[0]); p.wait_for_timeout(80)
    check("it goes on with 3 sets, and that's said", moves(p)[-1] == adds[0] and sets(p)[-1].startswith("3 ×") and text(p, "#pfGDid") == "Added " + adds[0] + ", 3 sets.", (moves(p), text(p, "#pfGDid")))
    check("what the day works follows it", "abs" in [x for x in rows(p) if "Upper" in x][0], rows(p))
    # typed
    p.click("#pfAddGo"); p.click("#pfAddOwn"); p.wait_for_timeout(60)
    check("an empty name says so", "Type its name" in text(p, "#pfAddSay"), text(p, "#pfAddSay"))
    p.fill("#pfAddN", m0[1]); p.click("#pfAddOwn"); p.wait_for_timeout(60)
    check("one already in it says so, and what was typed stays", "is in this workout already" in text(p, "#pfAddSay") and p.input_value("#pfAddN") == m0[1], text(p, "#pfAddSay"))
    p.fill("#pfAddN", "Bosu thing"); p.click("#pfAddOwn"); p.wait_for_timeout(60)
    check("one of their own goes in, and says the Gym tab will ask what it works", "Bosu thing" in moves(p) and "will ask what it works" in text(p, "#pfGDid"), text(p, "#pfGDid"))
    want = moves(p); p.click("#pfAddGo"); p.fill("#pfAddN", "leg press"); p.click("#pfAddOwn"); p.wait_for_timeout(60)
    got = [x for x in moves(p) if x not in want]
    check("one this gym can't do: what stands in for it, and how to fix it", len(got) <= 1 and "Leg Press" not in moves(p) and "Apartment doesn’t have what Leg Press needs" in text(p, "#pfGDid")
          and "tick it" in text(p, "#pfGDid"), (got, text(p, "#pfGDid")))
    if got: p.click('[data-pfswap="%s"]' % got[0]); p.click("#pfSwapOff"); p.wait_for_timeout(60)
    # its own length
    before = sets(p); p.click('[data-pfdayt="30"]'); p.wait_for_timeout(80)
    r30 = [x for x in rows(p) if "Upper" in x][0]
    check("30 min for that day alone: fewer sets, and the other days as they were", sum(int(x[0]) for x in sets(p)) < sum(int(x[0]) for x in before)
          and p.get_attribute('[data-pfdayt="30"]', "aria-pressed") == "true" and sum("about 60 min" in x for x in rows(p)) >= 2, (before, sets(p), rows(p)))
    check("what they changed is still there", moves(p)[0] == opts[0] and adds[0] in moves(p) and "Bosu thing" in moves(p), moves(p))
    p.click('[data-pfdayt="60"]'); p.wait_for_timeout(60)
    check("back to an hour: the same sets again", sets(p) == before, (before, sets(p)))

    # ---- Move to another day ----
    p.click("#pfMoveGo"); p.wait_for_timeout(80)
    mv = p.evaluate("() => [...document.querySelectorAll('[data-pfmoveto]')].map(b => b.innerText.replace(/\\n+/g, ' | '))")
    check("Move: the other six days, and what's there now", len(mv) == 6 and "Sunday | a rest day now" in mv and "Tuesday | trades with Lower" in mv, mv)
    targets(p, "#pfMoveBox button", "Move to another day")
    p.click('[data-pfmoveto="2"]'); p.wait_for_timeout(100)
    r = rows(p)
    check("onto a day with a workout: they trade, and that's said", text(p, "#pfGDid") == "Upper is on Tuesday now, and Lower is on Monday." and r[1].startswith("MON | B | Lower") and r[2].startswith("TUE | A | Upper"), (text(p, "#pfGDid"), r))
    check("and everything changed in it came along", moves(p)[0] == opts[0] and "Bosu thing" in moves(p), moves(p))
    p.click("#pfMoveGo"); p.click('[data-pfmoveto="0"]'); p.wait_for_timeout(100)
    r = rows(p)
    check("onto a rest day: that day rests instead", r[0].startswith("SUN | A | Upper") and r[2].startswith("TUE | R | Rest"), r)
    # two alike in a row: said, not stopped
    p.click('[data-gpday="0"]'); p.click('[data-gpday="4"]'); p.click("#pfMoveGo"); p.click('[data-pfmoveto="2"]'); p.wait_for_timeout(100)
    check("two alike back to back: said, and it still goes", "are back to back" in text(p, "#pfGTight"), (rows(p), text(p, "#pfGTight")))
    p.click("#pfFoldWhy"); p.wait_for_timeout(60)
    check("and the reasons don't claim a day between", "with a day or more to recover" not in text(p, "#profCard"))
    p.click("#pfMoveGo"); p.click('[data-pfmoveto="6"]'); p.wait_for_timeout(80)
    check("moved back: no warning", not shown(p, "#pfGTight"), (text(p, "#pfGTight"), rows(p)))
    # back through the answers and forward: kept
    p.click('[data-gpday="0"]'); p.wait_for_timeout(60); keep = (moves(p), rows(p))
    p.click("#pfBack"); p.wait_for_timeout(100); p.click("#pfCardioNext"); p.wait_for_timeout(150); p.click('[data-gpday="0"]'); p.wait_for_timeout(80)
    check("Back and forward again: the changes are kept", (moves(p), rows(p)) == keep, (moves(p), keep[0]))

    # ---- when to start ----
    check("it starts today unless they say", p.get_attribute('[data-pfgstart="today"]', "aria-pressed") == "true" and "Your first workout is Pull, today." in text(p, "#pfGStartSay"), text(p, "#pfGStartSay"))
    check("the learning weeks are said where the start is", "Your first 2 weeks are learning weeks" in text(p, "#pfGStart"))
    p.click('[data-pfgstart="pick"]'); p.wait_for_timeout(60); p.click("#pfPlanUse"); p.wait_for_timeout(80)
    check("Pick a day with none picked: said, and it stays", "Pick a day to start" in text(p, "#pfErr") and text(p, "#profTitle") != "Your starting point", text(p, "#pfErr"))
    fields16(p, "#profCard", "the start day"); targets(p, "#pfGStart button", "when to start")
    p.evaluate("d => { const e = document.getElementById('pfGStartOn'); e.value = d; e.dispatchEvent(new Event('input', { bubbles: true })); }", day(200)); p.click("#pfPlanUse"); p.wait_for_timeout(60)
    check("a day too far off is not taken", "next 60 days" in text(p, "#pfErr"), text(p, "#pfErr"))
    p.click('[data-pfgstart="mon"]'); p.wait_for_timeout(80)
    check("Monday: the first workout and its date", "Your first workout is Lower, Monday, Jan 4." in text(p, "#pfGStartSay"), text(p, "#pfGStartSay"))
    plan_on_screen = moves(p)

    # ---- Your starting point ----
    p.click("#pfPlanUse"); p.wait_for_timeout(150)
    card = text(p, "#profCard")
    check("the weight is shown, not asked again; everything is optional", "196 lb, from About you." in card and "Everything here is optional" in card and not shown(p, "#pfSWt") and not shown(p, "#pfStartSkip"), card)
    targets(p, "#profCard button", "Your starting point"); fields16(p, "#profCard", "Your starting point"); contrast(p, "#profCard *", "Your starting point, light")
    p.click("#pfSLater"); p.wait_for_timeout(60)
    check("Later: said, with Take it now still there", "Later it is" in text(p, "#pfSLaterSay") and shown(p, "#pfSShoot") and shown(p, "#pfSPick") and not shown(p, "#pfSLater"))
    p.fill("#pfSWaist", "380"); p.click("#pfStartSave"); p.wait_for_timeout(150)
    check("a waist that can't be right is said, and nothing saved", "waist" in text(p, "#pfErr") and not (saved(p).get("profile") or {}).get("setup"), text(p, "#pfErr"))
    p.fill("#pfSWaist", "38"); p.click("#pfStartSave"); p.wait_for_timeout(600)
    s = saved(p)
    check("saved, and said", not shown(p, "#profGate") and "You’re all set" in bar(p), bar(p))
    gp = s["gymPlan"]; ids = [x["id"] for x in s["routine"]["days"]]
    check("saved: the first workout is exactly what was on screen", [x["m"] for x in gp["days"][ids[0]]] == plan_on_screen and s["moves"][ids[0]] == plan_on_screen, (gp["days"][ids[0]], plan_on_screen))
    check("saved: no split is called heavier", not [x["name"] for x in s["routine"]["days"] if "heavier" in x["name"]], [x["name"] for x in s["routine"]["days"]])
    check("saved: the days as they were moved", s["week"][0] == ids[0] and s["week"][1] == ids[1] and s["week"][2] == "~rest", (s["week"], ids))
    check("saved: starts Monday, and so does cardio", gp["at"] == day(3) and gp.get("set") == T and s["cardioPlan"]["at"] == day(3), (gp["at"], s["cardioPlan"]))
    d = s["days"][T]
    check("saved: a check-in with the weight and the waist, and the photo waits", d["bw"] == 196 and abs(d["waist"] - 96.5) < .2 and "prog" in d and s.get("photoLater") is True, (d.get("bw"), d.get("waist"), s.get("photoLater")))

    # ---- What to do first ----
    f = text(p, "#begTour")
    check("What to do first: eat today, the photo later, the first workout on its day", all(x in f for x in ("Log what you eat", "at least", "Take your starting photo", "Your first workout: Lower", "24 Hour Fitness"))
          and "MONDAY, JAN 4" in f.upper() and f.index("starting photo") < f.index("first workout"), f)
    check("the tour is folded", not shown(p, "#begTour dl"))
    targets(p, "#begTour button", "What to do first"); contrast(p, "#begTour *", "What to do first, light")
    p.click("#tourFold"); p.wait_for_timeout(150)
    check("Where everything is opens the whole tour", all(x in text(p, "#begTour dl") for x in ("Macros".upper(), "GYM", "CARDIO", "PROGRESS", "LOG")), text(p, "#begTour dl"))

    # ---- before it starts ----
    go(p, "gym")
    g = text(p, "#gpLine")
    check("Gym: it says when the plan starts, and the first workout", "Starts Monday, Jan 4" in g and "Your first workout is Lower, Monday, Jan 4." in g and "Week 1" not in g, g)
    check("Gym: nothing missed, and no goal for a week it isn't in", not shown(p, "#gpMiss") and "workouts" not in text(p, "#gymGoal"), text(p, "#gymGoal"))
    targets(p, "#gpLine button", "a plan that hasn't started"); contrast(p, "#gpLine *", "a plan that hasn't started, light")
    go(p, "cardio")
    check("Cardio starts with it, and any before counts", "STARTS WITH YOUR PLAN, MONDAY, JAN 4" in text(p, "#bcLine").upper() and "head start" in text(p, "#bcLine"), text(p, "#bcLine"))
    waiting = saved(p)
    # start today instead
    go(p, "gym"); p.click("#gpStartNow"); p.wait_for_timeout(250)
    s = saved(p)
    check("Start today instead: it starts, says so, and today's workout is up", s["gymPlan"]["at"] == T and s["cardioPlan"]["at"] == T and "Your plan starts today · Pull" == bar(p) and "TODAY · PULL" in text(p, "#gpLine").upper(), (bar(p), text(p, "#gpLine")[:200]))
    p.click("#undoBtn"); p.wait_for_timeout(250)
    s = saved(p)
    check("Undo puts Monday back", s["gymPlan"]["at"] == day(3) and s["cardioPlan"]["at"] == day(3) and "Starts Monday" in text(p, "#gpLine"), s["gymPlan"]["at"])

    # ---- Progress: the photo waiting ----
    go(p, "progress")
    check("Progress: the starting photo is waiting, with a way to say no", "Best in the morning" in text(p, "#pgWait") and shown(p, "#pgWaitGo") and shown(p, "#pgWaitNo"), text(p, "#pgWait"))
    targets(p, "#pgWait button", "the photo waiting"); contrast(p, "#pgWait *", "the photo waiting, light")
    p.click("#pgWaitNo"); p.wait_for_timeout(200)
    check("No thanks: gone, said, and undone", not shown(p, "#pgWait") and "No starting photo" in bar(p) and "photoLater" not in saved(p), bar(p))
    p.click("#undoBtn"); p.wait_for_timeout(200); check("Undo brings it back", shown(p, "#pgWait"))
    p.click("#pgWaitGo"); p.wait_for_timeout(200)
    check("Add it now: today's check-in, with its weight and waist in it", p.input_value("#pgW").startswith("196") and p.input_value("#pgWaist") == "38", (p.input_value("#pgW"), p.input_value("#pgWaist")))
    p.click("#pgTips"); p.wait_for_timeout(100)
    check("the four photo tips are where photos are taken now", all(x in text(p, ".sp-tips") for x in ("Same spot, same light", "Morning, before you eat", "Same pose and clothes", "Same phone height")), text(p, ".sp-tips"))
    fields16(p, "#view", "a check-in with a waist"); contrast(p, ".pf-folded *", "the photo tips, light")
    p.set_input_files("#pgLib", PHOTO) if p.query_selector("#pgLib") else None; p.wait_for_timeout(700)
    p.fill("#pgWaist", "400"); p.click("#pgSave"); p.wait_for_timeout(200)
    check("a waist that can't be right is said", "waist" in text(p, ".pg-err"), text(p, ".pg-err"))
    p.fill("#pgWaist", "37.5"); p.click("#pgSave"); p.wait_for_timeout(700)
    s = saved(p); go(p, "progress")
    check("saved: the photo and the new waist, and nothing waits any more", s["days"][T]["prog"].get("photo") and abs(s["days"][T]["waist"] - 95.3) < .2 and not shown(p, "#pgWait") and "photoLater" not in s, (s["days"][T].get("waist"), s["days"][T].get("prog")))
    ctx.close()

    # ---- the days around the start ----
    # A Wednesday start: that week asks only for the workouts from Wednesday on.
    wed = copy.deepcopy(waiting); wed["gymPlan"]["at"] = day(5); wed["cardioPlan"]["at"] = day(5); wed["seen"] = True
    ctx, p = open_phone(b, stored=wed, now=day(3)); go(p, "gym")
    full = len(wed["gymPlan"]["days"])
    left = sum(1 for i in range(5, 9) if wed["week"][(FRI + datetime.timedelta(days=i)).isoweekday() % 7] in wed["gymPlan"]["days"])
    gg = text(p, "#gymGoal")
    check("the week it starts in counts its days left, and says it starts", "of %d workouts" % left in gg and "your plan starts Wednesday" in gg and left < full, (gg, left, full))
    check("Monday before it: nothing planned, nothing missed", not shown(p, "#gpMiss") and "Starts Wednesday" in text(p, "#gpLine") and not shown(p, ".wp-today"), text(p, "#gpLine"))
    ctx.close()
    ctx, p = open_phone(b, stored=waiting, now=day(3)); go(p, "gym")
    check("the day itself: Week 1, and its workout", "Week 1 of 2 learning weeks" in text(p, "#gpLine") and "TODAY · LOWER" in text(p, "#gpLine").upper() and not shown(p, "#gpWait"), text(p, "#gpLine")[:200])
    check("and no days before it read as missed", not shown(p, "#gpMiss"))
    go(p, "macros"); check("the daily line doesn't scold for the week before it", "0 of" not in text(p, "#dayLine") and "workouts" not in text(p, "#dayLine"), text(p, "#dayLine"))
    ctx.close()
    ctx, p = open_phone(b, stored=waiting, now=day(4)); go(p, "gym")
    check("the day after, nothing logged: Monday's is the one missed, not the days before the plan", "Missed Monday" in text(p, "#gpMiss"), text(p, "#gpMiss"))
    ctx.close()
    # changing it while it waits keeps the start day
    ctx, p = open_phone(b, stored=waiting); go(p, "gym"); p.click("#gpChange"); p.wait_for_timeout(200)
    p.click("#pfPlanNext") if shown(p, "#pfPlanNext") else (p.click("#pfWhereNext"), p.wait_for_timeout(120), p.click("#pfPlanNext")); p.wait_for_timeout(150)
    check("Change my plan while it waits: still Monday", p.get_attribute('[data-pfgstart="mon"]', "aria-pressed") == "true", text(p, "#pfGStart"))
    p.click('[data-gpday="0"]'); p.wait_for_timeout(80)
    check("and it opens on what they changed: movements and days", moves(p) == plan_on_screen and rows(p)[0].startswith("SUN | A | Upper") and shown(p, "#pfDayReset"), (moves(p), plan_on_screen, rows(p)))
    p.click("#pfDayReset"); p.wait_for_timeout(80)
    check("Put back the movements it came with", moves(p) == m0 and "back as they were" in text(p, "#pfGDid") and not shown(p, "#pfDayReset"), (moves(p), m0))
    p.click('[data-pfgstart="today"]'); p.click("#pfPlanUse"); p.wait_for_timeout(300); s = saved(p)
    check("starting today after all: cardio comes with it", s["gymPlan"]["at"] == T and s["cardioPlan"]["at"] == T, (s["gymPlan"]["at"], s["cardioPlan"]["at"]))
    p.click("#undoBtn"); p.wait_for_timeout(250); s = saved(p)
    check("Undo: the plan and the cardio as they were", s["gymPlan"] == waiting["gymPlan"] and s["cardioPlan"] == waiting["cardioPlan"])
    p.click("#gpChange"); p.wait_for_timeout(200)
    p.click("#pfWhereNext") if shown(p, "#pfWhereNext") else None; p.wait_for_timeout(120); p.click("#pfPlanNext"); p.wait_for_timeout(150)
    p.click("#pfPlanUse"); p.wait_for_timeout(300)
    check("used as it is: the same workouts on the same days", [[x["m"] for x in v] for v in saved(p)["gymPlan"]["days"].values()] == [[x["m"] for x in v] for v in waiting["gymPlan"]["days"].values()])
    check("and it says when it starts", "it starts Monday, Jan 4" in bar(p) and saved(p)["gymPlan"]["at"] == day(3), bar(p))
    ctx.close()
    started = copy.deepcopy(waiting); started["gymPlan"]["at"] = day(-10); started["gymPlan"].pop("set", None)
    ctx, p = open_phone(b, stored=started); go(p, "gym"); p.click("#gpChange"); p.wait_for_timeout(200)
    p.click("#pfWhereNext") if shown(p, "#pfWhereNext") else None; p.wait_for_timeout(120); p.click("#pfPlanNext"); p.wait_for_timeout(150)
    check("a plan under way isn't asked when to start", not shown(p, "#pfGStart"))
    ctx.close()

    # ---- Whenever I can, kilograms and a small phone ----
    ctx, p = open_phone(b, size=SMALL, scheme="dark"); setup(p, when="flex", gyms=1, want="gain")
    p.click('[data-gpday="0"]'); p.wait_for_timeout(80)
    check("Whenever I can: no day to move to, one gym so no Where", not shown(p, "#pfMoveGo") and not shown(p, "[data-pfgat]") and not shown(p, ".wp-gym"))
    p.click("[data-pfhow] >> nth=0"); p.wait_for_timeout(60); no_sideways(p, "a day opened at 320px"); targets(p, "#profCard button", "a day opened at 320px")
    contrast(p, "#profCard *", "Your plan, dark")
    p.click("[data-pfswap] >> nth=0"); p.wait_for_timeout(60); contrast(p, "#profCard *", "Swap, dark"); no_sideways(p, "Swap at 320px")
    p.click("#pfAddGo"); p.click('[data-pfaddg="chest"]'); p.wait_for_timeout(60); contrast(p, "#profCard *", "+ Add a movement, dark"); no_sideways(p, "+ Add at 320px")
    p.click('[data-pfgstart="mon"]'); p.wait_for_timeout(60)
    check("in order: whenever they train from that day", "whenever you train from Monday, Jan 4" in text(p, "#pfGStartSay"), text(p, "#pfGStartSay"))
    p.click('[data-pfgstart="today"]'); done(p)
    f = text(p, "#begTour")
    check("gaining: at least, and a first workout whenever they train", "At least" in f and "Or whenever you train next" in f, f)
    contrast(p, "#begTour *", "What to do first, dark"); p.click("#tourFold"); p.wait_for_timeout(80); contrast(p, "#begTour *", "the tour, dark"); no_sideways(p, "What to do first at 320px")
    go(p, "progress"); contrast(p, "#pgWait *", "the photo waiting, dark")
    ctx.close()

    # ---- no gym days, and their own routine ----
    ctx, p = open_phone(b); setup(p, days="0"); cardio_step(p); p.click("#pfStartSave"); p.wait_for_timeout(500)
    f = text(p, "#begTour")
    check("no gym days: their cardio is what to do first, and no workout", "Your first cardio" in f and "first workout" not in f and "60 min a week" in f, f)
    ctx.close()
    # A tape measure on About you: its waist is on the last step already.
    ctx, p = open_phone(b); born(p); p.click("#pfPickBeg"); p.click('[data-pfsex="m"]')
    p.click('[data-pfunit="kg"]'); p.fill("#pfWt", "89"); p.fill("#pfCm", "180")
    p.click("#pfBfHow"); p.wait_for_timeout(100); p.fill("#pfTapeW", "92"); p.fill("#pfTapeN", "39"); p.click("#pfTapeUse"); p.wait_for_timeout(100)
    p.click("#pfNext"); p.wait_for_timeout(100)
    for s_ in ('[data-pfbwt="same"]', '[data-pfbday="sit"]', '[data-pfbgym="3"]', "#pfGymNext"): p.click(s_)
    p.wait_for_timeout(100); p.click("#pfNoPlan"); p.wait_for_timeout(150); cardio_step(p, count="none")
    card = text(p, "#profCard")
    check("kilograms: the weight in kg, the waist in cm", "89 kg, from About you." in card and "WAIST · CM" in card.upper(), card[:300])
    check("and the one from the tape measure is in already, not asked twice", p.input_value("#pfSWaist") == "92", p.input_value("#pfSWaist"))
    p.click("#pfSWtGo"); p.wait_for_timeout(80); p.fill("#pfSWt", "88.5"); p.click("#pfStartSave"); p.wait_for_timeout(500)
    s = saved(p); d = s["days"][T]
    check("a weight changed on the last step is the one saved, and the waist in cm", abs(d["bw"] - 88.5 * 2.20462) < .2 and d["waist"] == 92, (d.get("bw"), d.get("waist")))
    f = text(p, "#begTour")
    check("gym days but no plan: add your own, or Build my plan", "Your first workout" in f and "Build my plan" in f, f)
    p.click("#undoBtn"); p.wait_for_timeout(300); s = saved(p)
    check("Undo takes the starting point back out", "photoLater" not in s and "waist" not in (s["days"].get(T) or {}) and "prog" not in (s["days"].get(T) or {}), (s.get("photoLater"), s["days"].get(T)))
    ctx.close()

print()
bad = [r for r in res if r[0] == "FAIL"]
for st_, n, det in res:
    print(("  ok  " if st_ == "PASS" else "  ✕   ") + n + ("" if st_ == "PASS" else "   <- %s" % (det,)))
if errs: print("page errors:", errs[:5])
print("\n%d passed, %d FAILED" % (len(res) - len(bad), len(bad)))
sys.exit(1 if bad or errs else 0)
