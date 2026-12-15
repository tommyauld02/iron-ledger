"""Pro or Beginner (b112), on a phone.

Asked for by Tommy (2026-12-05) and designed with him tab by tab: setup asks
how someone wants to start. Pro is the app as it was. Beginner is the same
app and the same log, with the numbers worked out from plain questions and
each one explained. This first build covers setup and Macros.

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
- 44px targets, 16px fields, contrast in light and dark, no sideways scroll
"""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os, io, re, json, math, datetime, threading, functools, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "iron-ledger-v1"
SRC = io.open(os.path.join(ROOT, "mntl-dt.html"), encoding="utf-8").read()
BUILD = re.search(r'BUILD = "([^"]+)"', SRC).group(1)
PHONE = {"width": 393, "height": 852}
SMALL = {"width": 320, "height": 640}
TODAY = datetime.date.today()
T = TODAY.isoformat()
G = {"cal": {"dir": "-", "v": 2000}, "pro": {"dir": "+", "v": 150}}
LB_KG = 0.45359237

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


def fixture(**more):
    s = {"days": {T: {"food": [{"id": "f1", "cal": 480, "pro": 40, "note": "Eggs and oats"}], "lifts": [], "updated": 1, "goal": G}},
         "moves": {}, "movesOwned": True, "goal": G, "region": "United States",
         "pantry": [], "v": 1, "build": BUILD, "seen": True,
         "consent": {"adult": True, "terms": "2026-10-30", "termsAt": 1}}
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
    return ctx, p


def text(p, sel):
    return p.evaluate("s => { const e = document.querySelector(s); return e ? e.innerText : '' }", sel)
def shown(p, sel):
    return p.evaluate("s => { const e = document.querySelector(s); return !!e && e.getClientRects().length > 0 }", sel)
def saved(p):
    return p.evaluate("k => { try { return JSON.parse(localStorage.getItem(k)) } catch (e) { return null } }", KEY) or {}
def bar(p):
    return p.evaluate("() => document.getElementById('undobar').hidden ? '' : document.getElementById('undoLabel').textContent")


def born(p, y="1992", m="3", dd="14"):
    p.select_option("#dobM", m); p.fill("#dobD", dd); p.fill("#dobY", y)
    p.click("#ageGo"); p.wait_for_timeout(400)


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
    check("Beginner: About you, 2 of 3, without How active", text(p, "#profTitle") == "About you"
          and "SET UP · 2 OF 3" in text(p, "#profCard").upper() and not shown(p, "#pfAct") and text(p, "#pfNext").upper() == "NEXT: YOUR NUMBERS")
    about(p)
    p.click("#pfNext"); p.wait_for_timeout(250)
    check("Beginner: Your numbers, 3 of 3", text(p, "#profTitle") == "Your numbers" and "SET UP · 3 OF 3" in text(p, "#profCard").upper())
    check("nothing answered: it says what to do next", "Pick what you want your weight to do" in text(p, "#pfBegSay"), text(p, "#pfBegSay"))
    p.click("#pfSave"); p.wait_for_timeout(200)
    check("Save before answering: said, and still here (rule 3)", "Answer each question" in text(p, "#pfErr")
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
    p.click("#pfSave"); p.wait_for_timeout(200)
    check("an unsafe date can't be saved", "isn’t safe" in text(p, "#pfErr") and text(p, "#profTitle") == "Your numbers", text(p, "#pfErr"))
    p.click('[data-pfbsafe="3"]'); p.wait_for_timeout(150)
    need = jsround((TDEE - 6 * 3500 / 21) / 10) * 10
    say = text(p, "#pfBegSay")
    check("Make it 3 weeks: the weeks are filled in, and the numbers follow",
          p.input_value("#pfBWeeks") == "3" and ("About %s kcal a day" % format(need, ",")) in say and "To lose 6 lb in 3 weeks" in say, (say, need))

    # ---- Save ----
    p.click("#pfSave"); p.wait_for_timeout(500)
    s = saved(p)
    pr = s.get("profile") or {}
    check("saved: Beginner, the day and its activity level", pr.get("mode") == "beginner" and pr.get("day") == "sit" and pr.get("act") == "1.55", pr)
    check("saved: the target from today, protein at least", (s.get("goal") or {}).get("cal") == {"dir": "-", "v": need}
          and (s.get("goal") or {}).get("pro") == {"dir": "+", "v": PRO_PLAN} and (s["days"][T].get("goal") or {}).get("cal", {}).get("v") == need, s.get("goal"))
    check("saved: gym days a week", s.get("gymGoal") == 4, s.get("gymGoal"))
    plan = s.get("bwPlan") or {}
    by = (TODAY + datetime.timedelta(days=21)).isoformat()
    check("saved: a plan kept as Plan it keeps one (b111)", plan.get("from") == T and plan.get("by") == by and plan.get("start") == 206
          and plan.get("goal") == 200 and plan.get("cal") == need and s.get("bwGoal") == 200, plan)
    check("saved: today's weigh-in", s["days"][T].get("bw") == 206)
    check("saved, and it says so, with Undo", not shown(p, "#profGate") and bar(p) == "You’re all set · your numbers are in", bar(p))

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
    p.click("#pfSave"); p.wait_for_timeout(600)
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
    targets(p, "#pfBegSay button", "the most that's safe")
    most = p.get_attribute("[data-pfbsafelose]", "data-pfbsafelose")
    p.click("[data-pfbsafelose]"); p.wait_for_timeout(150)
    check("tapping it fills in that amount, and it's safe", p.input_value("#pfBLose") == most and "About 1,200 kcal a day" in text(p, "#pfBegSay"),
          (most, text(p, "#pfBegSay")))
    p.click("#pfSave"); p.wait_for_timeout(600)
    check("and it saves", not shown(p, "#profGate") and (saved(p).get("goal") or {}).get("cal", {}).get("v") == 1200)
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
    p.click("#pfSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("physical work and 5 gym days: the highest activity level", (s.get("profile") or {}).get("act") == "1.9", s.get("profile"))
    if not shown(p, "#begTarget"):
        p.click('[data-tab="macros"]'); p.wait_for_timeout(300)
    p.click("#begTgtI"); p.wait_for_timeout(200)
    contrast(p, "#begTarget *", "Macros' target, dark")
    check("no plan: the i explains the steady pace", "3,500 kcal" in text(p, "#begTarget") and "To lose about 1 lb a week" in text(p, "#begTarget"),
          text(p, "#begTarget"))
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
