"""Pro or Beginner (b112), on a phone.

Asked for by Tommy (2026-12-05) and designed with him tab by tab: setup asks
how someone wants to start. Pro is the app as it was. Beginner is the same
app and the same log, with the numbers worked out from plain questions and
each one explained. The first build covered setup and Macros; b114 adds the
Gym tab's plan.

Like tests/profile.py, this suite answers the age check itself. It checks that:
- setup opens on Pro or Beginner (1 of 3), and Skip for now still gets in
- Beginner's About you leaves out "How active": its numbers step asks it in
  plain words (your day outside the gym, days in the gym)
- the numbers are calcNumbers()'s, worked out live, in words, with the working
  behind an i (Mifflin-St Jeor, the day and gym days, a pound is 3,500 kcal)
- nothing unsafe is offered: a pace past 1% of the weight a week or under the
  floor is not shown at all, and a date that asks too much offers only the
  safe number of weeks (the owner's rule, 2026-12-06)
- By a date keeps a plan exactly as Plan it does (b111): bwPlan and bwGoal
- Save keeps mode, day, act, aim, gym days and the target, says so, has Undo
- typing the weeks keeps the box (only the answer is redrawn)
- Macros shows a Beginner today's target in words with its own i; Pro and a
  phone from before b112 (no mode) don't
- Settings, You switches Beginner and Pro, and nothing logged changes
- the gym plan (b114): Beginner's setup goes on to the training questions
  (days first, then time, goal, what to work on most, the rest, lifted
  before) and Your plan (the week, the sets each muscle gets, why); Use this
  plan makes the splits, the week's plan and the sets and reps, with Undo;
  the Gym tab says the plan and the day's sets, and builds or changes one
- every plan the builder can make keeps its rules: no muscle past about 20
  sets a week (22), 8 to keep, 6 for "keep the rest", the workout
  inside the time, no movement twice in a workout, every movement known
- the movement list and Swap (b115): every movement on the list has its
  muscles, pattern, kind, level, equipment and a three-part how-to; every
  plan movement is on it; Swap offers the same pattern first, then the same
  main muscles, never itself, never a movement already in that workout, and
  no timed hold for reps; Just today swaps the day and From now on the
  split's list and the plan, each with Undo; a card with nothing logged
  offers Swap; Add movement finds one by what it works; Pro sees none of it
- the Beginner card (b116): the planned sets × reps and rest, its i, a
  first-weight tip, How to do it (open in the learning weeks) and Swap side by
  side, a row for each planned set, the technique box out of the way, time to
  go up when every set reached the top last time, the rest timer on its own,
  and Pro's card unchanged
- Beginner's cardio (b117): setup asks what to count it in with nothing
  chosen, what they like and when it suits them; Calories turns into minutes
  of each kind at their weight; No cardio while losing offers eat a little
  less (never under the floor) or go a little slower; saved as the cardio
  goal and plan; the Cardio tab's Your cardio line, today's planned cardio
  and Start; Pro sees none of it
- The goal follows what they do (b118): a week reached raises it (losing:
  minutes +20 to 250; steps +500 to 10,000) with Keep; two short weeks offer
  to start from what they did, losing with eat a little less or go a little
  slower, and the food comes back as the cardio builds; Keep stays quiet for
  4 weeks; Pro and a goal changed by hand are left alone
- Your day from Apple Health (b119), with a stand-in for the shell's
  HealthSteps and HealthWeight: setup's Count my steps for me picks the
  usual day from the last 4 weeks and saves where it came from; too few
  days or no Health says so; the web shows none of it; a change in steps
  offers Make it / Keep on Macros with the numbers; steps above the usual
  day count toward a calorie goal, and never toward the wrap-up's burned twice
- the faults found designing setup again (b124): nothing at the hardest level
  for someone new; no cardio session over 45 minutes while another day can
  share it, and it says where the rest went; the learning weeks start with
  the first set logged; 1 and 7 gym days carry over; a new weight on the last
  step works the numbers out again; Got it clear of the action button
- 44px targets, 16px fields, contrast in light and dark, no sideways scroll
"""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os, io, re, json, math, datetime, threading, functools, sys, struct, zlib, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "iron-ledger-v1"
SRC = io.open(os.path.join(ROOT, "mntl-dt.html"), encoding="utf-8").read()
BUILD = re.search(r'BUILD = "([^"]+)"', SRC).group(1)
TERMS = re.search(r'var TERMS = "([^"]+)"', SRC).group(1)
PHONE = {"width": 393, "height": 852}
SMALL = {"width": 320, "height": 640}
TODAY = datetime.date.today()
T = TODAY.isoformat()
G = {"cal": {"dir": "-", "v": 2000}, "pro": {"dir": "+", "v": 150}}
LB_KG = 0.45359237


def png_file(w=60, h=90):
    # A small solid PNG to stand in for a progress photo.
    raw = b"".join(b"\x00" + b"\x40\x90\x88" * w for _ in range(h))
    def chunk(t, d): return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")
    f = tempfile.NamedTemporaryFile(suffix=".png", delete=False); f.write(data); f.close()
    return f.name
PHOTO = png_file()

res = []
errs = []
def check(n, ok, det=""):
    res.append(("PASS" if ok else "FAIL", n, det))


def age_on(y, m, dd):
    a = TODAY.year - y
    return a - 1 if (TODAY.month, TODAY.day) < (m, dd) else a


def jsround(x):
    return math.floor(x + 0.5)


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


def where(p, lift="new"):
    """Through Where you train (b125): lifted before or not, at a commercial
    gym, which has everything, so the plan is the one the answers ask for."""
    p.wait_for_selector("[data-pfwhere]")
    if p.query_selector("[data-pfglift]"): p.click('[data-pfglift="%s"]' % lift)
    if p.get_attribute('[data-pfwhere="big"]', "aria-pressed") != "true": p.click('[data-pfwhere="big"]')
    p.click("#pfWhereNext"); p.wait_for_timeout(200)


def gym_days(p, n):
    """How many gym days a week (b126): the count they gave stands, with a
    Change that opens the numbers."""
    if not p.query_selector("[data-pfgdays]"): p.click("#pfGPick"); p.wait_for_timeout(80)
    p.click('[data-pfgdays="%s"]' % n); p.wait_for_timeout(80)


def on_days(p):
    return p.evaluate("() => [...document.querySelectorAll('[data-pfgon][aria-pressed=\"true\"]')].map(b => b.innerText).join(' ')")


def fixture(**more):
    s = {"days": {T: {"food": [{"id": "f1", "cal": 480, "pro": 40, "note": "Eggs and oats"}], "lifts": [], "updated": 1, "goal": G}},
         "moves": {}, "movesOwned": True, "goal": G, "region": "United States",
         "pantry": [], "v": 1, "build": BUILD, "seen": True,
         "consent": {"adult": True, "terms": TERMS, "termsAt": 1}}
    s.update(more)
    return s


def open_phone(b, stored=None, size=PHONE, scheme=None):
    ctx = b.new_context(viewport=size, has_touch=True, is_mobile=True, color_scheme=scheme or "light")
    ctx.add_init_script("delete window.claude;")
    if stored is not None:
        ctx.add_init_script("if (location.protocol !== 'about:' && !window.name) { window.name = 'seeded'; "
                            "localStorage.getItem(%r) || localStorage.setItem(%r, %s) }"
                            % (KEY, KEY, json.dumps(json.dumps(stored))))
    p = ctx.new_page()
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto(BASE)
    p.wait_for_timeout(700)
    past_welcome(p)
    return ctx, p


def text(p, sel):
    return p.evaluate("s => { const e = document.querySelector(s); return e ? e.innerText : '' }", sel)
def shown(p, sel):
    return p.evaluate("s => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0 }", sel)
def saved(p):
    return p.evaluate("k => { try { return JSON.parse(localStorage.getItem(k)) } catch (e) { return null } }", KEY) or {}
def past_welcome(p):
    """Past the welcome (b129), which tests/agecheck.py checks; this suite
    starts at the question after it."""
    if shown(p, "#ageHello"):
        p.click("#helloGo"); p.wait_for_timeout(300)


def bar(p):
    return p.evaluate("() => document.getElementById('undobar').hidden ? '' : document.getElementById('undoLabel').textContent")


def born(p, y="1992", m="3", dd="14"):
    past_welcome(p)
    p.select_option("#dobM", m); p.fill("#dobD", dd); p.fill("#dobY", y)
    p.click("#ageGo"); p.wait_for_timeout(400)


def NATIVE_OK(p):
    ok = p.evaluate("() => !!(window.Capacitor && window.Capacitor.isPluginAvailable('HealthSteps'))")
    check("the Apple Health stand-in is in place", ok)
    return ok


def about(p, sex="m", wt="206", ft="5", inch="11"):
    p.click('[data-pfsex="%s"]' % sex); p.wait_for_timeout(100)
    p.fill("#pfWt", wt); p.fill("#pfFt", ft); p.fill("#pfIn", inch)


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


def no_sideways(p, what):
    check("%s: no sideways scroll" % what, p.evaluate(
        "() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('#profCard')].every(e => e.scrollWidth <= e.clientWidth + 1)"))


# What the calculator says for the man in these checks: male, born 1992-03-14,
# 206 lb, 5'11", an office day and 4 gym days (1.55).
AGE = age_on(1992, 3, 14)
KG = 206 * LB_KG
CM = 71 * 2.54
BMR = 10 * KG + 6.25 * CM - 5 * AGE + 5
TDEE = BMR * 1.55
CAL_1LB = jsround((TDEE - 500) / 10) * 10
PRO = jsround(206 * 0.85 / 5) * 5
PRO_PLAN = jsround(200 * 0.85 / 5) * 5      # on a plan, protein is for the weight being gone to


with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---- setup: Pro or Beginner first ----
    ctx, p = open_phone(b)
    born(p)
    check("setup opens on Pro or Beginner, 1 of 3", text(p, "#profTitle") == "How do you want to start?"
          and "SET UP · 1 OF 3" in text(p, "#profCard").upper() and shown(p, "#pfPickPro") and shown(p, "#pfPickBeg"))
    check("both are said plainly", "know your split" in text(p, "#pfPickPro") and "New to the gym" in text(p, "#pfPickBeg"))
    targets(p, "#profCard button", "Pro or Beginner")
    contrast(p, "#profCard *", "Pro or Beginner, light")
    p.click("#pfPickBeg"); p.wait_for_timeout(200)
    check("Beginner: About you, 2 of 8, without How active", text(p, "#profTitle") == "About you"
          and "SET UP · 2 OF 8" in text(p, "#profCard").upper() and not shown(p, "#pfAct") and text(p, "#pfNext").upper() == "NEXT: YOUR NUMBERS")
    about(p)
    p.click("#pfNext"); p.wait_for_timeout(250)
    check("Beginner: Your numbers, 3 of 8", text(p, "#profTitle") == "Your numbers" and "SET UP · 3 OF 8" in text(p, "#profCard").upper())
    check("nothing answered: it says what to do next", "Pick what you want your weight to do" in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    p.click("#pfGymNext"); p.wait_for_timeout(200)
    check("Next before answering: said, and still here (rule 3)", "Answer each question" in text(p, "#pfErr")
          and text(p, "#profTitle") == "Your numbers" and not (saved(p).get("profile") or {}).get("mode"), text(p, "#pfErr"))
    p.click('[data-pfbwt="lose"]'); p.wait_for_timeout(100)
    check("Lose: three ways, each in words", shown(p, '[data-pfbpace="1"]') and shown(p, '[data-pfbpace="0.5"]') and shown(p, '[data-pfbpace="date"]')
          and "Steady · 1 lb a week" in text(p, '[data-pfbpace="1"]'))
    p.click('[data-pfbpace="1"]'); p.wait_for_timeout(100)
    check("still to answer: the day", "your day outside the gym" in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    p.click('[data-pfbday="sit"]'); p.wait_for_timeout(100)
    p.click('[data-pfbgym="4"]'); p.wait_for_timeout(150)
    say = text(p, "#pfBegSay")
    check("answered: the calculator's numbers, in words", ("About %s kcal a day and %d g of protein." % (format(CAL_1LB, ","), PRO)) in say
          and "To lose about 1 lb a week." in say, (say, CAL_1LB, PRO))
    check("the working is behind an i, closed at first", shown(p, "#pfBegI") and not shown(p, "#pfBegWhy")
          and p.get_attribute("#pfBegI", "aria-expanded") == "false")
    p.click("#pfBegI"); p.wait_for_timeout(150)
    why = text(p, "#pfBegWhy")
    check("the i: Mifflin-St Jeor, the day and gym days, a pound is 3,500 kcal, protein per pound",
          "Mifflin-St Jeor" in why and format(jsround(TDEE / 10) * 10, ",") in why and "3,500 kcal" in why and "0.85 g for every pound" in why, why)
    check("the i stays where it was pressed", p.evaluate("() => document.activeElement && document.activeElement.id") == "pfBegI")
    check("the estimate note is beside the numbers", "not medical advice" in text(p, "#pfBegSay"))
    targets(p, "#profCard button, #profCard input, #profCard select", "Your numbers")
    fields16(p, "#profCard", "Your numbers")
    contrast(p, "#profCard *", "Your numbers, light")
    no_sideways(p, "Your numbers")

    # ---- By a date: only safe weeks are offered ----
    p.click('[data-pfbpace="date"]'); p.wait_for_timeout(150)
    check("By a date: how much and how many weeks", shown(p, "#pfBLose") and shown(p, "#pfBWeeks"))
    fields16(p, "#profCard", "By a date")
    p.fill("#pfBLose", "6"); p.fill("#pfBWeeks", "2"); p.wait_for_timeout(150)
    check("typing the weeks keeps the box", p.evaluate("() => document.activeElement && document.activeElement.id") == "pfBWeeks")
    say = text(p, "#pfBegSay")
    check("6 lb in 2 weeks: too much, said, and only the safe weeks offered",
          ("more than 1% of your weight a week" in say or "less than is safe" in say) and shown(p, '[data-pfbsafe="3"]')
          and text(p, '[data-pfbsafe="3"]').upper() == "MAKE IT 3 WEEKS", say)
    p.click("#pfGymNext"); p.wait_for_timeout(200)
    check("an unsafe date can't go on", "isn’t safe" in text(p, "#pfErr") and text(p, "#profTitle") == "Your numbers", text(p, "#pfErr"))
    p.click('[data-pfbsafe="3"]'); p.wait_for_timeout(150)
    need = jsround((TDEE - 6 * 3500 / 21) / 10) * 10
    say = text(p, "#pfBegSay")
    check("Make it 3 weeks: the weeks are filled in, and the numbers follow",
          p.input_value("#pfBWeeks") == "3" and ("About %s kcal a day" % format(need, ",")) in say and "To lose 6 lb in 3 weeks" in say, (say, need))

    # ---- Where you train (b125) ----
    p.click("#pfGymNext"); p.wait_for_timeout(250)
    check("then Where you train, 4 of 8, nothing picked for them", text(p, "#profTitle") == "Where you train" and "SET UP · 4 OF 8" in text(p, "#profCard").upper()
          and all(x.get_attribute("aria-pressed") == "false" for x in p.query_selector_all("#profCard [data-pfglift], #profCard [data-pfwhere]")))
    p.click("#pfWhereNext"); p.wait_for_timeout(150)
    check("Next before answering: asks about lifting", "lifted before" in text(p, "#pfErr") and text(p, "#profTitle") == "Where you train", text(p, "#pfErr"))
    p.click('[data-pfglift="lifted"]'); p.click("#pfWhereNext"); p.wait_for_timeout(150)
    check("then where", text(p, "#profTitle") == "Where you train" and len(text(p, "#pfErr")) > 10 and "lifted before" not in text(p, "#pfErr"), text(p, "#pfErr"))
    where(p, "lifted")

    # ---- the training questions (b114) ----
    check("then the training questions, 5 of 8", text(p, "#profTitle") == "Let’s build your plan" and "SET UP · 5 OF 8" in text(p, "#profCard").upper())
    check("lifted before isn't asked twice", not shown(p, "[data-pfglift]"))
    check("the health line, as information", "Check with your doctor before you start" in text(p, "#pfDoc"), text(p, "#pfDoc"))
    check("days come first, and the gym days already given are answered, on the usual days", p.evaluate(
          "() => document.querySelector('#profCard [data-pfgon]').compareDocumentPosition(document.querySelector('#profCard [data-pfgtime]')) & 4") > 0
          and "4 days, from your numbers." in text(p, "#pfGSays") and on_days(p) == "Mon Tue Thu Fri" and not shown(p, "[data-pfgdays]"), (text(p, "#pfGSays"), on_days(p)))
    p.click("#pfPlanNext"); p.wait_for_timeout(150)
    check("Next before answering: says what's missing", "how long each time" in text(p, "#pfErr") and text(p, "#profTitle") == "Let’s build your plan", text(p, "#pfErr"))
    gym_days(p, 5)
    check("another count: said, and Your numbers follow it", "Your numbers follow it" in text(p, "#pfGSays") and on_days(p) == "Mon Tue Thu Fri Sat", (text(p, "#pfGSays"), on_days(p)))
    p.click("#pfBack"); p.wait_for_selector("[data-pfwhere]")
    check("Back goes to Where you train, its answers kept", p.get_attribute('[data-pfwhere="big"]', "aria-pressed") == "true"
          and p.get_attribute('[data-pfglift="lifted"]', "aria-pressed") == "true")
    p.click("#pfBack"); p.wait_for_selector("[data-pfbgym]")
    check("days here and gym days on Your numbers are one answer", p.get_attribute('[data-pfbgym="5"]', "aria-pressed") == "true")
    p.click("#pfGymNext"); where(p, "new")
    gym_days(p, 4)
    check("new to it: three lengths, an hour the most", p.evaluate("() => [...document.querySelectorAll('[data-pfgtime]')].map(b => b.innerText).join('|')") == "30 min|45 min|1 hour or more")
    p.click('[data-pfgtime="60"]'); p.wait_for_timeout(100)
    check("and what to do with longer", "Warm up for 10 minutes" in text(p, "#pfGLong") and "finish with cardio" in text(p, "#pfGLong"), text(p, "#pfGLong"))
    check("three things to want, losing fat not one of them", p.evaluate("() => [...document.querySelectorAll('[data-pfggoal]')].map(b => b.innerText).join('|')") == "Build muscle|Get stronger|Stay fit and healthy")
    p.click('[data-pfggoal="keep"]'); p.wait_for_timeout(100)
    check("Stay fit and healthy: nothing to grow, so no focus asked", not shown(p, "[data-pfgfocus]"))
    p.click('[data-pfggoal="build"]'); p.wait_for_timeout(100)
    check("what they eat for is said beside it, as it is", "eating to lose by a date" in text(p, "#pfWtSay") and "still build muscle while they lose" in text(p, "#pfWtSay"), text(p, "#pfWtSay"))
    p.click('[data-pfgfocus="all"]'); p.wait_for_timeout(100)
    check("All over: no question about the rest", not shown(p, "[data-pfgrest]"))
    p.click('[data-pfgfocus="lower"]'); p.wait_for_timeout(100)
    check("a focus: and the rest of you?", shown(p, '[data-pfgrest="little"]') and shown(p, '[data-pfgrest="keep"]'))
    p.click("#pfGFocI"); p.wait_for_timeout(100)
    check("its i says why it's asked, and keeps its place", "about 15–20 a week" in text(p, "#profCard")
          and p.evaluate("() => document.activeElement && document.activeElement.id") == "pfGFocI")
    p.click("#pfGFocI")
    p.click('[data-pfgrest="little"]')
    p.click("#pfBack"); p.wait_for_timeout(150); where(p, "lifted")
    check("back and forth keeps the training answers", p.get_attribute('[data-pfgfocus="lower"]', "aria-pressed") == "true"
          and p.get_attribute('[data-pfgtime="60"]', "aria-pressed") == "true")
    check("lifted before: longer is offered too", p.evaluate("() => [...document.querySelectorAll('[data-pfgtime]')].map(b => b.innerText).join('|')") == "30 min|45 min|1 hour|1½ hours or more")
    targets(p, "#profCard button", "the training questions")
    contrast(p, "#profCard *", "the training questions, light")
    no_sideways(p, "the training questions")
    # ---- the cardio questions (b117), a step of their own from b126 ----
    check("no cardio on this step", not shown(p, "[data-pfccount]") and text(p, "#pfPlanNext").upper() == "NEXT: YOUR CARDIO", text(p, "#pfPlanNext"))
    p.click("#pfPlanNext"); p.wait_for_timeout(200)
    check("then Your cardio, 6 of 8, nothing chosen for them", text(p, "#profTitle") == "Your cardio" and "SET UP · 6 OF 8" in text(p, "#profCard").upper()
          and all(p.get_attribute('[data-pfccount="%s"]' % k, "aria-pressed") == "false" for k in ("min", "steps", "cal", "none")))
    p.click("#pfCardioNext"); p.wait_for_timeout(150)
    check("Next without a cardio answer: says so", "count your cardio in" in text(p, "#pfErr"), text(p, "#pfErr"))
    p.click('[data-pfccount="cal"]'); p.wait_for_timeout(100)
    p.click("#pfCardioNext"); p.wait_for_timeout(150)
    check("Calories without how much they do now: says so", "how much cardio you do now" in text(p, "#pfErr"), text(p, "#pfErr"))
    p.click('[data-pfcnow="most"]'); p.click("#pfCardioNext"); p.wait_for_timeout(150)
    check("Calories without a kind: says so", "at least one kind" in text(p, "#pfErr"), text(p, "#pfErr"))
    p.click('[data-pfclike="Bike"]'); p.wait_for_timeout(60); p.click('[data-pfclike="Stairs"]'); p.wait_for_timeout(60)
    check("a kind picked keeps its place", p.evaluate("() => document.activeElement && document.activeElement.dataset.pfclike") == "Stairs")
    p.click('[data-pfcwhen="after"]'); p.wait_for_timeout(100)
    cs = text(p, "#profCard")
    check("Calories: what 150 minutes burn at 206 lb, and each kind in minutes", "You start at 930 kcal a week" in cs and "min of bike" in cs and "min of stairs" in cs, cs[-400:])
    p.click("#pfCCountI"); p.wait_for_timeout(100)
    cs = text(p, "#profCard")
    check("cardio's i: guidelines, step research, at your weight, and no cardio is fine", "150 a week" in cs and "8,000 a day" in cs
          and "about 930 kcal a week" in cs and "No cardio:" in cs and "recommend" not in cs.lower())
    p.click("#pfCCountI")
    targets(p, "#profCard button", "the cardio questions")
    contrast(p, "#profCard *", "the cardio questions, light")
    no_sideways(p, "the cardio questions")

    # ---- Your plan ----
    p.click("#pfCardioNext"); p.wait_for_timeout(250)
    card = text(p, "#profCard")
    check("Your plan, 7 of 8: named for what they asked", text(p, "#profTitle") == "Lower body & glutes, 4 days" and "SET UP · 7 OF 8" in card.upper(), text(p, "#profTitle"))
    check("the week: 4 workouts and 3 rest days", p.evaluate("() => document.querySelectorAll('#profCard .wp-week [data-gpday]').length") == 4
          and p.evaluate("() => document.querySelectorAll('#profCard .wp-week .wp-row.is-rest').length") == 3)
    p.click('[data-gpday="0"]'); p.wait_for_timeout(100)
    moves = p.evaluate("() => [...document.querySelectorAll('#profCard .wp-moves li')].map(l => l.innerText)")
    check("a day opens on its movements, with sets × reps", len(moves) >= 3 and all("×" in m for m in moves) and "Hip Thrust" in moves[0], moves)
    check("the day keeps its place", p.evaluate("() => document.activeElement && document.activeElement.dataset.gpday") == "0")
    p.click("#pfFoldBars"); p.click("#pfFoldWhy"); p.wait_for_timeout(80); card = text(p, "#profCard")
    bars = p.evaluate("() => Object.fromEntries([...document.querySelectorAll('#profCard .wp-bar')].map(b => [b.children[0].innerText, parseFloat(b.querySelector('b').innerText)]))")
    check("the sets each week: glutes, quads and hamstrings grow most, nothing past 22", bars.get("Glutes", 0) >= 15 and bars.get("Quads", 0) >= 12
          and bars.get("Hamstrings", 0) >= 12 and max(bars.values()) <= 22 and bars.get("Chest", 0) < bars.get("Glutes", 0), bars)
    check("why, in words: glutes come first, and a set counts when it's hard", "Glutes come first on" in card and "about 2 good reps left" in card)
    check("worded as information, never a recommendation", "not medical advice" in card and "recommend" not in card.lower())
    check("the sets' fold: helpers count half", "counts half" in card)
    targets(p, "#profCard button", "Your plan")
    contrast(p, "#profCard *", "Your plan, light")
    no_sideways(p, "Your plan")
    p.click("#pfGpAgain"); p.wait_for_timeout(150)
    check("Change answers goes back with the answers kept", text(p, "#profTitle") == "Let’s build your plan"
          and p.get_attribute('[data-pfgfocus="lower"]', "aria-pressed") == "true")
    p.click("#pfPlanNext"); p.wait_for_timeout(150)
    check("and through cardio again, kept too", p.get_attribute('[data-pfclike="Bike"]', "aria-pressed") == "true")
    p.click("#pfCardioNext"); p.wait_for_timeout(200)

    # ---- Use this plan, then Your starting point (b120) ----
    check("Use this plan says there's a step after it", "next" in text(p, "#pfPlanUse").lower(), text(p, "#pfPlanUse"))
    p.click("#pfPlanUse"); p.wait_for_timeout(400)
    check("Your starting point: the last step, 8 of 8", text(p, "#profTitle") == "Your starting point" and "8 OF 8" in text(p, "#profCard .ag-k").upper(),
          (text(p, "#profTitle"), text(p, "#profCard .ag-k")))
    check("nothing is saved yet", not (saved(p).get("profile") or {}).get("setup"))
    card = text(p, "#profCard")
    check("Your starting point: when a photo is best, and how", "Best in the morning, before you eat" in card and "Same spot, light and clothes" in card, card[:600])
    check("Your starting point: only you see it, on this phone, and not in a backup", "Only you see it. Photos stay on this phone and aren’t in your backup" in card)
    check("Your starting point: the weight from About you is shown, not asked again", "206 lb, from About you." in card and not shown(p, "#pfSWt"), card[:300])
    check("the web has no reminder question (iPhone app only)", not shown(p, "[data-pfrem]"))
    targets(p, "#profCard button", "Your starting point")
    fields16(p, "#profCard", "Your starting point")
    contrast(p, "#profCard *", "Your starting point, light")
    no_sideways(p, "Your starting point")
    p.click("#pfBack"); p.wait_for_timeout(200)
    check("Back from it goes to Your plan", text(p, "#profTitle") == "Lower body & glutes, 4 days", text(p, "#profTitle"))
    p.click("#pfPlanUse"); p.wait_for_timeout(300)
    p.set_input_files("#pfSLib", PHOTO); p.wait_for_timeout(900)
    check("the photo picked shows, with Change photo and Take it off", shown(p, "#profCard img.pg-photo") and shown(p, "#pfSSwap") and shown(p, "#pfSDrop"))
    targets(p, "#profCard button", "Your starting point with a photo")
    p.click("#pfStartSave"); p.wait_for_timeout(900)
    s = saved(p)
    sp = s["days"][T].get("prog") or {}
    check("Save and start: today's check-in, with the photo, kept beside the log", bool(sp.get("photo")) and s["days"][T].get("bw") == 206
          and "data:" not in json.dumps(s), sp)
    check("the photo is really kept on the phone", p.evaluate("""id => new Promise(ok => { const r = indexedDB.open('mntl-dt-photos', 1);
      r.onsuccess = () => { const g = r.result.transaction('photos').objectStore('photos').get(id); g.onsuccess = () => ok(!!g.result); g.onerror = () => ok(false); };
      r.onerror = () => ok(false); })""", sp.get("photo") or ""))
    pr = s.get("profile") or {}
    check("saved: Beginner, the day and its activity level", pr.get("mode") == "beginner" and pr.get("day") == "sit" and pr.get("act") == "1.55", pr)
    check("saved: the target from today, protein at least", (s.get("goal") or {}).get("cal") == {"dir": "-", "v": need}
          and (s.get("goal") or {}).get("pro") == {"dir": "+", "v": PRO_PLAN} and (s["days"][T].get("goal") or {}).get("cal", {}).get("v") == need, s.get("goal"))
    check("saved: gym days a week", s.get("gymGoal") == 4, s.get("gymGoal"))
    check("saved: the cardio goal in calories, and what they like", s.get("cardioGoal") == {"kind": "cal", "period": "week", "v": 930}
          and (s.get("cardioPlan") or {}).get("likes") == ["Bike", "Stairs"] and (s.get("cardioPlan") or {}).get("when") == "after"
          and "Bike" in (s.get("cardioTypes") or []), (s.get("cardioGoal"), s.get("cardioPlan")))
    plan = s.get("bwPlan") or {}
    by = (TODAY + datetime.timedelta(days=21)).isoformat()
    check("saved: a plan kept as Plan it keeps one (b111)", plan.get("from") == T and plan.get("by") == by and plan.get("start") == 206
          and plan.get("goal") == 200 and plan.get("cal") == need and s.get("bwGoal") == 200, plan)
    check("saved: today's weigh-in", s["days"][T].get("bw") == 206)
    check("saved, and it says so, with Undo", not shown(p, "#profGate") and bar(p) == "You’re all set · everything’s in", bar(p))
    days = (s.get("routine") or {}).get("days") or []
    ids = [d["id"] for d in days]
    check("the plan's workouts are the splits now", [d["name"].split(" · ")[0] for d in days] == ["Lower A", "Upper", "Lower B", "Full"], [d["name"] for d in days])
    check("each with its movements on its list", all(len((s.get("moves") or {}).get(i) or []) >= 3 for i in ids) and "Hip Thrust" in s["moves"][ids[0]])
    wk = s.get("week") or []
    check("the week's plan: each workout on its day, the rest rest days", sorted(x for x in wk if x != "~rest") == sorted(ids) and wk.count("~rest") == 3, wk)
    gp = s.get("gymPlan") or {}
    check("the sets and reps are kept for the Gym tab", gp.get("at") == T and set((gp.get("days") or {}).keys()) == set(ids)
          and all("sets" in x and "reps" in x and "rest" in x for x in gp["days"][ids[0]]), gp)
    check("the old splits keep their names for anything logged (rule 7)", (s.get("retired") or {}).get("back") == "Back / Bi / Rear Delt", s.get("retired"))

    # ---- the plan on the Gym tab ----
    p.click('[data-tab="gym"]'); p.wait_for_timeout(400)
    line = text(p, "#gpLine")
    check("Gym: the plan's line under the week", "Your plan · Lower body & glutes, 4 days" in line and "Week 1" in line, line)
    dow = (TODAY.weekday() + 1) % 7
    on = wk[dow] if len(wk) == 7 else None
    if on and on != "~rest":
        first = gp["days"][on][0]
        check("Gym: today's workout with its sets and reps", first["m"] in line and ("%d × %s" % (first["sets"], first["reps"])) in line, line)
    else:
        check("Gym: today is a rest day, and it says so", "rest day" in line.lower(), line)
    p.click("#gpI"); p.wait_for_timeout(200)
    check("Gym: the plan's i explains it, and keeps its place", "Missed a day?" in text(p, "#gpLine")
          and p.evaluate("() => document.activeElement && document.activeElement.id") == "gpI")
    targets(p, "#gpLine button", "Gym: the plan's line")
    contrast(p, "#gpLine *", "Gym: the plan's line, light")
    p.click('[data-tab="macros"]'); p.wait_for_timeout(300)

    # ---- Macros: today's target in words ----
    if not shown(p, "#begTarget"):
        p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    t = text(p, "#begTarget")
    check("Macros: today's target in words", ("Up to %s kcal and at least %d g of protein a day." % (format(need, ","), PRO_PLAN)) in t, t)
    check("Macros: it names the plan", "Your plan: 200 lb by" in t, t)
    p.click("#begTgtI"); p.wait_for_timeout(200)
    check("Macros: the i opens how it was worked out", "from your plan to reach 200 lb" in text(p, "#begTarget")
          and p.get_attribute("#begTgtI", "aria-expanded") == "true", text(p, "#begTarget"))
    check("Macros: the i keeps its place", p.evaluate("() => document.activeElement && document.activeElement.id") == "begTgtI")
    targets(p, "#begTarget button", "Macros' target")
    contrast(p, "#begTarget *", "Macros' target, light")

    # ---- Settings, You: switch to Pro, nothing logged changes ----
    days_before = json.dumps(saved(p).get("days"), sort_keys=True)
    p.click("#setBtn"); p.wait_for_timeout(300)
    p.click("#setProfile"); p.wait_for_timeout(300)
    check("Settings, You: the switch, on Beginner", p.get_attribute('[data-pfmode="beginner"]', "aria-pressed") == "true", text(p, "#pfModeK"))
    targets(p, "#profCard [data-pfmode]", "Settings, You: the switch")
    p.click('[data-pfmode="pro"]'); p.wait_for_timeout(100)
    p.click("#pfSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("switched to Pro: kept", (s.get("profile") or {}).get("mode") == "pro")
    check("switched to Pro: nothing logged changed", json.dumps(s.get("days"), sort_keys=True) == days_before)
    if shown(p, "#setSheet"):
        p.keyboard.press("Escape"); p.wait_for_timeout(200)
    p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    check("Pro: no target line", not shown(p, "#begTarget"))
    ctx.close()

    # ---- Skip for now on the first step: in, as Pro ----
    ctx, p = open_phone(b)
    born(p)
    p.click("#pfSkip"); p.wait_for_timeout(300)
    s = saved(p)
    check("Skip for now on the first step: in, set up, no mode (Pro)", not shown(p, "#profGate")
          and (s.get("profile") or {}).get("setup") is True and not (s.get("profile") or {}).get("mode"), s.get("profile"))
    check("Skip: no Beginner target on Macros", not shown(p, "#begTarget"))
    ctx.close()

    # ---- a phone from before b112: Pro, untouched ----
    ctx, p = open_phone(b, stored=fixture(profile={"name": "Tommy", "sex": "m", "dob": "1992-03-14", "setup": True}))
    check("before b112: no setup again, and Pro", not shown(p, "#profGate") and not shown(p, "#begTarget"))
    ctx.close()

    # ---- only the safe paces, for a light woman ----
    ctx, p = open_phone(b)
    born(p)
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p, sex="f", wt="100", ft="5", inch="0")
    p.click("#pfNext"); p.wait_for_timeout(200)
    p.click('[data-pfbwt="lose"]'); p.click('[data-pfbday="sit"]'); p.click('[data-pfbgym="0"]'); p.wait_for_timeout(150)
    check("100 lb, an office day, no gym: neither steady pace is offered, it says why, By a date is",
          not shown(p, '[data-pfbpace="1"]') and not shown(p, '[data-pfbpace="0.5"]') and shown(p, '[data-pfbpace="date"]')
          and "Only the paces that are safe" in text(p, "#profCard"))
    p.click('[data-pfbpace="date"]'); p.fill("#pfBLose", "5"); p.fill("#pfBWeeks", "4"); p.wait_for_timeout(150)
    check("and a date that would go under 1,200 kcal says so", "under 1,200 kcal" in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    p.click('[data-pfbwt="same"]'); p.wait_for_timeout(150)
    check("Stay the same: no pace asked, the numbers at once", not shown(p, "[data-pfbpace]") and "To stay about where you are" in text(p, "#pfBegSay"),
          text(p, "#pfBegSay"))
    p.click('[data-pfbwt="gain"]'); p.wait_for_timeout(150)
    check("Gain: two paces, no date", shown(p, '[data-pfbpace="1"]') and shown(p, '[data-pfbpace="0.5"]') and not shown(p, '[data-pfbpace="date"]'))
    ctx.close()

    # ---- Build my plan from the Gym tab, with Undo; Pro has no line ----
    ctx, p = open_phone(b, stored=fixture(profile={"name": "Sam", "sex": "m", "dob": "1992-03-14", "setup": True, "mode": "beginner"},
                                         moves={"back": ["Deadlift"], "push": [], "legs": []}, week=["~rest", "back", None, None, None, None, None]))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    check("Gym, Beginner without a plan: Build my plan", shown(p, "#gpBuild") and "None yet" in text(p, "#gpLine"))
    p.click("#gpBuild"); p.wait_for_timeout(250)
    check("it opens on Where you train", text(p, "#profTitle") == "Where you train" and "YOUR TRAINING" in text(p, "#profCard").upper()
          and not shown(p, "#pfNoPlan") and text(p, "#pfBack").upper() == "CANCEL")
    p.click("#pfBack"); p.wait_for_timeout(200)
    check("Cancel: closed, nothing changed", not shown(p, "#profGate") and "gymPlan" not in saved(p))
    p.click("#gpBuild"); p.wait_for_timeout(250)
    where(p, "lifted")
    check("then the training questions", text(p, "#profTitle") == "Let’s build your plan")
    check("Build my plan doesn't ask about cardio", not shown(p, "[data-pfccount]"))
    for sel in ['[data-pfgdays="3"]', '[data-pfgtime="45"]', '[data-pfggoal="keep"]', "#pfPlanNext"]:   # no numbers yet, so the count is asked
        p.click(sel); p.wait_for_timeout(60)
    p.click("#pfFoldWhy"); p.wait_for_timeout(80); card = text(p, "#profCard")
    check("Stay fit and healthy, 3 days: named, and about 6 sets a muscle", text(p, "#profTitle") == "Fit and healthy, 3 days" and "about 6 to 8 hard sets" in card, text(p, "#profTitle"))
    check("it says the splits it replaces, and that logged workouts keep their names", "These replace your splits now (Back / Bi / Rear Delt)" in card, card[-600:])
    p.click("#pfPlanUse"); p.wait_for_timeout(500)
    s = saved(p)
    check("used: said, with Undo, and the Gym tab shows it", bar(p) == "Your plan is in · Fit and healthy, 3 days" and "Fit and healthy, 3 days" in text(p, "#gpLine"), bar(p))
    check("used: 3 splits, 3 workout days, gym days 3", len(s["routine"]["days"]) == 3 and len([x for x in s["week"] if x != "~rest"]) == 3 and s.get("gymGoal") == 3)
    p.click("#undoBtn"); p.wait_for_timeout(400)
    s = saved(p)
    check("Undo: the splits, their lists and the week are back, and no plan",
          [d["id"] for d in s["routine"]["days"]] == ["back", "push", "legs"] and s["moves"]["back"] == ["Deadlift"]
          and s.get("week") == ["~rest", "back", None, None, None, None, None] and "gymPlan" not in s and "gymGoal" not in s, s.get("week"))
    check("Undo: the Gym tab is back to Build my plan", shown(p, "#gpBuild"))
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(profile={"name": "Tommy", "sex": "m", "dob": "1992-03-14", "setup": True}))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    check("Pro: no plan line on the Gym tab", not shown(p, "#gpLine"))
    ctx.close()

    # ---- every plan the builder can make keeps its rules ----
    ctx, p = open_phone(b)
    a = SRC.index("  var MUSCLES = [")
    w = SRC.index("  function worksOf(name)")
    w = SRC.index("\n  }\n", w) + 4
    c = SRC.index("  // ----- Beginner's gym plan (b114) -----")
    d = SRC.index("  var GP_TIMES", c)
    d = SRC.index("  // The training answers on screen", d)
    every = p.evaluate("() => { var store = {}, pf = null; " + SRC[a:w] + SRC[c:d] + """
      var bad = [], n = 0;
      ["1","2","3","4","5","6","ns"].forEach(function (days) { ["30","45","60","90","120","ns"].forEach(function (time) {
      ["build","keep","strong","fat"].forEach(function (goal) { ["all","upper","lower"].forEach(function (focus) {
      ["little","keep"].forEach(function (rest) { ["new","lifted"].forEach(function (lifted) {
        if (focus === "all" && rest === "keep") return;
        var a = { days: days, time: time, goal: goal, focus: focus, rest: rest, lifted: lifted }, p = gpBuild(a), id = JSON.stringify(a);
        n++;
        if (!p) { bad.push(id + " no plan"); return; }
        var grow = p.focus === "upper" ? GP_UPPER : p.focus === "lower" ? GP_LOWER : [];
        p.bars.forEach(function (b) {
          var cap = goal === "keep" ? 8 : grow.length && grow.indexOf(b.id) === -1 && b.id !== "abs" && rest === "keep" ? 6 : 22;
          if (b.v > cap + 0.01) bad.push(id + " " + b.name + " " + b.v + " > " + cap);
        });
        p.days.forEach(function (d) {
          if (d.sets > p.budget) bad.push(id + " " + d.n + " " + d.sets + " sets > " + p.budget);
          if (d.s.length < 2) bad.push(id + " " + d.n + " has " + d.s.length + " movement");
          var seen = {};
          d.s.forEach(function (x) {
            if (seen[x.m]) bad.push(id + " " + d.n + " has " + x.m + " twice");
            seen[x.m] = 1;
            if (worksOf(x.m).how !== "list" || !GP_KIND[x.m]) bad.push(id + " " + x.m + " not known");
            if (lifted === "new" && MOVE_INFO[x.m].split("|")[2] === "3") bad.push(id + " " + x.m + " is at the hardest level");
            if (!(x.sets >= 1) || !x.reps || !x.rest) bad.push(id + " " + x.m + " incomplete");
          });
        });
        if (goal !== "keep" && grow.length && (days === "4" || days === "5" || days === "6") && Number(time) >= 60)
          p.bars.forEach(function (b) { if (b.grow && b.id !== "calves" && b.v < 10) bad.push(id + " " + b.name + " grows on only " + b.v); });
        var dows = p.days.map(function (d) { return d.dow; });
        if (dows.length !== (days === "ns" ? 3 : Number(days)) || dows.some(function (x, i) { return dows.indexOf(x) !== i; })) bad.push(id + " days " + dows);
      }); }); }); }); }); });
      return { n: n, bad: bad.slice(0, 12), count: bad.length };
    }""")
    check("every plan the builder can make (%d) keeps its rules" % every["n"], every["n"] >= 1680 and not every["count"], every)
    ctx.close()

    # ---- Swap and the movement list (b115) ----
    plan = {"at": T, "ans": {"goal": "build"}, "title": "Lower body & glutes, 4 days", "isNew": False,
            "days": {"legs": [{"m": "Hip Thrust", "sets": 4, "reps": "8–12", "rest": "2 min"},
                              {"m": "Leg Press", "sets": 3, "reps": "8–12", "rest": "2 min"}]}}
    sam = dict(profile={"name": "Sam", "sex": "f", "dob": "1992-03-14", "setup": True, "mode": "beginner"},
               moves={"back": [], "push": [], "legs": ["Hip Thrust", "Leg Press"]}, week=["legs"] * 7, gymPlan=plan)
    ctx, p = open_phone(b, stored=fixture(**sam))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    check("Gym: a Swap on each of the day's planned movements", p.evaluate("() => document.querySelectorAll('#gpLine [data-gpswap]').length") == 2)
    targets(p, "#gpLine button", "Gym: the plan's line with Swap")
    p.click('[data-gpswap="Hip Thrust"]'); p.wait_for_timeout(300)
    sheet = text(p, "#swapSheet")
    opts = p.evaluate("() => [...document.querySelectorAll('#swapSheet [data-swapto]')].map(b => [b.dataset.swapto, b.innerText])")
    check("Swap: named, and no question about why", "SWAP HIP THRUST" in sheet.upper() and "doesn’t feel right" in sheet and "Why" not in sheet, sheet[:200])
    check("Swap: the same result first, then close, and never itself or Leg Press (already in the workout)",
          opts and "Same result" in opts[0][1] and any("Close" in o[1] for o in opts) and all(o[0] not in ("Hip Thrust", "Leg Press") for o in opts)
          and len(opts) <= 7, [o[0] for o in opts])
    check("Swap: each says what it needs and keeps the 4 sets", all("4 ×" in o[1] for o in opts) and "Glute Bridge" in [o[0] for o in opts]
          and "nothing, just the floor" in dict(opts)["Glute Bridge"], opts[:2])
    check("Swap: a floor option gets more reps, not fewer sets", "4 × 12–20" in dict(opts)["Glute Bridge"], dict(opts).get("Glute Bridge"))
    check("Swap: the one quiet pain line", "pain that’s sharp or still there the next day is worth a doctor or physio" in sheet)
    check("Swap: Just today, chosen to start", p.get_attribute('[data-swapwhen="today"]', "aria-pressed") == "true")
    targets(p, "#swapSheet button", "Swap")
    contrast(p, "#swapSheet *", "Swap, light")
    p.click('[data-swapto="Glute Bridge"]'); p.wait_for_timeout(400)
    s = saved(p)
    check("Just today: said, with Undo", bar(p) == "Today: Glute Bridge for Hip Thrust", bar(p))
    check("Just today: the day's, not the list's or the plan's", (s["days"][T].get("swaps") or {}) == {"Hip Thrust": "Glute Bridge"}
          and s["moves"]["legs"] == ["Hip Thrust", "Leg Press"] and s["gymPlan"]["days"]["legs"][0]["m"] == "Hip Thrust", s["days"][T].get("swaps"))
    line = text(p, "#gpLine")
    check("Just today: the plan's list shows it in Hip Thrust's place", "Glute Bridge" in line and "instead of Hip Thrust" in line and "4 × 12–20" in line, line)
    p.click('[data-gymway="move"]'); p.wait_for_timeout(200)
    check("Just today: Add movement offers the swapped one", "Glute Bridge" in p.evaluate("() => [...document.querySelectorAll('#mSel option')].map(o => o.value)"))
    p.click("#undoBtn"); p.wait_for_timeout(300)
    check("Undo: the day as it was", not saved(p)["days"][T].get("swaps") and "instead of" not in text(p, "#gpLine"))
    p.click('[data-gpswap="Hip Thrust"]'); p.wait_for_timeout(300)
    p.click('[data-swapwhen="always"]'); p.click('[data-swapto="Dumbbell Hip Thrust"]'); p.wait_for_timeout(400)
    s = saved(p)
    check("From now on: said, the split's list and the plan changed in place", bar(p) == "From now on: Dumbbell Hip Thrust for Hip Thrust"
          and s["moves"]["legs"] == ["Dumbbell Hip Thrust", "Leg Press"] and s["gymPlan"]["days"]["legs"][0] == {"m": "Dumbbell Hip Thrust", "sets": 4, "reps": "8–12", "rest": "2 min"},
          (bar(p), s["moves"]["legs"], s["gymPlan"]["days"]["legs"][0]))
    p.click("#undoBtn"); p.wait_for_timeout(300)
    s = saved(p)
    check("Undo: the list and the plan as they were", s["moves"]["legs"] == ["Hip Thrust", "Leg Press"] and s["gymPlan"]["days"]["legs"][0]["m"] == "Hip Thrust")

    # Add movement, by what it works; a card with nothing logged offers Swap
    if not shown(p, "[data-mvgroup]"):
        p.click('[data-gymway="move"]'); p.wait_for_timeout(200)
    p.click('[data-mvgroup="glutes"]'); p.wait_for_timeout(300)
    found = p.evaluate("() => [...document.querySelectorAll('[data-mvadd]')].map(b => b.dataset.mvadd)")
    check("Add movement: find by what it works, glute movements first, easiest first", len(found) >= 8 and found[0] == "Hip Thrust Machine"
          and found.index("Glute Bridge") < found.index("Back Squat"), found[:6])
    targets(p, ".mv-find button", "Add movement: find by what it works")
    contrast(p, ".mv-find *", "Add movement: find, light")
    p.click('[data-mvadd="Cable Kickback"]'); p.wait_for_timeout(400)
    s = saved(p)
    check("Add movement: added, and said", any(l["movement"] == "Cable Kickback" for l in s["days"][T]["lifts"])
          and "Cable Kickback" in s["moves"]["legs"] and bar(p) == "Added Cable Kickback to today", bar(p))
    li = p.evaluate("() => [...document.querySelectorAll('article.lift')].findIndex(a => a.innerText.includes('Cable Kickback'))")
    check("a card with nothing logged: Swap", shown(p, '[data-swaplift="%d"]' % li))
    p.click('[data-swaplift="%d"]' % li); p.wait_for_timeout(300)
    p.click('[data-swapto="Glute Kickback Machine"]'); p.wait_for_timeout(400)
    s = saved(p)
    check("Swap from the card: the card takes the new name", any(l["movement"] == "Glute Kickback Machine" for l in s["days"][T]["lifts"])
          and not any(l["movement"] == "Cable Kickback" for l in s["days"][T]["lifts"]))
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**sam), scheme="dark")
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    p.click('[data-gpswap="Leg Press"]'); p.wait_for_timeout(300)
    contrast(p, "#swapSheet *", "Swap, dark")
    p.click("#swapKeep"); p.wait_for_timeout(200)
    check("Keep: closed, nothing changed", not shown(p, "#swapSheet") and not saved(p)["days"][T].get("swaps"))
    p.click('[data-gymway="move"]'); p.wait_for_timeout(200)
    p.click('[data-mvgroup="chest"]'); p.wait_for_timeout(200)
    contrast(p, ".mv-find *", "Add movement: find, dark")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**sam), size=SMALL)
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    no_sideways(p, "Gym with Swap at 320px")
    targets(p, "#gpLine button", "the plan's line at 320px")
    p.click('[data-gpswap="Hip Thrust"]'); p.wait_for_timeout(300)
    targets(p, "#swapSheet button", "Swap at 320px")
    no_sideways(p, "Swap at 320px")
    ctx.close()
    pro = dict(sam); pro["profile"] = {"name": "Tommy", "sex": "m", "dob": "1992-03-14", "setup": True}
    pro["days"] = {T: {"lifts": [{"id": "l1", "cat": "legs", "movement": "Hip Thrust", "sets": []}], "updated": 1, "goal": G}}
    ctx, p = open_phone(b, stored=fixture(**pro))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    p.click('[data-gymway="move"]'); p.wait_for_timeout(200)
    check("Pro: no Swap and no find by what it works", not shown(p, "[data-swaplift]") and not shown(p, "[data-mvgroup]"))
    ctx.close()

    # ---- the Beginner card (b116) ----
    W7 = (TODAY - datetime.timedelta(days=7)).isoformat()
    cardplan = dict(plan); cardplan["isNew"] = True; cardplan["at"] = T
    new = dict(sam); new["gymPlan"] = cardplan
    new["days"] = {T: {"lifts": [{"id": "h1", "cat": "legs", "movement": "Hip Thrust", "sets": []},
                                 {"id": "p1", "cat": "legs", "movement": "Plank", "sets": []}], "updated": 1, "goal": G}}
    ctx, p = open_phone(b, stored=fixture(**new))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    c0 = text(p, 'article.lift[data-li="0"]')
    check("card: the planned sets × reps and rest (learning weeks: 2 sets)", "2 sets × 8–12 reps" in c0 and "rest 2 min" in c0, c0[:200])
    check("card: a first-weight tip, and no second first-time line", "First time? Pick a weight you could lift about 15 times, and stop at 12" in c0
          and "First time logging this one" not in c0, c0[:300])
    check("card: How to do it open in the learning weeks, with where to feel it and the staff",
          p.get_attribute('[data-bchow="0"]', "aria-expanded") == "true" and "Where you should feel it:" in c0 and "Ask the staff" in c0)
    check("card: Swap beside it, not in the foot", shown(p, 'article.lift[data-li="0"] .bc-btns [data-swaplift="0"]')
          and not shown(p, 'article.lift[data-li="0"] .lift-foot [data-swaplift]'))
    rows = p.evaluate("() => document.querySelectorAll('article.lift[data-li=\"0\"] .trow.is-plan').length")
    check("card: a row for each planned set", rows == 2, rows)
    check("card: the technique box out of the way", not p.evaluate("() => { const t = document.querySelector('article.lift[data-li=\"0\"] .trow .tech'); return t && getComputedStyle(t).visibility === 'visible'; }"))
    c1 = text(p, 'article.lift[data-li="1"]')
    check("card: a hold is timed, and says so", "30–45 sec" in c1 and "Hold it as long as you can keep good form" in c1
          and p.get_attribute('article.lift[data-li="1"] .trow.is-plan .tr', "placeholder") == "sec", c1[:200])
    p.click('[data-bcnums="0"]'); p.wait_for_timeout(250)
    c0 = text(p, 'article.lift[data-li="0"]')
    check("card: its i says what the numbers mean", "What the numbers mean" in c0 and "do it 8 to 12 times" in c0 and "learning weeks" in c0
          and "rest timer starts on its own" in c0, c0[:400])
    p.click('[data-bchow="0"]'); p.wait_for_timeout(250)
    check("card: How to do it closes", p.get_attribute('[data-bchow="0"]', "aria-expanded") == "false" and "Where you should feel it" not in text(p, 'article.lift[data-li="0"]'))
    targets(p, "article.lift button", "the Beginner card")
    contrast(p, "article.lift *", "the Beginner card, light")
    p.fill('article.lift[data-li="0"] .trow.is-plan .tw', "95"); p.fill('article.lift[data-li="0"] .trow.is-plan .tr', "12")
    p.click('article.lift[data-li="0"] .trow.is-plan .tlog'); p.wait_for_timeout(400)
    check("a Beginner's rest timer starts on its own when a set is ticked", saved(p).get("restAuto") is None
          and p.evaluate("() => document.getElementById('restbar').classList.contains('is-running')"))
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**new), scheme="dark")
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    p.click('[data-bcnums="0"]'); p.wait_for_timeout(250)
    contrast(p, "article.lift *", "the Beginner card, dark")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**new), size=SMALL)
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    no_sideways(p, "the Beginner card at 320px")
    targets(p, "article.lift button", "the Beginner card at 320px")
    ctx.close()
    up = dict(sam)
    up["days"] = {W7: {"lifts": [{"id": "h0", "cat": "legs", "movement": "Hip Thrust", "sets": [{"w": 95, "r": 12}] * 4}], "updated": 1, "goal": G},
                  T: {"lifts": [{"id": "h1", "cat": "legs", "movement": "Hip Thrust", "sets": []},
                                {"id": "l1", "cat": "legs", "movement": "Leg Press", "sets": []}], "updated": 1, "goal": G}}
    up["days"][W7]["lifts"][0]["sets"] = [{"w": 95, "r": 12}, {"w": 95, "r": 12}, {"w": 95, "r": 11}, {"w": 95, "r": 12}]
    ctx, p = open_phone(b, stored=fixture(**up))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    check("go up: not while a set fell short of 12", "go up to" not in text(p, 'article.lift[data-li="0"]'))
    ctx.close()
    up["days"][W7]["lifts"][0]["sets"] = [{"w": 95, "r": 12}] * 4
    ctx, p = open_phone(b, stored=fixture(**up))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    c0 = text(p, 'article.lift[data-li="0"]')
    ph = p.evaluate("() => [...document.querySelectorAll('article.lift[data-li=\"0\"] .trow.is-plan .tw')].map(i => i.placeholder)")
    check("go up: every set reached 12, so 10 lb more on a barbell hip thrust, rows filled in",
          "Last time all 4 sets reached 12 at 95 lb" in c0 and "go up to 105 lb" in c0 and ph == ["105"] * 4, (c0[:300], ph))
    check("go up: last time's box stays", "Set 4 · 95×12" in c0)
    c1 = text(p, 'article.lift[data-li="1"]')
    check("a movement added by hand gets 3 sets of the list's reps", "3 sets × 8–12 reps" in c1, c1[:120])
    ctx.close()
    pro2 = dict(up); pro2["profile"] = {"name": "Tommy", "sex": "m", "dob": "1992-03-14", "setup": True}
    ctx, p = open_phone(b, stored=fixture(**pro2))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    c0 = text(p, 'article.lift[data-li="0"]')
    check("Pro: the card as it was, the technique box shown, no rest timer on its own",
          "go up to" not in c0 and "How to do it" not in c0 and not shown(p, "[data-bcnums]")
          and p.evaluate("() => getComputedStyle(document.querySelector('.trow.is-plan .tech')).visibility") == "visible", c0[:200])
    ctx.close()

    # ---- Your cardio on the Cardio tab (b117) ----
    cdo = dict(sam); cdo["cardioGoal"] = {"kind": "cal", "period": "week", "v": 930}
    cdo["cardioPlan"] = {"count": "cal", "likes": ["Bike", "Walking"], "when": "after", "at": T}
    cdo["days"] = {T: {"lifts": [], "updated": 1, "goal": G, "bw": 206}}
    ctx, p = open_phone(b, stored=fixture(**cdo))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    ln = text(p, "#bcLine").replace("TODAY · ABOUT", "Today · about").replace("KCAL", "kcal")
    check("Cardio: Your cardio in words, and today's planned share in minutes of each kind", "Your cardio · 930 kcal a week" in ln
          and "about 140 kcal" in ln and "Bike" in ln and "Walking" in ln and "about 15 min" in ln and "about 37 min" in ln, ln)   # rounded up from b126: 7 of 130 fall short of 930
    targets(p, "#bcLine button", "Your cardio")
    contrast(p, "#bcLine *", "Your cardio, light")
    p.click("#bcI"); p.wait_for_timeout(150)
    check("its i: guidelines and the talk test, as information", "150 minutes a week" in text(p, "#bcLine") and "talk, but not sing" in text(p, "#bcLine")
          and "recommend" not in text(p, "#bcLine").lower())
    p.click('[data-bcgo="Bike"]'); p.wait_for_timeout(300)
    s = saved(p)
    check("Start: the clock runs for Bike, and says so", s["days"][T].get("cardioType") == "Bike" and s["days"][T].get("cardioStart")
          and "Started Bike" in bar(p), bar(p))
    check("running: no Start on the line", not shown(p, "[data-bcgo]"))
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**cdo), scheme="dark")
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    p.click("#bcI"); p.wait_for_timeout(150)
    contrast(p, "#bcLine *", "Your cardio, dark")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**cdo), size=SMALL)
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    no_sideways(p, "Your cardio at 320px")
    targets(p, "#bcLine button", "Your cardio at 320px")
    ctx.close()
    rest = dict(cdo); rest["week"] = ["~rest"] * 7
    ctx, p = open_phone(b, stored=fixture(**rest))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("no workouts planned: cardio can go on any day", shown(p, "[data-bcgo]"))
    ctx.close()
    steps = dict(cdo); steps["cardioGoal"] = {"kind": "steps", "period": "day", "v": 8000}; steps["cardioPlan"] = {"count": "steps", "likes": [], "when": "", "at": T}
    ctx, p = open_phone(b, stored=fixture(**steps))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("steps: the goal in words, no sessions", "8,000 steps a day" in text(p, "#bcLine") and not shown(p, "[data-bcgo]"))
    ctx.close()
    procd = dict(cdo); procd["profile"] = {"name": "Tommy", "sex": "m", "dob": "1992-03-14", "setup": True}
    ctx, p = open_phone(b, stored=fixture(**procd))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("Pro: no Your cardio line", not shown(p, "#bcLine"))
    ctx.close()

    # ---- the goal follows what they do (b118) ----
    WS = TODAY - datetime.timedelta(days=(TODAY.weekday() + 1) % 7)       # weeks start on Sunday
    L1 = [(WS - datetime.timedelta(days=7 - i)).isoformat() for i in range(7)]
    L2 = [(WS - datetime.timedelta(days=14 - i)).isoformat() for i in range(7)]
    AT = (WS - datetime.timedelta(days=21)).isoformat()
    def cdays(spec):
        d = {L2[0]: {"lifts": [], "updated": 1, "goal": G, "bw": 206}}
        for k, mins in spec:
            d.setdefault(k, {"lifts": [], "updated": 1, "goal": G})["cardio"] = [{"id": "c" + k, "type": "Walking", "min": mins, "t": 1}]
        return d
    loser = {"name": "Dan", "sex": "m", "dob": "1990-01-01", "setup": True, "mode": "beginner", "aim": -500}
    up = dict(profile=loser, cardioGoal={"kind": "min", "period": "week", "v": 150}, week=["~rest"] * 7,
              cardioPlan={"count": "min", "likes": ["Walking"], "when": "both", "at": AT}, days=cdays([(L1[1], 90), (L1[3], 70)]))
    ctx, p = open_phone(b, stored=fixture(**up))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    s = saved(p)
    check("a week reached while losing: the goal goes up 20, and says so", (s.get("cardioGoal") or {}).get("v") == 170
          and "You reached 150 min last week" in text(p, "#bcUp") and "now 170 min a week" in text(p, "#bcUp"), text(p, "#bcLine"))
    check("Your cardio says how it builds", "Goes up 20 min after each week you reach it, to 250 min" in text(p, "#bcLine"))
    targets(p, "#bcLine button", "Your cardio, gone up")
    contrast(p, "#bcLine *", "Your cardio, gone up, light")
    p.reload(); p.wait_for_timeout(600); p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("once a week: opening it again doesn't raise it twice", (saved(p).get("cardioGoal") or {}).get("v") == 170 and shown(p, "#bcUp"))
    p.click("#bcKeep"); p.wait_for_timeout(300)
    s = saved(p)
    check("Keep: back to 150, and it stops going up by itself", (s.get("cardioGoal") or {}).get("v") == 150 and (s.get("cardioPlan") or {}).get("noUp")
          and "Kept 150 min a week" in bar(p) and not shown(p, "#bcUp"), bar(p))
    p.click("#undoBtn"); p.wait_for_timeout(300)
    check("Undo: 170 again", (saved(p).get("cardioGoal") or {}).get("v") == 170 and shown(p, "#bcUp"))
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**up), scheme="dark")
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    contrast(p, "#bcLine *", "Your cardio, gone up, dark")
    ctx.close()

    short = dict(up); short["days"] = cdays([(L1[2], 60), (L2[3], 80)])
    ctx, p = open_phone(b, stored=fixture(**short))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    off = text(p, "#bcOffer")
    check("two short weeks: start from what they did (70), losing with both food choices", "about 70 min a week" in off
          and "Start from 70 min, eat a little less" in off and "1,930 kcal a day instead of 2,000" in off and "go a little slower" in off
          and "Keep 150 min" in off and (saved(p).get("cardioGoal") or {}).get("v") == 150, off)
    targets(p, "#bcLine button", "Your cardio, the offer")
    contrast(p, "#bcLine *", "Your cardio, the offer, light")
    p.click('[data-bcfrom="less"]'); p.wait_for_timeout(300)
    s = saved(p)
    check("eat a little less: 70 min a week, the food 70 less from today, kept to give back",
          (s.get("cardioGoal") or {}).get("v") == 70 and s["goal"]["cal"]["v"] == 1930 and s["days"][T]["goal"]["cal"]["v"] == 1930
          and (s.get("cardioPlan") or {}).get("less") == 70 and (s.get("cardioPlan") or {}).get("home") == 150
          and "Your cardio: 70 min a week" in bar(p) and "food 1,930" in bar(p), (s.get("cardioGoal"), s["goal"], s.get("cardioPlan"), bar(p)))
    p.click("#undoBtn"); p.wait_for_timeout(300)
    s = saved(p)
    check("Undo: the goal, the food and the offer come back", (s.get("cardioGoal") or {}).get("v") == 150 and s["goal"]["cal"]["v"] == 2000 and shown(p, "#bcOffer"))
    p.click('[data-bcfrom="keep"]'); p.wait_for_timeout(300)
    s = saved(p)
    check("Keep 150: not asked again for 4 weeks", (s.get("cardioGoal") or {}).get("v") == 150 and (s.get("cardioPlan") or {}).get("quiet")
          and "not asked again for 4 weeks" in bar(p) and not shown(p, "#bcOffer"), bar(p))
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**short), scheme="dark")
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    contrast(p, "#bcLine *", "Your cardio, the offer, dark")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(**short), size=SMALL)
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    no_sideways(p, "Your cardio's offer at 320px")
    ctx.close()

    back = dict(up); back["cardioGoal"] = {"kind": "min", "period": "week", "v": 70}
    back["cardioPlan"] = {"count": "min", "likes": ["Walking"], "when": "both", "at": AT, "since": L1[0], "less": 70, "home": 150}
    back["goal"] = {"cal": {"dir": "-", "v": 1930}, "pro": {"dir": "+", "v": 150}}
    back["days"] = cdays([(L1[1], 80)])
    ctx, p = open_phone(b, stored=fixture(**back))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    s = saved(p)
    check("building back: 70 reached, 90 now, and 20 of the food comes back", (s.get("cardioGoal") or {}).get("v") == 90
          and s["goal"]["cal"]["v"] == 1950 and (s.get("cardioPlan") or {}).get("less") == 50
          and "your food goes up 20 kcal a day" in text(p, "#bcUp"), (s.get("cardioGoal"), s["goal"], s.get("cardioPlan")))
    ctx.close()

    stp = dict(up); stp["cardioGoal"] = {"kind": "steps", "period": "day", "v": 8000}
    stp["cardioPlan"] = {"count": "steps", "likes": [], "when": "", "at": AT}
    sd = {L2[0]: {"lifts": [], "updated": 1, "goal": G, "bw": 206}}
    for i in range(5):
        sd.setdefault(L1[i], {"lifts": [], "updated": 1, "goal": G})["steps"] = 4000
        sd.setdefault(L2[i + 1], {"lifts": [], "updated": 1, "goal": G})["steps"] = 4500
    stp["days"] = sd
    ctx, p = open_phone(b, stored=fixture(**stp))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    off = text(p, "#bcOffer")
    check("steps, two short weeks: start from 4,000, no food choice", "Start from 4,000" in off and "eat a little less" not in off, off)
    p.click('[data-bcfrom="go"]'); p.wait_for_timeout(300)
    check("started from 4,000 steps a day", (saved(p).get("cardioGoal") or {}).get("v") == 4000 and "4,000 steps a day" in bar(p), bar(p))
    ctx.close()
    stp2 = dict(stp); sd2 = {L2[0]: {"lifts": [], "updated": 1, "goal": G, "bw": 206}}
    for i in range(5): sd2.setdefault(L1[i], {"lifts": [], "updated": 1, "goal": G})["steps"] = 9000
    stp2["days"] = sd2
    ctx, p = open_phone(b, stored=fixture(**stp2))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("steps reached: 8,500 a day", (saved(p).get("cardioGoal") or {}).get("v") == 8500 and "now 8,500 steps a day" in text(p, "#bcUp"))
    ctx.close()

    keepm = dict(up); keepm["profile"] = dict(loser, aim=0)
    ctx, p = open_phone(b, stored=fixture(**keepm))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("not losing: 150 reached stays 150", (saved(p).get("cardioGoal") or {}).get("v") == 150 and not shown(p, "#bcUp"))
    ctx.close()
    hand = dict(up); hand["cardioGoal"] = {"kind": "sessions", "period": "week", "v": 3}
    ctx, p = open_phone(b, stored=fixture(**hand))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("a goal changed by hand is left alone", (saved(p).get("cardioGoal") or {}).get("v") == 3 and not shown(p, "#bcUp"))
    ctx.close()
    prou = dict(up); prou["profile"] = dict(loser, mode="pro")
    ctx, p = open_phone(b, stored=fixture(**prou))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("Pro: the goal isn't moved", (saved(p).get("cardioGoal") or {}).get("v") == 150)
    ctx.close()

    # ---- your day from Apple Health (b119) ----
    HS = {"days": {}, "fail": None, "calls": []}
    LN = {"booked": []}
    PREFS = {}
    def hbridge(plugin, method, opts):
        HS["calls"].append((plugin, method))
        if plugin == "Preferences":
            k = opts.get("key", "")
            if method == "get": return {"value": PREFS.get(k)}
            if method == "set": PREFS[k] = opts.get("value", ""); return {}
            if method == "remove": PREFS.pop(k, None); return {}
            return {"error": "?"}
        if plugin == "LocalNotifications":
            if method == "requestPermissions": return {"display": "granted"}
            if method == "getPending": return {"notifications": [{"id": x["id"]} for x in LN["booked"]]}
            if method == "cancel":
                gone = set(x["id"] for x in opts.get("notifications", []))
                LN["booked"] = [x for x in LN["booked"] if x["id"] not in gone]; return {}
            if method == "schedule": LN["booked"].extend(opts.get("notifications", [])); return {}
            return {}
        if plugin not in ("HealthSteps", "HealthWeight"): return {"error": "no such plugin"}
        if method == "status": return {"available": True, "asked": False}
        if method == "connect": return {"error": HS["fail"]} if HS["fail"] else {"asked": True}
        if method == "days":
            src = HS["days"] if plugin == "HealthSteps" else {}
            return {"days": {k: v for k, v in src.items() if opts["from"] <= k <= opts["to"]}}
        return {"error": "?"}
    HSHELL = """(() => { window.Capacitor = { isNativePlatform: () => true, getPlatform: () => 'ios',
      isPluginAvailable: (n) => ['Preferences', 'HealthSteps', 'HealthWeight', 'LocalNotifications'].includes(n),
      nativePromise: (pl, m, o) => window.__native(pl, m, o || {}).then(r => { if (r && r.error) throw Object.assign(new Error(r.error), { code: r.code }); return r; }) }; })();"""
    def open_shell(b, stored=None, scheme=None):
        ctx = b.new_context(viewport=PHONE, has_touch=True, is_mobile=True, color_scheme=scheme or "light")
        ctx.expose_function("__native", hbridge)
        ctx.add_init_script("delete window.claude;")
        ctx.add_init_script(HSHELL)
        PREFS.clear(); LN["booked"] = []
        if stored is not None: PREFS[KEY] = json.dumps(stored)
        p = ctx.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto(BASE); p.wait_for_timeout(800)
        return ctx, p
    def hsaved(): return json.loads(PREFS.get(KEY) or "{}")
    def ago(n): return (TODAY - datetime.timedelta(days=n)).isoformat()
    def to_numbers(p, sex="f"):
        born(p); p.click("#pfPickBeg"); p.wait_for_timeout(150); about(p, sex=sex)
        p.click("#pfNext"); p.wait_for_timeout(200)
    HS["days"] = {ago(i): 4300 for i in range(1, 25)}
    HS["days"][T] = 900
    ctx, p = open_shell(b)
    if NATIVE_OK(p):
        to_numbers(p, "m")
        check("Health: Count my steps for me, in the iPhone app", "Count my steps for me" in text(p, "#pfHsDay") and shown(p, "#pfHsGo"))
        targets(p, "#pfHsDay button", "Count my steps for me")
        p.click("#pfHsGo"); p.wait_for_timeout(600)
        hd = text(p, "#pfHsDay")
        check("Health: the last 4 weeks, not today, pick Mostly sitting", "about 4,300 steps a day" in hd and "Mostly sitting is picked" in hd
              and p.get_attribute('[data-pfbday="sit"]', "aria-pressed") == "true", hd)
        check("Health: steps and weigh-ins both asked", ("HealthSteps", "connect") in HS["calls"] and ("HealthWeight", "connect") in HS["calls"])
        check("Health: it says so", "4,300 steps a day" in bar(p), bar(p))
        contrast(p, "#profCard *", "Your numbers with Apple Health, light")
        p.click('[data-pfbwt="lose"]'); p.click('[data-pfbpace="1"]'); p.click('[data-pfbgym="0"]'); p.wait_for_timeout(150)
        check("no gym days: Next goes to the cardio questions (b122)", text(p, "#pfCardioGo").lower() == "next: your cardio")
        p.click("#pfCardioGo"); p.wait_for_timeout(300)
        check("no gym days: Your cardio, step 4 of 5", text(p, "#profTitle") == "Your cardio" and "4 OF 5" in text(p, "#profCard .ag-k").upper()
              and shown(p, '[data-pfccount="min"]'), text(p, "#profCard .ag-k"))
        p.click("#pfCardioNext"); p.wait_for_timeout(150)
        check("Next without an answer: says so, and stays", "count your cardio in" in text(p, "#pfErr") and text(p, "#profTitle") == "Your cardio", text(p, "#pfErr"))
        check("no gym days: the health line is here instead", "Check with your doctor before you start" in text(p, "#pfDoc"))
        p.click('[data-pfccount="min"]'); p.click('[data-pfcnow="most"]'); p.click('[data-pfclike="Walking"]'); p.wait_for_timeout(120)
        check("no gym days: no After workouts question, every day is a rest day", not shown(p, "[data-pfcwhen]"))
        targets(p, "#profCard button", "Your cardio, no gym days")
        p.click("#pfCardioNext"); p.wait_for_timeout(300)
        check("then Your starting point, 5 of 5", text(p, "#profTitle") == "Your starting point" and "5 OF 5" in text(p, "#profCard .ag-k").upper(), text(p, "#profCard .ag-k"))
        check("the iPhone app asks about a check-in reminder, Off to start", shown(p, "[data-pfrem]")
              and p.get_attribute('[data-pfrem="off"]', "aria-pressed") == "true")
        check("an app without the photo plugin says photos come later", "Photos come with the next update" in text(p, "#profCard"))
        targets(p, "#profCard button", "Your starting point, iPhone app")
        p.click('[data-pfrem="14"]'); p.wait_for_timeout(100)
        p.click("#pfStartSave"); p.wait_for_timeout(800)
        rp = (hsaved().get("remind") or {}).get("prog") or {}
        cpl = hsaved().get("cardioPlan") or {}
        check("no gym days: the cardio answers are kept", cpl.get("count") == "min" and cpl.get("likes") == ["Walking"] and cpl.get("when") == "rest", cpl)
        check("Every 2 weeks: on, from today, asked of iOS first", rp == {"on": True, "every": 14, "from": T}
              and ("LocalNotifications", "requestPermissions") in HS["calls"], rp)
        due = (TODAY + datetime.timedelta(days=14)).isoformat()
        dn = (datetime.date.fromisoformat(due) - datetime.date(2020, 1, 1)).days
        booked = [x for x in LN["booked"] if x.get("id") == 7250000 + dn]
        check("booked for the morning it's due, two weeks after today's check-in", len(booked) == 1 and booked[0].get("title") == "Time for a check-in"
              and "Two weeks since your last one" in booked[0].get("body", ""), [x.get("id") for x in LN["booked"]])
        check("the weight alone is a starting check-in", (hsaved()["days"][T].get("prog") or {}) != {} and "photo" not in hsaved()["days"][T]["prog"])
        p.click("#setBtn"); p.wait_for_timeout(300)
        check("Settings: the check-in reminder, on every 2 weeks", p.get_attribute('[data-rem-prog="14"]', "aria-pressed") == "true")
        targets(p, "#setRemProg button", "Settings: the check-in reminder")
        p.click('[data-rem-prog="off"]'); p.wait_for_timeout(400)
        check("Settings: turned off, and said", not ((hsaved().get("remind") or {}).get("prog") or {}).get("on") and bar(p) == "Check-in reminder off", bar(p))
        p.keyboard.press("Escape"); p.wait_for_timeout(200)
        pr = hsaved().get("profile") or {}
        check("saved: the day, and that Apple Health said it", pr.get("day") == "sit" and pr.get("dayBy") == "health" and pr.get("daySteps") == 4300
              and pr.get("dayHs") == "sit" and (hsaved().get("healthSteps") or {}).get("on"), pr)
    ctx.close()
    HS["days"] = {ago(i): 14200 for i in range(1, 6)}
    ctx, p = open_shell(b)
    if NATIVE_OK(p):
        to_numbers(p)
        p.click("#pfHsGo"); p.wait_for_timeout(600)
        check("Health: 5 days isn't enough to tell, and nothing is picked", "not enough to tell" in text(p, "#pfHsDay")
              and p.get_attribute('[data-pfbday="work"]', "aria-pressed") == "false", text(p, "#pfHsDay"))
    ctx.close()
    HS["fail"] = "denied"
    ctx, p = open_shell(b)
    if NATIVE_OK(p):
        to_numbers(p)
        p.click("#pfHsGo"); p.wait_for_timeout(600)
        check("Health: can't be reached, says so", "Couldn’t reach Apple Health" in text(p, "#pfHsDay"))
    ctx.close()
    HS["fail"] = None
    ctx, p = open_phone(b)
    born(p); p.click("#pfPickBeg"); p.wait_for_timeout(150); about(p); p.click("#pfNext"); p.wait_for_timeout(200)
    check("the web: no Apple Health in setup", not shown(p, "#pfHsDay"))
    ctx.close()

    # steps lately say another day: Macros offers it
    walker = {"name": "Mo", "sex": "m", "dob": "1990-01-01", "setup": True, "mode": "beginner", "aim": "-500", "act": "1.375",
              "day": "sit", "dayBy": "health", "daySteps": 4300, "dayHs": "sit", "ft": "6", "inch": "0"}
    days = {ago(i): {"lifts": [], "updated": 1, "goal": G, "steps": 11000, "stepsBy": "health"} for i in range(1, 22)}
    days[ago(21)]["bw"] = 206
    sh = dict(profile=walker, days=days, healthSteps={"on": True, "at": 1}, gymGoal=3)
    HS["days"] = {}
    ctx, p = open_shell(b, stored=fixture(**sh))
    if NATIVE_OK(p):
        st = text(p, "#begShift")
        check("steps lately: Macros offers On your feet, with the numbers", "about 11,000 a day" in st and "more like On your feet than Mostly sitting" in st
              and "Make it On your feet" in st and "kcal a day instead of 2,000" in st, st)
        targets(p, "#begShift button", "Macros' day offer")
        contrast(p, "#begTarget *", "Macros' day offer, light")
        p.click('[data-begshift="use"]'); p.wait_for_timeout(300)
        pr = hsaved()["profile"]; g = hsaved()["goal"]["cal"]["v"]
        check("Make it: the day, the activity and the target from today, said with Undo", pr["day"] == "feet" and pr["act"] == "1.725" and g > 2000
              and "Your day: On your feet" in bar(p) and not shown(p, "#begShift"), (pr, g, bar(p)))
        p.click("#undoBtn"); p.wait_for_timeout(300)
        check("Undo: back, and offered again", hsaved()["profile"]["day"] == "sit" and hsaved()["goal"]["cal"]["v"] == 2000 and shown(p, "#begShift"))
        p.click('[data-begshift="keep"]'); p.wait_for_timeout(300)
        check("Keep: not asked again for the same change", hsaved()["profile"]["dayHs"] == "feet" and not shown(p, "#begShift") and "Kept Mostly sitting" in bar(p))
    ctx.close()
    ctx, p = open_shell(b, stored=fixture(**sh), scheme="dark")
    if NATIVE_OK(p): contrast(p, "#begTarget *", "Macros' day offer, dark")
    ctx.close()

    # steps above the usual day count toward a calorie goal
    cs = dict(sh); cs["profile"] = dict(walker, dayHs="feet")
    cs["cardioGoal"] = {"kind": "cal", "period": "week", "v": 930}
    cs["cardioPlan"] = {"count": "cal", "likes": ["Walking"], "when": "both", "at": T, "seen": "x"}
    cs["days"] = {T: {"lifts": [], "updated": 1, "goal": G, "steps": 9300, "stepsBy": "health", "bw": 206}}
    ctx, p = open_shell(b, stored=fixture(**cs))
    if NATIVE_OK(p):
        p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
        have = p.evaluate("() => { const t = document.querySelector('.cardio-page').innerText.match(/(\\d[\\d,]*)\\s*of 930 kcal/); return t ? t[1] : null }")
        check("5,000 steps above a 4,300 day count toward the calorie goal", have is not None and 150 <= int(have.replace(",", "")) <= 260, have)
        p.click("#bcI"); p.wait_for_timeout(150)
        check("Your cardio's i says steps above your usual day count", "Steps above your usual day (about 4,300 a day" in text(p, "#bcLine"))
    ctx.close()
    pro = dict(cs); pro["profile"] = dict(walker, mode="pro")
    ctx, p = open_shell(b, stored=fixture(**pro))
    if NATIVE_OK(p):
        p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
        have = p.evaluate("() => { const t = document.querySelector('.cardio-page').innerText.match(/(\\d[\\d,]*)\\s*of 930 kcal/); return t ? t[1] : null }")
        check("Pro: steps don't count toward a calorie goal", have == "0", have)
    ctx.close()

    # The list, read in the page from the source.
    ctx, p = open_phone(b)
    a = SRC.index("  var MUSCLES = [")
    w = SRC.index("  function worksOf(name)")
    w = SRC.index("\n  }\n", w) + 4
    c = SRC.index("  // ----- Beginner's gym plan (b114) -----")
    dd = SRC.index("  var GP_TIMES", c)
    dd = SRC.index("  // The training answers on screen", dd)
    lst = p.evaluate("() => { var store = {}, pf = null; " + SRC[a:w] + SRC[c:dd] + """
      var bad = [], names = Object.keys(MOVE_INFO);
      names.forEach(function (n) {
        var f = MOVE_INFO[n].split("|"), h = (MOVE_HOW[n] || "").split("|"), mi = moveInfo(n);
        if (f.length < 5 || f.length > 6) bad.push(n + " fields");
        if ("hcilao".indexOf(f[1]) < 0 || f[1].length !== 1) bad.push(n + " kind " + f[1]);
        if (["1", "2", "3"].indexOf(f[2]) < 0) bad.push(n + " level");
        if ("mcbsdkwr".indexOf(f[3]) < 0 || f[3].length !== 1) bad.push(n + " equipment");
        if (!f[4]) bad.push(n + " needs");
        if (h.length !== 3 || h.some(function (x) { return x.trim().length < 8; })) bad.push(n + " how-to");
        if (worksOf(n).how !== "list" || !worksOf(n).p.length) bad.push(n + " muscles");
        var o = swapOptions(n, []);
        if (o.length > 7) bad.push(n + " too many");
        o.forEach(function (x) {
          var xi = moveInfo(x.n);
          if (x.n === n) bad.push(n + " offers itself");
          if (x.same && xi.pat !== mi.pat) bad.push(n + " same but " + x.n);
          if (!x.same && !worksOf(x.n).p.some(function (m) { return worksOf(n).p.indexOf(m) > -1; })) bad.push(n + " close but " + x.n);
          if (xi.kind === "o" && "oa".indexOf(mi.kind) < 0) bad.push(n + " offers the hold " + x.n);
        });
      });
      Object.keys(MOVE_HOW).forEach(function (n) { if (!MOVE_INFO[n]) bad.push(n + " how-to, not on the list"); });
      var planMoves = {};
      Object.keys(GP_T).forEach(function (f) { Object.keys(GP_T[f]).forEach(function (k) { GP_T[f][k].d.forEach(function (d) { d[2].forEach(function (x) { planMoves[x[0]] = 1; }); }); }); });
      Object.keys(planMoves).forEach(function (n) {
        if (!MOVE_INFO[n]) bad.push("plan's " + n + " not on the list");
        else if (swapOptions(n, []).length < 3) bad.push("plan's " + n + " has " + swapOptions(n, []).length + " swaps");
      });
      return { n: names.length, plan: Object.keys(planMoves).length, bad: bad };
    }""")
    check("the movement list: %d movements, each complete, its swaps sound" % lst["n"], lst["n"] >= 145 and not lst["bad"], lst["bad"][:10])
    check("every movement the plans use (%d) is on it, with 3 swaps or more" % lst["plan"], lst["plan"] >= 40 and not lst["bad"])
    ctx.close()

    # ---- the test subjects' finds (b113) ----
    # Priya: kilograms, by a date. Before b113 setup showed pounds with "kg"
    # after them and saved the goal weight 2.2 times too big.
    ctx, p = open_phone(b)
    born(p, y="1998", m="2", dd="22")
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    p.click('[data-pfsex="f"]'); p.click('[data-pfunit="kg"]'); p.wait_for_timeout(100)
    p.fill("#pfWt", "70"); p.fill("#pfCm", "165")
    p.click("#pfNext"); p.wait_for_timeout(200)
    p.click('[data-pfbwt="lose"]'); p.click('[data-pfbday="feet"]'); p.click('[data-pfbgym="2"]')
    p.click('[data-pfbpace="0.5"]'); p.wait_for_timeout(150)
    check("kg, slowly: about 0.25 kg a week, not 0.5", "To lose about 0.25 kg a week." in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    p.click("#pfBegI"); p.wait_for_timeout(100)
    check("kg: the i in kilos, fat and protein", "A kilo of fat is about 7,700 kcal" in text(p, "#pfBegWhy")
          and "1.9 g for every kilo you weigh" in text(p, "#pfBegWhy"), text(p, "#pfBegWhy"))
    p.click('[data-pfbpace="date"]'); p.fill("#pfBLose", "4"); p.fill("#pfBWeeks", "8"); p.wait_for_timeout(150)
    check("kg, by a date: 4 kg in 8 weeks, said in kilos", "To lose 4 kg in 8 weeks, about 0.5 kg a week" in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    p.click("#pfGymNext"); p.wait_for_timeout(200)
    p.click("#pfNoPlan"); p.wait_for_timeout(300)
    check("Skip the plan: cardio is still asked (b126)", text(p, "#profTitle") == "Your cardio", text(p, "#profTitle"))
    p.click("#pfBack"); p.wait_for_timeout(200)
    check("and Back from it to where it was skipped", text(p, "#profTitle") == "Where you train", text(p, "#profTitle"))
    p.click("#pfNoPlan"); p.wait_for_timeout(300)
    p.click('[data-pfccount="none"]'); p.click('[data-pfcnone="slower"]'); p.click("#pfCardioNext"); p.wait_for_timeout(300)
    check("then Your starting point", text(p, "#profTitle") == "Your starting point", text(p, "#profTitle"))
    p.click("#pfStartSave"); p.wait_for_timeout(600)
    sd = saved(p)["days"].get(T) or {}
    check("no photo: the day's check-in has the weight alone, and nothing is nagged", sd.get("prog") and not sd["prog"].get("photo") and sd.get("bw") and "waist" not in sd
          and saved(p).get("photoLater") is True and "remind" not in saved(p), sd)
    check("Skip the plan: saved, no plan, the splits as they were", not shown(p, "#profGate") and "gymPlan" not in saved(p)
          and [d["id"] for d in (saved(p).get("routine") or {}).get("days") or []] == ["back", "push", "legs"])
    s = saved(p)
    goal = round((70 / LB_KG - 4 / LB_KG) * 10) / 10
    check("kg, by a date: the goal weight saved right (66 kg), not 2.2 times over",
          abs((s.get("bwGoal") or 0) - goal) <= 0.15 and abs(((s.get("bwPlan") or {}).get("goal") or 0) - goal) <= 0.15, (s.get("bwGoal"), s.get("bwPlan"), goal))
    if not shown(p, "#begTarget"):
        p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    check("kg: Macros names the plan in kilos", "Your plan: 66 kg by" in text(p, "#begTarget"), text(p, "#begTarget"))
    ctx.close()

    # Ruth: 58, 118 lb, a desk, no gym, 8 lb in 4 weeks. No date for the whole
    # amount is safe within a year: say the most that is, and fill it in.
    ctx, p = open_phone(b)
    born(p, y="1968", m="8", dd="14")
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p, sex="f", wt="118", ft="5", inch="1")
    p.click("#pfNext"); p.wait_for_timeout(200)
    p.click('[data-pfbwt="lose"]'); p.click('[data-pfbday="sit"]'); p.click('[data-pfbgym="0"]')
    p.click('[data-pfbpace="date"]'); p.fill("#pfBLose", "8"); p.fill("#pfBWeeks", "4"); p.wait_for_timeout(150)
    say = text(p, "#pfBegSay")
    check("too little room: the most that's safe, with a button, and why", shown(p, "[data-pfbsafelose]")
          and "The most that’s safe in 4 weeks." in say and "Gym days or a more active day raise what you burn." in say, say)
    check("and what 2 gym days a week would make room for, with a button (b122)", "With 2 gym days a week" in say and "lb a week" in say
          and shown(p, '#pfBegSay [data-pfbgym="2"]'), say)
    targets(p, "#pfBegSay button", "Train 2 days a week")
    targets(p, "#pfBegSay button", "the most that's safe")
    most = p.get_attribute("[data-pfbsafelose]", "data-pfbsafelose")
    p.click("[data-pfbsafelose]"); p.wait_for_timeout(150)
    check("tapping it fills in that amount, and it's safe", p.input_value("#pfBLose") == most and "About 1,200 kcal a day" in text(p, "#pfBegSay"),
          (most, text(p, "#pfBegSay")))
    p.click("#pfCardioGo"); p.wait_for_timeout(300)
    p.click('[data-pfccount="none"]'); p.wait_for_timeout(150)
    if shown(p, "[data-pfcnone]"): p.click('[data-pfcnone="slower"]'); p.wait_for_timeout(100)
    p.click("#pfCardioNext"); p.wait_for_timeout(300)
    p.click("#pfStartSave"); p.wait_for_timeout(600)
    check("and it saves", not shown(p, "#profGate") and (saved(p).get("goal") or {}).get("cal", {}).get("v") == 1200)
    ctx.close()
    # Ruth again: Train 2 days a week answers the gym question, and the date is checked again.
    ctx, p = open_phone(b)
    born(p, y="1968", m="8", dd="14")
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p, sex="f", wt="118", ft="5", inch="1")
    p.click("#pfNext"); p.wait_for_timeout(200)
    p.click('[data-pfbwt="lose"]'); p.click('[data-pfbday="sit"]'); p.click('[data-pfbgym="0"]')
    p.click('[data-pfbpace="date"]'); p.fill("#pfBLose", "8"); p.fill("#pfBWeeks", "4"); p.wait_for_timeout(150)
    p.click('#pfBegSay [data-pfbgym="2"]'); p.wait_for_timeout(200)
    say = text(p, "#pfBegSay")
    check("Train 2 days a week: 2 gym days, and a safe date for all 8 lb", p.get_attribute('#pfBGymK ~ .seg [data-pfbgym="2"], .seg [data-pfbgym="2"]', "aria-pressed") == "true"
          and shown(p, "[data-pfbsafe]") and "make it" in say.lower(), say)
    ctx.close()

    # ---- the walk-through's fixes (b122) ----
    wplan = {"at": T, "ans": {"goal": "build", "time": "60"}, "title": "Full body, 4 days", "isNew": True,
             "days": {"legs": [{"m": "Leg Press", "sets": 3, "reps": "8–12", "rest": "2 min"},
                               {"m": "Leg Extension", "sets": 2, "reps": "10–15", "rest": "1–2 min"},
                               {"m": "Cable Kickback", "sets": 1, "reps": "10–15", "rest": "1–2 min"}]}}
    dow = (TODAY.weekday() + 1) % 7
    wsam = dict(profile={"name": "Sam", "sex": "f", "dob": "1992-03-14", "setup": True, "mode": "beginner"},
                moves={"back": [], "push": [], "legs": ["Leg Press", "Leg Extension", "Cable Kickback"]}, week=["legs"] * 7,
                gymPlan=wplan, gymGoal=5, weekStart=(dow - 3) % 7)
    ctx, p = open_phone(b, stored=fixture(**wsam))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    gg = text(p, "#gymGoal")
    check("a plan's first week counts only its days left: 0 of 4, and says when it began", "0 of 4 workouts" in gg and "4 to go" in gg
          and "your plan began" in gg, gg)
    check("before starting, the hint points to Start workout, not Pick a split", "Tap Start workout" in text(p, "#view")
          and "Pick a split above" not in text(p, "#view"))
    p.click("#startWorkout"); p.wait_for_timeout(400)
    s = saved(p)
    check("Start workout puts today's planned movements on", [l["movement"] for l in s["days"][T]["lifts"]] == ["Leg Press", "Leg Extension", "Cable Kickback"],
          [l["movement"] for l in s["days"][T]["lifts"]])
    check("and says so, with Undo (rule 3)", bar(p) == "Started · today’s 3 movements are on", bar(p))
    check("and the week doesn't count it until a set is logged", "0 of 4 workouts" in text(p, "#gymGoal"), text(p, "#gymGoal"))
    rows = p.evaluate("() => [...document.querySelectorAll('article.lift')].map(a => a.querySelectorAll('.trow.is-plan').length)")
    check("learning weeks: 2 sets of each, even one planned at 1", rows == [2, 2, 2], rows)
    targets(p, "article.lift button", "the movements Start workout put on")
    p.click("#undoBtn"); p.wait_for_timeout(400)
    s = saved(p)
    check("Undo takes them off and stops the clock", not s["days"][T]["lifts"] and not s["days"][T].get("workoutStart"))
    ctx.close()
    # the first week of a plan begun on the week's first day is a full week
    ctx, p = open_phone(b, stored=fixture(**dict(wsam, weekStart=dow)))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    check("a plan begun on the week's first day: the whole goal", "0 of 5 workouts" in text(p, "#gymGoal") and "began" not in text(p, "#gymGoal"), text(p, "#gymGoal"))
    ctx.close()
    # No cardio: no lap counting down a goal they didn't take on
    ctx, p = open_phone(b, stored=fixture(**dict(wsam, cardioPlan={"count": "none", "likes": [], "when": "", "at": T, "none": ""})))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("No cardio: the line, and no lap with a goal", "None planned" in text(p, "#bcLine") and not shown(p, ".cardio-goal"))
    ctx.close()
    nd = dict(wsam["days"] if "days" in wsam else {})
    nd = {T: {"food": [], "lifts": [], "updated": 1, "goal": G}}
    no_cardio_logged = dict(wsam, cardioPlan={"count": "none", "likes": [], "when": "", "at": T, "none": ""},
                            days={T: {"food": [], "lifts": [], "cardio": [{"id": "c1", "type": "Walking", "min": 20, "t": 1}], "updated": 1, "goal": G}})
    ctx, p = open_phone(b, stored=fixture(**no_cardio_logged))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    check("No cardio, then a session logged: the lap counts it", shown(p, ".cardio-goal"))
    ctx.close()
    # The tour after setup: a Beginner's says what setup made
    ctx, p = open_phone(b, stored=fixture(**dict(wsam, seen=False, days=nd)))
    p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    first = text(p, "#begTour")
    check("first, what to do first: eat, a photo later, and the tour folded under it", "What to do first" in first and "Log what you eat" in first and "Where everything is" in first
          and not shown(p, "#begTour dl"), first)
    p.click("#tourFold"); p.wait_for_timeout(150)
    tour = text(p, "#begTour")
    check("a Beginner's tour: where each part is, Start workout, no set-your-own target", "Where everything is" in tour and "Tap Start workout" in tour
          and "starts under" not in tour and "whoever shared" not in tour, tour[:300])
    contrast(p, "#begTour *", "the Beginner tour, light")
    targets(p, "#begTour button", "the Beginner tour")
    ctx.close()
    pt = dict(wsam, seen=False, days=nd); pt["profile"] = {"name": "Tommy", "sex": "m", "dob": "1992-03-14", "setup": True}
    ctx, p = open_phone(b, stored=fixture(**pt))
    p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    check("Pro's tour after setup: the target below, not under 2,000", "Your daily target is below" in text(p, ".welcome") and "2,000" not in text(p, ".welcome"))
    ctx.close()
    # Settings → You: a Beginner's answers come back, and a change works the numbers out again
    sp = {"name": "Sam", "sex": "m", "dob": "1992-03-14", "ft": "5", "inch": "11", "setup": True, "mode": "beginner", "day": "sit", "act": "1.55",
          "beg": {"wt": "lose", "pace": "1"}}
    ctx, p = open_phone(b, stored=fixture(profile=sp, gymGoal=4, bwUnit="lb",
                                           days={T: {"food": [], "lifts": [], "updated": 1, "goal": G, "bw": 206}}))
    p.click("#setBtn"); p.wait_for_timeout(300)
    p.click("#setProfile"); p.wait_for_timeout(300)
    check("Settings → You: Lose and 1 lb a week answered", p.get_attribute('[data-pfbwt="lose"]', "aria-pressed") == "true"
          and p.get_attribute('[data-pfbpace="1"]', "aria-pressed") == "true", text(p, "#pfBegSay"))
    p.click('[data-pfbpace="0.5"]'); p.wait_for_timeout(150)
    want = int(re.search(r"About ([\d,]+) kcal", text(p, "#pfBegSay")).group(1).replace(",", ""))
    p.click("#pfSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("a slower pace, saved: the calories worked out again", s["goal"]["cal"]["v"] == want and s["profile"]["beg"] == {"wt": "lose", "pace": "0.5", "gym": 4},
          (s["goal"], want, s["profile"].get("beg")))
    ctx.close()
    # no gym days comes back as None, not unanswered
    sp0 = dict(sp, beg={"wt": "same", "pace": "", "gym": 0})
    ctx, p = open_phone(b, stored=fixture(profile=sp0, bwUnit="lb", days={T: {"food": [], "lifts": [], "updated": 1, "goal": G, "bw": 206}}))
    p.click("#setBtn"); p.wait_for_timeout(300); p.click("#setProfile"); p.wait_for_timeout(300)
    check("Settings → You: no gym days comes back as None", p.get_attribute('.seg [data-pfbgym="0"]', "aria-pressed") == "true"
          and "To stay about where you are" in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    ctx.close()

    # ---- the live faults found designing setup again (b124) ----
    # Cardio: no session over 45 minutes while another day can share it.
    ctx, p = open_phone(b)
    i0 = SRC.index("  var BC_MOST = 45;"); i1 = SRC.index("  function bcWeekGym()", i0)
    got = p.evaluate("""() => {
      function weekStartsOn() { return 0; }
      function bcKcalMin(t, kg) { return t === "Walking" ? 0.5 * kg * 4.8 / 60 : 6 * kg / 60; }
      %s
      var at = { 1: [1], 2: [1, 4], 3: [1, 3, 5], 4: [1, 2, 4, 5], 5: [1, 2, 4, 5, 6], 6: [1, 2, 3, 4, 5, 6] }, bad = [], n = 0;
      Object.keys(at).forEach(function (k) {
        var g = [0, 0, 0, 0, 0, 0, 0]; at[k].forEach(function (d) { g[d] = 1; });
        ["after", "rest", "both"].forEach(function (w) {
          [[{ kind: "min", period: "week", v: 60 }], [{ kind: "min", period: "week", v: 150 }], [{ kind: "min", period: "week", v: 250 }],
           [{ kind: "cal", period: "week", v: 900 }, 90, ["Walking"]], [{ kind: "cal", period: "week", v: 900 }, 90, ["Bike"]]].forEach(function (x) {
            var ds = bcDays(w, g, x[0], x[1], x[2]), first = bcDays(w, g), id = k + " " + w + " " + x[0].kind + x[0].v + (x[2] || ""); n++;
            if (bcMins(x[0], x[1], x[2]) / ds.length > 45) bad.push(id + " over 45 on " + ds.length);
            if (ds.some(function (d, i) { return ds.indexOf(d) !== i; })) bad.push(id + " a day twice");
            if (first.some(function (d) { return ds.indexOf(d) < 0; })) bad.push(id + " lost a day they picked");
            if (Number(k) < 6 && ds.length > 6) bad.push(id + " no free day");
            if (bcMins(x[0], x[1], x[2]) / first.length <= 45 && ds.length !== first.length) bad.push(id + " spread for nothing");
          });
        });
      });
      return { n: n, bad: bad };
    }""" % SRC[i0:i1])
    check("cardio: no session over 45 minutes, their days kept, a rest day free (%d weeks)" % got["n"], got["n"] == 90 and not got["bad"], got["bad"][:6])

    # Seven gym days is six and a rest day; the inch box; the last step's weight.
    born(p)
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p); p.fill("#pfBf", "25")
    check("About you: the inch box says In", p.evaluate("() => document.querySelector('label[for=pfIn]').textContent") == "In")
    p.click("#pfNext"); p.wait_for_timeout(200)
    for sel in ['[data-pfbwt="lose"]', '[data-pfbpace="1"]', '[data-pfbday="sit"]', '[data-pfbgym="7"]']: p.click(sel)
    p.click("#pfBegI"); p.wait_for_timeout(150)
    check("the i names the equation used with a body fat %", "Katch-McArdle, from your body fat" in text(p, "#pfBegOut") and "Mifflin" not in text(p, "#pfBegOut"), text(p, "#pfBegOut"))
    p.click("#pfGymNext"); where(p)
    check("7 gym days: 6 is picked, and it says why", "6 days" in text(p, "#pfGSays") and len(on_days(p).split()) == 6
          and "6 workouts and a rest day" in text(p, "#pfG7"), text(p, "#pfG7"))
    gym_days(p, 5)
    check("picking another number takes that line away", not shown(p, "#pfG7"))
    for sel in ['[data-pfgtime="60"]', '[data-pfggoal="build"]', '[data-pfgfocus="all"]']: p.click(sel)
    p.click("#pfGPick"); p.wait_for_timeout(80); targets(p, "#profCard button", "the training questions with 1 to 6"); gym_days(p, 5)
    p.click("#pfPlanNext"); p.wait_for_timeout(150)
    for sel in ['[data-pfccount="min"]', '[data-pfcnow="most"]', '[data-pfclike="Walking"]', '[data-pfcwhen="rest"]']: p.click(sel)
    p.wait_for_timeout(100)
    say, rest = text(p, "#pfCShare"), text(p, '[data-pfcwhen="rest"]')
    check("5 gym days, cardio on rest days: 4 of 40, and says some go after workouts",
          "about 40 min, 4 days, 3 after a workout" in rest and "with one kept free, so the others go after workouts" in say, (rest, say))
    p.click('[data-pfcwhen="after"]'); p.wait_for_timeout(100)
    say, aft = text(p, "#pfCShare"), text(p, '[data-pfcwhen="after"]')
    check("after 5 workouts holds it: nothing about other days, and how long a gym day gets", "about 30 min, 5 days" in aft and "rest day" not in say
          and "Your gym days would take about 1 hour 30 min." in say, (aft, say))
    p.click('[data-pfcwhen="rest"]'); p.wait_for_timeout(100)
    targets(p, "#profCard button", "the cardio questions, on rest days")
    p.click("#pfCardioNext"); p.wait_for_timeout(200)
    check("Your plan: the learning weeks start with the first workout", "They begin with your first workout" in text(p, "#profCard"))
    p.click("#pfPlanUse"); p.wait_for_timeout(200)
    check("the last step says nothing about numbers until the weight changes", text(p, "#pfSNum") == "")
    p.click("#pfSWtGo"); p.wait_for_timeout(100)
    check("Change opens the weight, with the one from About you in it", p.input_value("#pfSWt") == "206")
    p.fill("#pfSWt", "90"); p.wait_for_timeout(150)
    check("a weight the pace isn't safe at says so, with a way out", "isn’t safe" in text(p, "#pfSNum") and shown(p, "#pfSPace"), text(p, "#pfSNum"))
    p.click("#pfStartSave"); p.wait_for_timeout(250)
    check("and saves nothing", "isn’t safe" in text(p, "#pfErr") and not (saved(p).get("profile") or {}).get("setup"), text(p, "#pfErr"))
    targets(p, "#profCard button", "the last step with Pick another pace")
    contrast(p, "#profCard *", "the last step with an unsafe weight")
    p.click("#pfSPace"); p.wait_for_timeout(200)
    check("Pick another pace goes to Your numbers", text(p, "#profTitle") == "Your numbers", text(p, "#profTitle"))
    p.click("#pfBack"); p.wait_for_timeout(150); p.fill("#pfWt", "206"); p.click("#pfNext"); p.wait_for_timeout(150)
    p.click("#pfGymNext"); where(p); p.click("#pfPlanNext"); p.wait_for_timeout(150); p.click("#pfCardioNext"); p.wait_for_timeout(150); p.click("#pfPlanUse"); p.wait_for_timeout(200)
    p.click("#pfSWtGo"); p.fill("#pfSWt", "180"); p.wait_for_timeout(150)
    bmr = 370 + 21.6 * 180 * LB_KG * 0.75
    cal, pro = jsround((bmr * 1.55 - 500) / 10) * 10, jsround(180 * 0.85 / 5) * 5
    say = text(p, "#pfSNum")
    check("a new weight on the last step shows the new numbers", format(cal, ",") in say and "%d g" % pro in say and "instead of" in say, (cal, pro, say))
    # a photo that can't be kept saves nothing, and the old weight typed back brings its numbers back
    p.evaluate("() => { window.__put = IDBObjectStore.prototype.put; IDBObjectStore.prototype.put = function () { throw new Error('full'); }; }")
    p.set_input_files("#pfSLib", PHOTO); p.wait_for_timeout(700)
    p.click("#pfStartSave"); p.wait_for_timeout(500)
    held = "couldn’t be kept" in text(p, "#profCard") and not (saved(p).get("profile") or {}).get("setup")
    p.fill("#pfSWt", "206"); p.wait_for_timeout(150)
    c0, p0 = jsround(((370 + 21.6 * 206 * LB_KG * 0.75) * 1.55 - 500) / 10) * 10, jsround(206 * 0.85 / 5) * 5
    back = text(p, "#pfSNum")
    check("a photo that can't be kept saves nothing, and the old weight brings its numbers back", held and format(c0, ",") in back and "%d g" % p0 in back, (held, c0, p0, back))
    p.evaluate("() => { IDBObjectStore.prototype.put = window.__put; }")
    p.click("#pfSDrop"); p.wait_for_timeout(150)
    p.fill("#pfSWt", "180"); p.wait_for_timeout(150)
    p.click("#pfStartSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("and they are what's saved, with the weigh-in", s["goal"]["cal"]["v"] == cal and s["goal"]["pro"]["v"] == pro and s["days"][T].get("bw") == 180, (s["goal"], s["days"][T].get("bw")))
    clear = """() => { const g = document.getElementById('dismissWelcome'), p = document.querySelector('.plate');
      if (!g || !p) return 'missing'; const a = g.getBoundingClientRect(), b = p.getBoundingClientRect(); return a.right <= b.left && a.height >= 44; }"""
    check("the tour's Got it is clear of the action button", p.evaluate(clear) is True, p.evaluate(clear))
    p.click("#dismissWelcome"); p.wait_for_timeout(200)
    check("and it closes the tour", not shown(p, "#begTour"))
    p.click('[data-tab="cardio"]'); p.wait_for_timeout(300)
    p.click("#bcI"); p.wait_for_timeout(150)
    check("the Cardio tab: some workout days share it", "some workout days share it" in text(p, "#bcLine"), text(p, "#bcLine"))
    ctx.close()

    # One gym day: one workout for the whole body, with no page of nothing picked.
    ctx, p = open_phone(b, size=SMALL)
    born(p)
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p); p.click("#pfNext"); p.wait_for_timeout(200)
    for sel in ['[data-pfbwt="same"]', '[data-pfbday="sit"]', '[data-pfbgym="1"]', "#pfGymNext"]: p.click(sel)
    where(p)
    check("1 gym day: 1 is picked", "1 day" in text(p, "#pfGSays") and len(on_days(p).split()) == 1, on_days(p))
    for sel in ['[data-pfgtime="45"]', '[data-pfggoal="build"]', '[data-pfgfocus="all"]']: p.click(sel)
    no_sideways(p, "the training questions with 1 day at 320px")
    p.click("#pfPlanNext"); p.wait_for_timeout(150)
    for sel in ['[data-pfccount="min"]', '[data-pfcnow="most"]', '[data-pfclike="Walking"]', '[data-pfcwhen="after"]']: p.click(sel)
    p.wait_for_timeout(100)
    check("one workout a week: the rest go on rest days", "one workout a week, so the others go on rest days" in text(p, "#pfCShare"), text(p, "#pfCShare"))
    no_sideways(p, "the cardio questions at 320px")
    p.click("#pfCardioNext"); p.wait_for_timeout(200)
    p.click("#pfFoldWhy"); p.wait_for_timeout(80); t1 = text(p, "#profCard")
    check("its plan: one workout, the whole body, and a second day is what to add next", "Full body, 1 day" in t1 and "One workout, your whole body" in t1
          and "twice a week" not in t1 and p.evaluate("() => document.querySelectorAll('[data-gpday]').length") == 1, t1[:300])
    p.click("#pfPlanUse"); p.wait_for_timeout(200); p.click("#pfStartSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("saved: one split and 1 gym day a week", len(s["routine"]["days"]) == 1 and s.get("gymGoal") == 1, (len(s["routine"]["days"]), s.get("gymGoal")))
    check("Got it is clear of the action button at 320px", p.evaluate(clear) is True)
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300); p.click("#gpI"); p.wait_for_timeout(150)
    check("the Gym tab's i says one workout, not twice a week", "your whole body in one workout" in text(p, "#gpLine") and "twice a week" not in text(p, "#gpLine"), text(p, "#gpLine"))
    ctx.close()

    # The learning weeks start with the first workout, not on setup day.
    def ago(n): return (TODAY - datetime.timedelta(days=n)).isoformat()
    old = dict(wplan, at=ago(20))
    for first, want in ((None, "Week 1 of 2 learning weeks"), (5, "Week 1 of 2 learning weeks"), (8, "Week 2 of 2 learning weeks"), (15, "Week 3")):
        f = fixture(**dict(wsam, gymPlan=old))
        # rows put on and nothing logged is not a workout
        f["days"][ago(18)] = {"food": [], "updated": 1, "lifts": [{"id": "e1", "cat": "legs", "movement": "Leg Press", "sets": []}]}
        if first is not None:
            f["days"][ago(first)] = {"food": [], "updated": 1, "lifts": [{"id": "x1", "cat": "legs", "movement": "Leg Extension", "sets": [{"w": 50, "r": 9}]}]}
        ctx, p = open_phone(b, stored=f)
        p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
        line = text(p, "#gpLine")
        check("set up 20 days ago, first workout %s: %s" % ("%d days ago" % first if first else "still to come", want), want in line and (want != "Week 3" or "learning" not in line), line[:120])
        p.click("#startWorkout"); p.wait_for_timeout(400)
        rows = p.evaluate("() => document.querySelector('article.lift').querySelectorAll('.trow.is-plan').length")
        check("  and its sets: %d" % (3 if want == "Week 3" else 2), rows == (3 if want == "Week 3" else 2), rows)
        ctx.close()

    # ---- Progress for a Beginner (b120) ----
    def ymd(n): return (TODAY - datetime.timedelta(days=n)).isoformat()
    def bench(w): return [{"id": "l%d" % w, "movement": "Bench Press", "sets": [{"w": w, "r": 8}, {"w": w, "r": 8}]}]
    days = {
        ymd(34): {"prog": {"at": 1}, "bw": 188.0, "waist": 91.4, "lifts": bench(135), "food": [], "updated": 1},
        ymd(20): {"prog": {"at": 2}, "bw": 186.2, "lifts": bench(140), "food": [], "updated": 1},
        ymd(3): {"prog": {"at": 3}, "bw": 184.9, "waist": 88.9, "lifts": bench(150), "food": [], "updated": 1},
        T: {"food": [], "lifts": [], "updated": 1, "goal": G}}
    begp = {"setup": True, "mode": "beginner", "sex": "m", "dob": "1992-03-14", "ft": "5", "inch": "11"}
    ctx, p = open_phone(b, stored=fixture(days=days, profile=begp, bwUnit="lb"))
    p.click('[data-tab="progress"]'); p.wait_for_timeout(400)
    tiles = text(p, "#pgBeyond")
    check("Beginner: progress beyond the scale, the lift done most", "+15" in tiles and "BENCH PRESS" in tiles.upper(), tiles)
    check("Beginner: and the waist from the tape", "−1" in tiles and "IN WAIST" in tiles.upper(), tiles)
    check("Beginner: said in words, as information", "You also got stronger and smaller" in text(p, "#pgSince"), text(p, "#pgSince"))
    check("Beginner: the i is shut to start", not shown(p, "#pgWhy") and p.get_attribute("#pgWhyI", "aria-expanded") == "false")
    p.click("#pgWhyI"); p.wait_for_timeout(200)
    why = text(p, "#pgWhy")
    check("Why the scale jumps: water, salt, carbs, and the trend", "1–4 lb" in why and "Salty food" in why and "3 grams of water" in why and "trend" in why, why)
    check("the i keeps its place", p.evaluate("() => document.activeElement && document.activeElement.id") == "pgWhyI")
    targets(p, "#pgSince button", "Progress: the Since card")
    contrast(p, "#pgSince *", "Progress for a Beginner, light")
    no_sideways(p, "Progress for a Beginner")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(days=days, profile=begp, bwUnit="lb"), scheme="dark")
    p.click('[data-tab="progress"]'); p.wait_for_timeout(400)
    p.click("#pgWhyI"); p.wait_for_timeout(200)
    contrast(p, "#pgSince *", "Progress for a Beginner, dark")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(days=days, profile=dict(begp, mode="pro"), bwUnit="lb"))
    p.click('[data-tab="progress"]'); p.wait_for_timeout(400)
    check("Pro: Progress stays as it was", shown(p, "#pgSince") and not shown(p, "#pgWhyI") and not shown(p, "#pgBeyond"))
    ctx.close()
    one = dict(days); one[ymd(3)] = dict(days[ymd(3)], lifts=bench(130)); one[ymd(3)].pop("waist")
    ctx, p = open_phone(b, stored=fixture(days=one, profile=begp, bwUnit="lb"))
    p.click('[data-tab="progress"]'); p.wait_for_timeout(400)
    check("Beginner: a lift that went down is shown, no waist without two readings, no good-news line",
          "−5" in text(p, "#pgBeyond") and "WAIST" not in text(p, "#pgBeyond").upper() and not shown(p, ".pg-beyond"), text(p, "#pgSince"))
    ctx.close()

    # ---- the Log, easier to read (b121) ----
    ld = {ymd(i): {"food": [{"id": "f%d" % i, "cal": 1800, "pro": 160, "note": "Day"}], "lifts": [], "updated": 1, "goal": G, "bw": 190 - i * 0.1}
          for i in range(1, 4)}
    ld[T] = {"food": [], "lifts": [], "updated": 1, "goal": G}
    ctx, p = open_phone(b, stored=fixture(days=ld, profile=begp, bwUnit="lb"))
    p.click('[data-tab="log"]'); p.wait_for_timeout(500)
    yc = p.text_content(".year-card") or ""   # all of it, drawn on screen or not
    # The year card counts this year's days, so on January 2 it is one: "1 Day logged".
    yn = sum(1 for k in ld if k != T and k[:4] == T[:4])
    check("a quieter start: in the first week only Gym days and Days logged", p.eval_on_selector_all(".year-card .yearstats div", "e => e.length") == 2
          and "%dDay%s logged" % (yn, "" if yn == 1 else "s") in yc and "Avg session" not in yc and "fill in after your first week of logging" in yc, yc)
    check("Beginner: How to read it, shut to start, the key kept", shown(p, "#logHowI") and not shown(p, "#logHow") and shown(p, ".legend"))
    p.click("#logHowI"); p.wait_for_timeout(250)
    hw = text(p, "#logHow")
    check("How to read it: hit and missed, today, the bar, tap a day", "both your calorie and protein targets" in hw and "No bar, no gym that day" in hw
          and "Tap any day" in hw, hw)
    check("How to read it keeps its place", p.evaluate("() => document.activeElement && document.activeElement.id") == "logHowI")
    targets(p, ".month.is-big .mo-how button", "the Log's How to read it")
    contrast(p, "#logHow *", "How to read it, light")
    p.click("#bwWhyI"); p.wait_for_timeout(250)
    check("Body weight: the i on why the scale jumps", "Salty food" in text(p, "#bwWhy") and p.get_attribute("#bwWhyI", "aria-expanded") == "true", text(p, "#bwWhy"))
    targets(p, "#bwCard .bw-head button", "Body weight's i")
    contrast(p, "#bwCard *", "Body weight with its i, light")
    no_sideways(p, "the Log for a Beginner")
    ctx.close()
    ctx, p = open_phone(b, stored=fixture(days=ld, profile=begp, bwUnit="lb"), scheme="dark")
    p.click('[data-tab="log"]'); p.wait_for_timeout(500)
    p.click("#logHowI"); p.click("#bwWhyI"); p.wait_for_timeout(250)
    contrast(p, "#logHow *", "How to read it, dark")
    contrast(p, "#bwWhy *", "Body weight's i, dark")
    ctx.close()
    old = dict(ld); old[ymd(40)] = {"food": [{"id": "o", "cal": 1800, "pro": 160, "note": "x"}], "lifts": [], "updated": 1, "goal": G}
    ctx, p = open_phone(b, stored=fixture(days=old, profile=dict(begp, mode="pro"), bwUnit="lb"))
    p.click('[data-tab="log"]'); p.wait_for_timeout(500)
    check("Pro: no How to read it, the key as it was", not shown(p, "#logHowI") and shown(p, ".legend"))
    check("Pro: the scale's i on Body weight too", shown(p, "#bwWhyI"))
    check("past the first week, every tile", p.eval_on_selector_all(".year-card .yearstats div", "e => e.length") == 4 and "fill in after" not in (p.text_content(".year-card") or ""))
    ctx.close()

    # ---- 320px, and dark ----
    ctx, p = open_phone(b, size=SMALL)
    born(p)
    targets(p, "#profCard button", "Pro or Beginner at 320px")
    no_sideways(p, "Pro or Beginner at 320px")
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p)
    p.click("#pfNext"); p.wait_for_timeout(200)
    p.click('[data-pfbwt="lose"]'); p.click('[data-pfbpace="date"]'); p.click('[data-pfbday="feet"]'); p.click('[data-pfbgym="3"]')
    p.wait_for_timeout(150)
    targets(p, "#profCard button, #profCard input, #profCard select", "Your numbers at 320px")
    no_sideways(p, "Your numbers at 320px")
    p.click('[data-pfbpace="1"]'); p.click("#pfGymNext"); p.wait_for_timeout(200)
    # Where you train with everything on it, at the narrowest phone.
    p.click('[data-pfglift="lifted"]'); p.click('[data-pfwhere="big"]'); p.click('[data-pfwhere="small"]'); p.wait_for_timeout(100)
    targets(p, "#profCard button, #profCard input", "Where you train at 320px")
    fields16(p, "#profCard", "Where you train at 320px")
    no_sideways(p, "Where you train at 320px")
    p.click('[data-pfmore="1"]'); p.wait_for_timeout(100); p.click("#pfGearAll"); p.wait_for_timeout(100)
    targets(p, "#profCard button, #profCard input", "Something else at 320px")
    fields16(p, "#profCard", "Something else at 320px")
    no_sideways(p, "Something else at 320px")
    p.click("#pfGearDone"); p.wait_for_timeout(100); p.click('[data-pfwhere="small"]')
    where(p, "new")
    gym_days(p, 6)
    for sel in ['[data-pfgtime="60"]', '[data-pfggoal="build"]', '[data-pfgfocus="upper"]', '[data-pfgrest="little"]']: p.click(sel)
    p.wait_for_timeout(150)
    targets(p, "#profCard button", "the training questions at 320px")
    no_sideways(p, "the training questions at 320px")
    p.click("#pfPlanNext"); p.wait_for_timeout(150)
    for sel in ['[data-pfccount="min"]', '[data-pfcnow="none"]', '[data-pfclike="Walking"]', '[data-pfclike="Rowing"]', '[data-pfcwhen="both"]']: p.click(sel)
    p.wait_for_timeout(100)
    targets(p, "#profCard button", "the cardio questions, all answered, at 320px")
    no_sideways(p, "the cardio questions, all answered, at 320px")
    p.click("#pfCardioNext"); p.wait_for_timeout(200)
    p.click('[data-gpday="2"]'); p.wait_for_timeout(100)
    targets(p, "#profCard button", "Your plan at 320px")
    no_sideways(p, "Your plan at 320px")
    ctx.close()
    ctx, p = open_phone(b, scheme="dark")
    born(p)
    contrast(p, "#profCard *", "Pro or Beginner, dark")
    p.click("#pfPickBeg"); p.wait_for_timeout(150)
    about(p)
    p.click("#pfNext"); p.wait_for_timeout(200)
    p.click('[data-pfbwt="lose"]'); p.click('[data-pfbpace="1"]'); p.click('[data-pfbday="work"]'); p.click('[data-pfbgym="5"]')
    p.wait_for_timeout(150); p.click("#pfBegI"); p.wait_for_timeout(150)
    contrast(p, "#profCard *", "Your numbers, dark")
    p.click("#pfGymNext"); p.wait_for_timeout(200)
    p.click('[data-pfglift="new"]'); p.click("#pfGLiftI"); p.click('[data-pfwhere="big"]'); p.click('[data-pfwhere="small"]')
    p.click('[data-pfgear="1|db"]'); p.wait_for_timeout(100)
    contrast(p, "#profCard *", "Where you train, dark")
    p.click('[data-pfmore="1"]'); p.wait_for_timeout(100); p.fill("#pfGearQ", "Zercher sled"); p.click("#pfOwnOpen"); p.click("#pfOwnAdd"); p.wait_for_timeout(100)
    contrast(p, "#profCard *", "Something else with your own machine, dark")
    p.click("#pfOwnNo"); p.click("#pfGearDone"); p.click('[data-pfwhere="small"]'); p.wait_for_timeout(100)
    where(p, "new")
    for sel in ['[data-pfgtime="45"]', '[data-pfggoal="strong"]', '[data-pfgfocus="upper"]', '[data-pfgrest="keep"]']: p.click(sel)
    contrast(p, "#profCard *", "the training questions, dark")
    p.click("#pfPlanNext"); p.wait_for_timeout(150)
    p.click('[data-pfccount="none"]'); p.wait_for_timeout(150)
    nc = text(p, "#pfCNone")
    calnow = int(re.search(r"instead of ([\d,]+)", nc).group(1).replace(",", "")) if re.search(r"instead of ([\d,]+)", nc) else 0
    check("No cardio while losing: eat a little less, or go a little slower", "Eat a little less" in nc and "Go a little slower" in nc
          and "about 930 kcal" in nc and "about 130 a day" in nc, nc)
    p.click("#pfCardioNext"); p.wait_for_timeout(150)
    check("No cardio while losing: one of the two is needed", "eat a little less or go a little slower" in text(p, "#pfErr"), text(p, "#pfErr"))
    p.click('[data-pfcnone="less"]'); p.wait_for_timeout(100)
    contrast(p, "#profCard *", "the cardio questions, dark")
    p.click("#pfCardioNext"); p.wait_for_timeout(200)
    p.click('[data-gpday="1"]'); p.click("#pfFoldBars"); p.click("#pfFoldWhy"); p.wait_for_timeout(150)
    contrast(p, "#profCard *", "Your plan, dark")
    check("new and stronger: the learning weeks are said", "learning weeks" in text(p, "#profCard"))
    p.click("#pfPlanUse"); p.wait_for_timeout(300)
    contrast(p, "#profCard *", "Your starting point, dark")
    p.click("#pfStartSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("Eat a little less: the target goes down by the cardio's 130 a day, no cardio goal set",
          calnow and (s.get("goal") or {}).get("cal", {}).get("v") == calnow - 130 and (s.get("cardioPlan") or {}).get("none") == "less"
          and "cardioGoal" not in s, ((s.get("goal") or {}).get("cal"), calnow, s.get("cardioPlan")))
    p.click('[data-tab="gym"]'); p.wait_for_timeout(300)
    check("new: the Gym tab counts the learning weeks", "Week 1 of 2 learning weeks" in text(p, "#gpLine"), text(p, "#gpLine"))
    p.click("#gpI"); p.wait_for_timeout(150)
    contrast(p, "#gpLine *", "Gym: the plan's line, dark")
    s = saved(p)
    check("physical work and 5 gym days: the highest activity level", (s.get("profile") or {}).get("act") == "1.9", s.get("profile"))
    if not shown(p, "#begTarget"):
        p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    p.click("#begTgtI"); p.wait_for_timeout(200)
    contrast(p, "#begTarget *", "Macros' target, dark")
    check("no plan: the i explains the steady pace", "3,500 kcal" in text(p, "#begTarget") and "To lose about 1 lb a week" in text(p, "#begTarget"),
          text(p, "#begTarget"))
    check("no cardio, eat a little less: Macros says so, not that it was set by hand", "With no cardio in your week" in text(p, "#begTarget")
          and "set this target yourself" not in text(p, "#begTarget"))
    ctx.close()

    b.close()

# ---- read off the source ----
check("What's new has this build", '{ b: "%s"' % BUILD in SRC)
check("on your feet with 6 gym days stops a level below a physical job (b113)",
      'var top = dayKind === "work" ? ACTIVITY.length - 1 : ACTIVITY.length - 2;' in SRC)
check("a phone with no mode is Pro", re.search(r'function isBeginner\(\) \{ return \(store\.profile \|\| \{\}\)\.mode === "beginner"; \}', SRC) is not None)

for st, n, det in res:
    print("%s  %s%s" % (st, n, ("   " + str(det)[:300]) if st == "FAIL" and det != "" else ""))
bad = [r for r in res if r[0] == "FAIL"]
print("\n%d passed, %d FAILED" % (len(res) - len(bad), len(bad)))
print("pageerrors:", errs if errs else "none")
sys.exit(1 if bad or errs else 0)
