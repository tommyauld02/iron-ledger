"""The plan questions and cardio, gone over with the owner (b126), on a phone.

He asked for a setup that fits everybody: days that aren't the same each week,
a routine they already have, one part they want more of, someone who does no
cardio now, a sport that isn't on the list. It checks:

- extra sets for one or two parts, over every plan at four kinds of gym: the
  time still holds, nothing twice in a workout, nothing the gym can't do, and
  what the words say about the numbers is what the plan does
- which days: the usual ones first, tapping changes the count too, six at
  most and one at least; two alike back to back are said, never blocked, and
  the usual weeks never set it off
- Whenever I can: workouts in order by which was trained longest ago, today
  only, another picked for today, and cardio by the workout
- a missed workout: asked once, done today with the week moved along or
  skipped, each with Undo; not asked for a day changed by hand, or one trained
  since, or one that began before the plan
- I already have a routine: no plan is built and cardio is still asked
- Your cardio: starts from what they do now, 60, 90 or 150; something else,
  and one of their own with how hard it is
- Change my cardio: the goal they built up to stays unless they start over;
  food follows No cardio both ways; one Undo puts it all back
- a plan and a cardio plan from before b126 still open and change
"""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os, io, re, json, datetime, threading, functools, sys, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "iron-ledger-v1"
SRC = io.open(os.path.join(ROOT, "mntl-dt.html"), encoding="utf-8").read()
PHONE = {"width": 393, "height": 852}
SMALL = {"width": 320, "height": 640}
MON = datetime.date(2026, 12, 14)          # setup is done on a Monday
def day(n): return (MON + datetime.timedelta(days=n)).isoformat()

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


def no_sideways(p, what):
    check("%s: no sideways scroll" % what, p.evaluate(
        "() => document.documentElement.scrollWidth <= innerWidth && [...document.querySelectorAll('#profCard')].every(e => e.scrollWidth <= e.clientWidth + 1)"))



def go(p, tab):
    p.click('[data-tab="%s"]' % tab); p.wait_for_timeout(250)
def undo(p):
    p.click("#undoBtn"); p.wait_for_timeout(200)
def same(a, b):
    return json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
def on_days(p):
    return p.evaluate("() => [...document.querySelectorAll('[data-pfgon][aria-pressed=\"true\"]')].map(b => b.innerText).join(' ')")
def tiles(p):
    """What the week's board has from today on, by the split's short name."""
    return p.evaluate("""() => [...document.querySelectorAll('.wb-tile')].map(t => t.getAttribute('aria-label')).map(s => s.replace(/, today/, ''))
      .map(s => { const m = s.match(/^(\\w{3})\\w* \\d+: ([^,·]+)/); return m[1] + ' ' + m[2].trim(); })""")
def split_ids(s):
    return dict((d["name"].split(" · ")[0], d["id"]) for d in s["routine"]["days"])
def lift(cid, name="Leg Press"):
    return {"food": [], "lifts": [{"id": "l1", "cat": cid, "movement": name, "sets": [{"w": 100, "r": 10}]}], "updated": 1}
def setup(p, gym="5"):
    """The owner's own answers as far as Let's build your plan."""
    born(p, y="2000", m="11", dd="2")
    p.click("#pfPickBeg"); p.click('[data-pfsex="m"]'); p.fill("#pfWt", "196"); p.fill("#pfFt", "5"); p.fill("#pfIn", "11"); p.fill("#pfBf", "25"); p.click("#pfNext")
    for sel in ['[data-pfbwt="lose"]', '[data-pfbpace="1"]', '[data-pfbday="sit"]', '[data-pfbgym="%s"]' % gym, "#pfGymNext"]: p.click(sel)
    p.wait_for_timeout(150)
    p.click('[data-pfglift="new"]'); p.click('[data-pfwhere="big"]'); p.click("#pfWhereNext"); p.wait_for_timeout(150)
def train(p, focus="all"):
    for sel in ['[data-pfgtime="60"]', '[data-pfggoal="build"]', '[data-pfgfocus="%s"]' % focus]: p.click(sel)
def cardio(p, count="min", now="none", likes=("Walking",), when="after"):
    p.click('[data-pfccount="%s"]' % count)
    if now: p.click('[data-pfcnow="%s"]' % now)
    for l in likes:
        if p.get_attribute('[data-pfclike="%s"]' % l, "aria-pressed") != "true": p.click('[data-pfclike="%s"]' % l)
    if when: p.click('[data-pfcwhen="%s"]' % when)
    p.wait_for_timeout(80)
def finish(p):
    p.click("#pfCardioNext"); p.wait_for_timeout(150); p.click("#pfPlanUse"); p.wait_for_timeout(150); p.click("#pfStartSave"); p.wait_for_timeout(500)


with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---- extra sets, over every plan ----
    ctx, p = open_phone(b)
    a = SRC.index("  var MUSCLES = [")
    w = SRC.index("  function worksOf(name)"); w = SRC.index("\n  }\n", w) + 4
    c = SRC.index("  // ----- Beginner's gym plan (b114) -----")
    d = SRC.index("  // The training answers on screen", SRC.index("  var GP_TIMES", c))
    got = p.evaluate("() => { var store = {}, pf = null; function weekStartsOn() { return 0; } function listWords(a) { return a.join(' and '); } " + SRC[a:w] + SRC[c:d] + """
      var keys = GP_EXTRA.map(function (x) { return x[0]; }), sets = keys.map(function (k) { return [k]; }), r = { n: 0, bad: [], less1: [], low: [], up: 0, tight: [], list: [] };
      keys.forEach(function (k, i) { keys.slice(i + 1).forEach(function (j) { sets.push([k, j]); }); });
      Object.keys(GP_MORE).forEach(function (g) { GP_MORE[g].forEach(function (m) { if (!MOVE_INFO[m] || gpCredit(m, g) !== 1) r.list.push(g + " " + m); }); });
      function bars(q) { var o = {}; q.bars.forEach(function (x) { o[x.id] = x.v; }); return o; }
      [{ kind: "big" }, { kind: "small", have: ["db", "bb", "bar", "tilt", "hi", "lo"] }, { kind: "small", have: ["db"] }, { kind: "small", have: ["band"] }].forEach(function (g, gi) {
      ["new", "lifted"].forEach(function (l) { ["1","2","3","4","5","6"].forEach(function (n) { ["30","60"].forEach(function (t) {
        var sp = [g, g, g, g, g, g], base = { days: n, time: t, goal: "build", focus: "all", lifted: l }, was = bars(gpBuild(base, sp));
        sets.forEach(function (ex) {
          var q = gpBuild(Object.assign({ extra: ex }, base), sp), now = bars(q), id = gi + " " + l + " " + n + " " + t + " " + ex; r.n++;
          q.days.forEach(function (d) {
            var seen = {};
            if (d.sets > q.budget) r.bad.push(id + " " + d.n + " is " + d.sets + " sets");
            d.s.forEach(function (x) {
              if (seen[x.m]) r.bad.push(id + " " + x.m + " twice"); seen[x.m] = 1;
              if (!gymHas(g, x.m)) r.bad.push(id + " " + x.m + " can't be done there");
              if (l === "new" && moveInfo(x.m).lvl === 3) r.bad.push(id + " " + x.m + " is at the hardest level");
              if (!x.reps || !x.rest) r.bad.push(id + " " + x.m + " incomplete");
            });
          });
          gpExtraGroups({ focus: "all", goal: "build", extra: ex }).forEach(function (k) {
            if (now[k] > 22) r.bad.push(id + " " + k + " " + now[k]);
            if (now[k] > was[k]) r.up++;
            if (gi < 2 && ex.length === 1 && t === "60" && Number(n) > 1 && now[k] < 9) r.low.push(id + " " + k + " " + now[k]);
            if (ex.length === 1 && t === "60" && now[k] < was[k]) r.less1.push(id + " " + k + " " + was[k] + ">" + now[k]);
          });
        });
      }); }); }); });
      ["all", "upper", "lower"].forEach(function (f) { [1, 2, 3, 4, 5, 6].forEach(function (n) { ["30", "60"].forEach(function (t) { ["build", "keep"].forEach(function (goal) {
        if (gpTight(gpBase({ days: String(n), time: t, goal: goal, focus: f, rest: "little", lifted: "new" }).days)) r.tight.push(f + n + t + goal);
      }); }); }); });
      var three = gpBase({ days: "3", time: "60", goal: "build", focus: "all", lifted: "new", when: "set", on: [3, 1, 2] });
      r.three = three.days.map(function (x) { return x.dow; }); r.threeTight = !!gpTight(three.days);
      r.round = !!gpTight(gpBase({ days: "2", time: "60", goal: "build", focus: "all", lifted: "new", when: "set", on: [0, 6] }).days);
      r.count = r.bad.length; r.bad = r.bad.slice(0, 8); return r; }""")
    check("every plan with extra sets (%d): in time, nothing twice, nothing the gym can't do or too hard" % got["n"], got["n"] == 2016 and not got["count"], got["bad"])
    check("one part picked with an hour: never fewer sets for it", not got["less1"], got["less1"][:6])
    # Being trimmed last already gives a part a set or two: what it is promised is about 10 a week.
    check("an hour, 2 days or more: about 10 sets a week or more for it", not got["low"], got["low"][:6])
    check("and most picks do get more", got["up"] > got["n"] * .8, got["up"])
    check("the movements to add are in the list and work what they're there for", not got["list"], got["list"])
    check("the usual weeks have no two alike back to back, but for six upper body days, which can't help it", got["tight"] == ["upper630build", "upper660build"], got["tight"])
    check("three days in a row do, and the week goes round: Saturday touches Sunday", got["threeTight"] and got["round"] and got["three"] == [1, 2, 3], got["three"])

    # ---- which days ----
    setup(p)
    check("5 days from their numbers, on the usual ones", "5 days, from your numbers." in text(p, "#pfGSays") and on_days(p) == "Mon Tue Thu Fri Sat", (text(p, "#pfGSays"), on_days(p)))
    p.click('[data-pfgon="3"]'); p.wait_for_timeout(60)
    check("a sixth tapped: 6 days, and it keeps its place", text(p, "#pfGSays").startswith("6 days") and p.evaluate("() => document.activeElement.dataset.pfgon") == "3")
    p.click('[data-pfgon="0"]'); p.wait_for_timeout(60)
    check("a seventh isn't taken, and it says why", "Six is the most" in text(p, "#pfGSay") and len(on_days(p).split()) == 6, text(p, "#pfGSay"))
    for x in (2, 4, 5, 6): p.click('[data-pfgon="%d"]' % x)
    p.click('[data-pfgon="3"]'); p.wait_for_timeout(60)
    check("down to one, singular", text(p, "#pfGSays").startswith("1 day a week") and on_days(p) == "Mon", (text(p, "#pfGSays"), on_days(p)))
    p.click('[data-pfgon="1"]'); p.wait_for_timeout(60)
    check("the last one stays: a plan needs a day", "One day is the least" in text(p, "#pfGSay") and on_days(p) == "Mon", text(p, "#pfGSay"))
    p.click('[data-pfgon="2"]'); p.click('[data-pfgon="3"]'); p.wait_for_timeout(80)
    tt = text(p, "#pfTight")
    check("three in a row: said, not blocked, with a way to space them", "Monday and Tuesday are back to back" in tt and "it still works" in tt and "Mon, Wed, Fri" in p.evaluate("() => document.getElementById('pfSpace').textContent"), tt)
    targets(p, "#profCard button", "the training questions, back to back")
    contrast(p, "#profCard *", "the training questions, back to back")
    p.click("#pfSpace"); p.wait_for_timeout(80)
    check("Space them out: Mon, Wed, Fri, and nothing more said", on_days(p) == "Mon Wed Fri" and not shown(p, "#pfTight"), on_days(p))
    p.click("#pfGPick"); p.click('[data-pfgdays="ns"]'); p.wait_for_timeout(80)
    check("Not sure: 3, and why", "the plan uses 3" in text(p, "#profCard") and on_days(p) == "Mon Wed Fri")
    p.click("#pfGPick"); p.click('[data-pfgdays="4"]')
    p.click('[data-pfgon="5"]'); p.click('[data-pfgon="6"]'); train(p); p.click("#pfPlanNext"); p.wait_for_timeout(150)
    # ---- Your cardio, from what they do now ----
    p.click('[data-pfccount="min"]'); p.click('[data-pfcnow="none"]'); p.wait_for_timeout(80)
    check("little now: starts at 60, up 20 a week, to 150, and on toward 250 while losing", "You start at 60 min a week" in text(p, "#pfCGoal") and "goes up 20" in text(p, "#pfCGoal")
          and "to the 150 in published guidelines" in text(p, "#pfCGoal") and "toward 250" in text(p, "#pfCGoal"), text(p, "#pfCGoal"))
    p.click('[data-pfcnow="some"]'); p.wait_for_timeout(60); some = text(p, "#pfCGoal")
    p.click('[data-pfcnow="most"]'); p.wait_for_timeout(60); most = text(p, "#pfCGoal")
    check("an hour a week: 90. Most days: 150", "start at 90 min" in some and "start at 150 min a week, the amount in published guidelines" in most, (some, most))
    p.click('[data-pfcnow="none"]'); p.click("#pfCCountI"); p.wait_for_timeout(60)
    check("the i says what starting lower does to the pace", "Starting lower:" in text(p, "#profCard") and "a week slower" in text(p, "#profCard"))
    p.click("#pfCCountI")
    check("When suits you: what each one comes to, before picking", "about 15 min, 4 days" in text(p, '[data-pfcwhen="after"]') and "on" not in text(p, "#pfCShare"), text(p, '[data-pfcwhen="after"]'))
    p.click("#pfCMoreGo"); p.wait_for_timeout(120)
    check("Something else: sports, classes, outside and sitting down", text(p, "#profTitle") == "What else do you like?" and all(shown(p, '[data-pfclike="%s"]' % x) for x in ("Pickleball", "Spin", "Hiking", "Arm bike", "Wheelchair")))
    p.click('[data-pfclike="Pickleball"]'); p.click("#pfCOwnOpen"); p.wait_for_timeout(80)
    targets(p, "#profCard button, #profCard input", "Something else you like"); fields16(p, "#profCard", "Something else you like"); contrast(p, "#profCard *", "Something else you like")
    p.click("#pfCOwnAdd"); p.wait_for_timeout(60); e1 = text(p, "#pfCMSay")
    p.fill("#pfCOwnN", "Paddle boat"); p.click("#pfCOwnAdd"); p.wait_for_timeout(60); e2 = text(p, "#pfCMSay")
    check("one of their own needs a name and how hard it is", "name first" in e1 and "how hard" in e2 and p.input_value("#pfCOwnN") == "Paddle boat", (e1, e2))
    p.click('[data-pfceff="easy"]'); p.click("#pfCOwnAdd"); p.wait_for_timeout(80)
    check("added, said and picked", "Added Paddle boat" in text(p, "#pfCMSay") and p.get_attribute('[data-pfclike="Paddle boat"]', "aria-pressed") == "true", text(p, "#pfCMSay"))
    p.click("#pfCOwnOpen"); p.fill("#pfCOwnN", "hiking"); p.click("#pfCOwnAdd"); p.wait_for_timeout(80)
    check("one the list has is picked, not added twice", p.get_attribute('[data-pfclike="Hiking"]', "aria-pressed") == "true" and not shown(p, '[data-pfclike="hiking"]'))
    p.click('[data-pfclike="Hiking"]'); p.click("#pfCMoreDone"); p.wait_for_timeout(100)
    likes = p.evaluate("() => [...document.querySelectorAll('[data-pfclike][aria-pressed=\"true\"]')].map(b => b.innerText)")
    check("back on Your cardio, both show as picked", likes == ["Pickleball", "Paddle boat"], likes)
    cardio(p, likes=("Walking",), when="after")
    check("how long a gym day gets, and later", "Your gym days would take about" in text(p, "#pfCShare") and "At 150 min a week" in text(p, "#pfCShare"), text(p, "#pfCShare"))
    p.click("#pfCardioNext"); p.wait_for_timeout(150)
    week = p.evaluate("() => [...document.querySelectorAll('#profCard .wp-week .wp-row, #profCard .wp-week [data-gpday]')].map(r => r.innerText.split('\\n')[0]).filter((x, i, a) => a.indexOf(x) === i)")
    p.click("#pfPlanUse"); p.wait_for_timeout(150); p.click("#pfStartSave"); p.wait_for_timeout(500)
    s = saved(p)
    check("saved on the days they picked: Mon Tue Thu Sat", [i for i, x in enumerate(s["week"]) if x != "~rest"] == [1, 2, 4, 6] and s["gymGoal"] == 4, s["week"])
    check("saved: 60 minutes, how much they do now, and how hard their own one is", s["cardioGoal"] == {"kind": "min", "period": "week", "v": 60} and s["cardioPlan"]["now"] == "none"
          and s["cardioEffort"] == {"Paddle boat": "easy"} and "Paddle boat" in s["cardioTypes"], (s["cardioGoal"], s["cardioPlan"], s.get("cardioEffort")))
    ctx.close()

    # ---- something specific ----
    ctx, p = open_phone(b)
    setup(p); train(p); p.click("#pfGSomeGo"); p.wait_for_timeout(80)
    p.click("#pfPlanNext"); p.wait_for_timeout(80)
    check("Something specific with nothing picked: says so", "Pick one or two parts" in text(p, "#pfErr"), text(p, "#pfErr"))
    p.click('[data-pfgextra="abs"]'); p.wait_for_timeout(80)
    say = text(p, "#pfGSomeSay"); m = re.search(r"(\d+) a week becomes (\d+)", say)
    check("abs: the sets now and after, and what makes them show", m and int(m.group(2)) >= 10 > int(m.group(1)) and "show more as body fat comes down" in say, say)
    targets(p, "#profCard button", "Something specific"); contrast(p, "#profCard *", "Something specific")
    p.click('[data-pfgextra="arms"]'); p.click('[data-pfgextra="chest"]'); p.wait_for_timeout(80)
    check("a third isn't taken: two at most", "Two at most" in text(p, "#pfGSomeSay") and p.get_attribute('[data-pfgextra="chest"]', "aria-pressed") == "false", text(p, "#pfGSomeSay"))
    p.click('[data-pfgextra="arms"]'); p.click("#pfPlanNext"); p.wait_for_timeout(150); cardio(p); p.click("#pfCardioNext"); p.wait_for_timeout(200)
    p.click("#pfFoldBars"); p.click("#pfFoldWhy"); p.wait_for_timeout(80)
    core = p.evaluate("() => parseFloat([...document.querySelectorAll('#profCard .wp-bar')].filter(b => b.children[0].innerText === 'Core')[0].querySelector('b').innerText)")
    check("Your plan has the number it said, and says what the extra is", m and int(core + .5) == int(m.group(2)) and "Whole body + abs, 5 days" == text(p, "#profTitle") and "Extra sets for your abs" in text(p, "#profCard"), (core, say, text(p, "#profTitle")))
    p.click("#pfPlanUse"); p.wait_for_timeout(150); p.click("#pfStartSave"); p.wait_for_timeout(500)
    base = saved(p)
    check("saved: whole body, with the extra kept for next time", base["gymPlan"]["ans"]["focus"] == "all" and base["gymPlan"]["ans"]["extra"] == ["abs"], base["gymPlan"]["ans"])
    ctx.close()

    # ---- missed workouts ----
    ctx, p = open_phone(b)
    setup(p)
    p.click("#pfGPick"); p.wait_for_timeout(60); p.click('[data-pfgdays="6"]')
    p.click('[data-pfggoal="build"]'); p.click('[data-pfgfocus="upper"]'); p.wait_for_timeout(80)
    check("six upper body days: nothing said about days in a row it can't fix", not shown(p, "#pfTight"))
    p.click("#pfGPick"); p.click('[data-pfgdays="5"]'); train(p); p.click("#pfPlanNext"); p.wait_for_timeout(150); cardio(p); finish(p)
    base = saved(p); ids = split_ids(base); ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(base), now=day(2)); go(p, "gym")
    t = text(p, "#gpMiss")
    check("Wednesday, nothing logged: Monday's Upper is asked about first, and the week is still as planned", "Missed Monday’s Upper?" in t and "the rest of your week stays as it is" in t
          and tiles(p)[3:] == ["Wed rest day", "Thu Push", "Fri Pull", "Sat Legs"], (t, tiles(p)))
    targets(p, "#gpLine button", "a missed workout"); contrast(p, "#gpMiss *", "a missed workout"); no_sideways(p, "a missed workout")
    before = saved(p)
    p.click("#gpMissDo"); p.wait_for_timeout(200)
    check("Do it today, on a rest day: it's today, said, the rest stays, and only one is asked about", bar(p) == "Upper is today" and tiles(p)[3:] == ["Wed Upper", "Thu Push", "Fri Pull", "Sat Legs"]
          and not shown(p, "#gpMiss") and "TODAY · UPPER" in text(p, "#gpLine").upper(), (bar(p), tiles(p)))
    undo(p); check("Undo: as it was, and asked again", same(saved(p)["gymPlan"], before["gymPlan"]) and "Missed Monday" in text(p, "#gpMiss"))
    p.click("#gpMissSkip"); p.wait_for_timeout(200)
    check("Skip it: said, and then Tuesday's Lower", bar(p) == "Skipped Monday’s Upper" and "Missed Tuesday’s Lower?" in text(p, "#gpMiss"), (bar(p), text(p, "#gpMiss")))
    p.click("#gpMissSkip"); p.wait_for_timeout(200)
    check("both skipped: nothing asked, and not after a reload", not shown(p, "#gpMiss"))
    p.reload(); p.wait_for_timeout(700); go(p, "gym"); check("still nothing asked", not shown(p, "#gpMiss") and shown(p, "#gpLine"))
    ctx.close()
    # a missed day with a workout already on today: the week moves along to the rest day
    d1 = copy.deepcopy(base); d1["days"][day(0)] = dict(d1["days"].get(day(0)) or {}, **lift(ids["Upper"])); d1["days"][day(1)] = lift(ids["Lower"])
    ctx, p = open_phone(b, stored=copy.deepcopy(d1), now=day(4)); go(p, "gym")
    t = text(p, "#gpMiss")
    check("Friday, Thursday missed: Push asked about, and Pull is to move", "Missed Thursday’s Push?" in t and "today’s Pull moves to tomorrow" in t, t)
    p.click("#gpMissDo"); p.wait_for_timeout(200)
    check("the week moves along a day", bar(p) == "Push is today · the rest moves along a day" and tiles(p)[5:] == ["Fri Push", "Sat Pull"], (bar(p), tiles(p)))
    on = saved(p)["gymPlan"]["on"]
    check("and Sunday, a rest day, takes the last of them; Monday starts as always", on == {day(4): ids["Push"], day(5): ids["Pull"], day(6): ids["Legs"]}, on)
    p.click('[data-planday="%s"]' % day(5)); p.wait_for_timeout(150)
    check("the board says why Saturday has Pull", "a missed workout moved your week along" in text(p, "#wbMoved"), text(p, "#wbMoved"))
    p.click('[data-setplan="%s"]' % ids["Legs"]); p.wait_for_timeout(200)
    check("picking for every Saturday, the one it had: that date follows, and says so", tiles(p)[6] == "Sat Legs" and day(5) not in saved(p)["gymPlan"].get("on", {}) and bar(p) == "Saturdays are Legs", (tiles(p), bar(p)))
    undo(p); check("Undo: Pull is back on Saturday", saved(p)["gymPlan"]["on"] == on and tiles(p)[6] == "Sat Pull", saved(p)["gymPlan"].get("on"))
    ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(base), now=day(2)); go(p, "cardio")
    was = text(p, "#bcLine .wp-today-k").lower(); go(p, "gym"); p.click("#gpMissDo"); p.wait_for_timeout(200); go(p, "cardio")
    check("a missed workout done today brings its cardio with it", "no cardio planned" in was and text(p, "#bcLine .wp-today-k").lower() == "today · 12 min", (was, text(p, "#bcLine .wp-today-k"))); ctx.close()
    # and a day that gave its workout up has no cardio after it
    mv = copy.deepcopy(d1); mv["gymPlan"]["on"] = {day(4): "~rest"}
    for when, said in (("after", "no cardio planned"), ("both", " min")):
        mv["cardioPlan"]["when"] = when
        ctx, p = open_phone(b, stored=copy.deepcopy(mv), now=day(4)); go(p, "cardio")
        k = text(p, "#bcLine .wp-today-k").lower(); check("a workout moved off today, cardio %s: %s" % (when, said.strip()), said in k, k); ctx.close()
    # not missed: trained since, begun today, the day changed by hand, before the plan
    d2 = copy.deepcopy(d1); d2["days"][day(3)] = {"food": [], "lifts": [{"id": "x", "cat": ids["Pull"], "movement": "Lat Pulldown", "sets": [{"w": 90, "r": 10}]}], "updated": 1}
    ctx, p = open_phone(b, stored=d2, now=day(4)); go(p, "gym")
    check("a different workout logged that day: they trained, so nothing was missed", not shown(p, "#gpMiss"), text(p, "#gpMiss")); ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(d1), now=day(4)); go(p, "gym")
    p.click('[data-planday="%s"]' % day(3)); p.click('[data-setplan="~rest"]'); p.wait_for_timeout(200)
    p.reload(); p.wait_for_timeout(700); go(p, "gym")
    check("Thursdays made a rest day: last Thursday isn't a miss", not shown(p, "#gpMiss"), text(p, "#gpMiss"))
    p.click('[data-planday="%s"]' % day(3)); p.click('[data-setplan="%s"]' % ids["Push"]); p.wait_for_timeout(200)
    check("nor when it goes back", not shown(p, "#gpMiss"), text(p, "#gpMiss")); ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(d1), now=day(4)); go(p, "gym")
    p.get_by_role("button", name="Start workout").first.click()
    p.wait_for_timeout(300); check("once today has begun, it isn't asked", not shown(p, "#gpMiss")); ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(base), now=day(0)); go(p, "gym")
    check("the day the plan began: nothing before it was missed", not shown(p, "#gpMiss")); ctx.close()
    pro = copy.deepcopy(d1); pro["profile"]["mode"] = "pro"
    ctx, p = open_phone(b, stored=pro, now=day(4)); go(p, "gym"); check("Pro: never asked", not shown(p, "#gpMiss")); ctx.close()

    # ---- a plan of 3 whole-body days: a day kept between ----
    ctx, p = open_phone(b); setup(p, gym="3"); train(p); p.click("#pfPlanNext"); p.wait_for_timeout(150); cardio(p, when="rest"); finish(p)
    fb = saved(p); fi = split_ids(fb); ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(fb), now=day(1)); go(p, "gym")
    check("full body, Monday missed: the next moves too, so there's a day between", "so there’s a day between them" in text(p, "#gpMiss"), text(p, "#gpMiss"))
    p.click("#gpMissDo"); p.wait_for_timeout(200)
    names3 = sorted(fi)
    check("Tuesday, Thursday, Saturday", tiles(p)[2:] == ["Tue " + names3[0], "Wed rest day", "Thu " + names3[1], "Fri rest day", "Sat " + names3[2]], tiles(p))
    ctx.close()

    # ---- Whenever I can ----
    ctx, p = open_phone(b); setup(p, gym="3"); p.click('[data-pfgwhen="flex"]'); p.wait_for_timeout(80)
    check("Whenever I can: in order, no days to pick, a day between", "Your workouts go in order" in text(p, "#pfGFlex") and "Leave a day between them" in text(p, "#pfGFlex") and not shown(p, "[data-pfgon]"), text(p, "#pfGFlex"))
    train(p); p.click("#pfPlanNext"); p.wait_for_timeout(150); cardio(p, when="after"); p.click("#pfCardioNext"); p.wait_for_timeout(150)
    check("Your plan: 1, 2, 3, not weekdays, and no rest rows", "In this order, whenever you train" in text(p, "#pfPFlex") and p.evaluate("() => document.querySelectorAll('#profCard .wp-row.is-rest').length") == 0
          and p.evaluate("() => document.querySelectorAll('#profCard [data-gpday]').length") == 3)
    targets(p, "#profCard button", "Your plan, in order")
    p.click("#pfPlanUse"); p.wait_for_timeout(150); p.click("#pfStartSave"); p.wait_for_timeout(500)
    fx = saved(p); xi = split_ids(fx); n1, n2, n3 = [d["name"].split(" · ")[0] for d in fx["routine"]["days"]]
    check("saved: no day of the week has one, 3 a week", fx["gymPlan"].get("flex") is True and fx["week"] == [None] * 7 and fx["gymGoal"] == 3, (fx["week"], fx["gymGoal"]))
    go(p, "gym")
    check("Gym: the first one is next up, on today alone", "NEXT UP · " + n1.upper() in text(p, "#gpLine").upper() and tiles(p)[1:4] == ["Mon " + n1, "Tue open", "Wed open"] and "In order, whenever you train" in text(p, ".wb-hint"), tiles(p))
    p.click('[data-planday="%s"]' % day(0)); p.wait_for_timeout(120)
    check("today: which is next, not every Monday", "Next up is" in text(p, "#wbNextK") and not shown(p, "[data-setplan]") and len(p.query_selector_all("[data-setnext]")) == 3)
    targets(p, ".wb-pick button", "which workout is next")
    p.click('[data-setnext="%s"]' % xi[n3]); p.wait_for_timeout(200)
    check("another picked: said, and it's next", bar(p) == n3 + " is next" and "NEXT UP · " + n3.upper() in text(p, "#gpLine").upper(), bar(p))
    undo(p); check("Undo: the first again", "NEXT UP · " + n1.upper() in text(p, "#gpLine").upper() and "on" not in saved(p)["gymPlan"])
    p.click('[data-planday="%s"]' % day(2)); p.wait_for_timeout(120)
    check("another day: nothing to set, and it says why", "Nothing is set for a day" in text(p, ".wb-pick") and not shown(p, "[data-setnext]"), text(p, ".wb-pick"))
    p.click("#wbDone"); go(p, "cardio")
    check("Cardio goes by the workout, not the weekday", "AFTER EACH WORKOUT · 20 MIN" in text(p, "#bcLine").upper(), text(p, "#bcLine")); ctx.close()
    f1 = copy.deepcopy(fx); f1["days"][day(0)] = dict(f1["days"].get(day(0)) or {}, **lift(xi[n1]))
    ctx, p = open_phone(b, stored=copy.deepcopy(f1), now=day(1)); go(p, "gym")
    check("the day after: the second is next, resting first is fine, and it waits", "NEXT UP · " + n2.upper() in text(p, "#gpLine").upper() and "this one waits for you" in text(p, "#gpRestSay") and not shown(p, "#gpMiss"), text(p, "#gpLine")[:200])
    ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(f1), now=day(5)); go(p, "gym")
    check("five days on: still the second, nothing missed, no word about yesterday", "NEXT UP · " + n2.upper() in text(p, "#gpLine").upper() and not shown(p, "#gpMiss") and not shown(p, "#gpRestSay"))
    ctx.close()
    f2 = copy.deepcopy(f1); f2["days"][day(2)] = lift(xi[n3])
    ctx, p = open_phone(b, stored=f2, now=day(4)); go(p, "gym")
    check("the third done out of turn: the second is still owed", "NEXT UP · " + n2.upper() in text(p, "#gpLine").upper(), text(p, "#gpLine")[:200])
    p.get_by_role("button", name="Start workout").first.click(); p.wait_for_timeout(300)
    lf = saved(p)["days"][day(4)]["lifts"]
    check("Start workout puts its movements on", lf and all(l["cat"] == xi[n2] for l in lf), lf[:1])
    # back to set days
    p.click("#gpChange"); p.wait_for_timeout(200); p.click("#pfWhereNext"); p.wait_for_timeout(150)
    check("Change my plan: Whenever I can still picked", p.get_attribute('[data-pfgwhen="flex"]', "aria-pressed") == "true")
    p.click('[data-pfgwhen="set"]'); p.wait_for_timeout(80); check("and the usual days offered when it isn't", on_days(p) == "Mon Wed Fri", on_days(p))
    p.click("#pfPlanNext"); p.wait_for_timeout(150); p.click("#pfPlanUse"); p.wait_for_timeout(400)
    s = saved(p); check("on set days again", not s["gymPlan"].get("flex") and len([x for x in s["week"] if x and x != "~rest"]) == 3)
    undo(p); check("Undo: in order again", saved(p)["gymPlan"].get("flex") is True and saved(p)["week"] == [None] * 7)
    ctx.close()
    pro = copy.deepcopy(fx); pro["profile"]["mode"] = "pro"
    ctx, p = open_phone(b, stored=pro); go(p, "gym"); check("Pro with one of these: an open week to plan, as always", "Tap a day to plan it" in text(p, ".wb-hint")); ctx.close()

    # ---- I already have a routine ----
    ctx, p = open_phone(b); setup(p)
    p.click("#pfOwnI"); p.wait_for_timeout(80)
    check("I already have a routine: what to do with it", "The app won’t build a plan" in text(p, "#pfOwnBox") and "routine code" in text(p, "#pfOwnBox"), text(p, "#pfOwnBox"))
    targets(p, "#profCard button", "I already have a routine"); contrast(p, "#profCard *", "I already have a routine")
    p.click("#pfOwnGo"); p.wait_for_timeout(150)
    check("cardio is still asked", text(p, "#profTitle") == "Your cardio")
    cardio(p, now="some", when="after"); check("cardio with their own routine: no guess at how long their workouts are", "gym days would take" not in text(p, "#pfCShare"), text(p, "#pfCShare"))
    p.click("#pfBack"); p.wait_for_timeout(120); check("Back: to the plan questions", text(p, "#profTitle") == "Let’s build your plan", text(p, "#profTitle"))
    p.click("#pfOwnGo"); p.wait_for_timeout(120); p.click("#pfCardioNext"); p.wait_for_timeout(150); p.click("#pfStartSave"); p.wait_for_timeout(500)
    s = saved(p)
    first = text(p, "#begTour"); p.click("#tourFold"); p.wait_for_timeout(100)
    check("no plan, their splits as they were, their cardio kept", "gymPlan" not in s and s["cardioGoal"]["v"] == 90 and "Bring your own" in text(p, "#begTour dl") and "Build my plan" in first, (s.get("cardioGoal"), text(p, "#begTour")[:300]))
    ctx.close()

    # ---- Change my cardio ----
    ctx, p = open_phone(b, stored=copy.deepcopy(base)); go(p, "cardio")
    check("Your cardio builds from 60 to 250 while losing", "60 min a week" in text(p, "#bcLine") and "to 250 min" in text(p, "#bcLine"), text(p, "#bcLine"))
    p.click("#bcI"); p.wait_for_timeout(100); check("and its i says it started from what they did", "It started from what you did already" in text(p, "#bcLine"), text(p, "#bcLine")); p.click("#bcI"); p.wait_for_timeout(100)
    targets(p, "#bcLine button", "Your cardio")
    p.click("#bcChange"); p.wait_for_timeout(200)
    check("Change my cardio: this alone, the goal kept", "CHANGE MY CARDIO" in text(p, "#profCard").upper() and "Your goal is 60 min a week now, and it stays." in text(p, "#pfCGoal") and not shown(p, "[data-pfcnow]") and text(p, "#pfBack").upper() == "CANCEL", text(p, "#profCard")[:300])
    targets(p, "#profCard button", "Change my cardio"); contrast(p, "#profCard *", "Change my cardio"); no_sideways(p, "Change my cardio")
    was = saved(p)
    p.click("#pfBack"); p.wait_for_timeout(150); check("Cancel: nothing changed", not shown(p, "#profGate") and same(saved(p).get("cardioPlan"), was["cardioPlan"]))
    p.click("#bcChange"); p.wait_for_timeout(150); p.click('[data-pfclike="Bike"]'); p.click('[data-pfcwhen="both"]'); p.click("#pfCardioSave"); p.wait_for_timeout(300)
    s = saved(p)
    check("kinds and days changed: said, the goal and how far along it is kept", bar(p) == "Your cardio: 60 min a week" and s["cardioPlan"]["likes"] == ["Walking", "Bike"] and s["cardioPlan"]["when"] == "both"
          and s["cardioPlan"]["at"] == was["cardioPlan"]["at"] and s["cardioGoal"] == was["cardioGoal"] and same(s["goal"], was["goal"]), (bar(p), s["cardioPlan"]))
    undo(p); check("Undo: as it was", same(saved(p)["cardioPlan"], was["cardioPlan"]) and same(saved(p)["cardioTypes"], was["cardioTypes"]))
    p.click("#bcChange"); p.wait_for_timeout(150); p.click("#pfCRe"); p.wait_for_timeout(80); p.click('[data-pfcnow="most"]'); p.click("#pfCardioSave"); p.wait_for_timeout(300)
    check("Start over: asks how much now, and takes it", saved(p)["cardioGoal"]["v"] == 150 and bar(p) == "Your cardio: 150 min a week", bar(p))
    cal = saved(p)["goal"]["cal"]["v"]
    p.click("#bcChange"); p.wait_for_timeout(150); p.click('[data-pfccount="none"]'); p.wait_for_timeout(80); none = text(p, "#pfCNone")
    p.click('[data-pfcnone="less"]'); p.click("#pfCardioSave"); p.wait_for_timeout(300); s = saved(p); less = s["goal"]["cal"]["v"]
    check("No cardio, eat a little less: the food goes down by what it said, and says so", less < cal and ("%s kcal a day instead of %s" % (format(less, ","), format(cal, ","))) in none
          and bar(p) == "No cardio planned · food %s a day" % format(less, ",") and s["days"][day(0)]["goal"]["cal"]["v"] == less, (none, bar(p), cal, less))
    p.click("#bcChange"); p.wait_for_timeout(150); cardio(p, count="cal", now="most", likes=("Bike",), when="rest"); p.click("#pfCMoreGo"); p.click("#pfCOwnOpen"); p.fill("#pfCOwnN", "Paddle boat"); p.click('[data-pfceff="hard"]'); p.click("#pfCOwnAdd"); p.click("#pfCMoreDone"); p.wait_for_timeout(100)
    check("one of their own is worked out in minutes too", "min of paddle boat" in text(p, "#pfCShare"), text(p, "#pfCShare"))
    prev = saved(p); p.click("#pfCardioSave"); p.wait_for_timeout(300); s = saved(p)
    check("cardio again: the food comes back, and says so", s["goal"]["cal"]["v"] == cal and ("food %s a day" % format(cal, ",")) in bar(p) and s["cardioEffort"]["Paddle boat"] == "hard" and s["cardioGoal"]["kind"] == "cal", (bar(p), s["cardioGoal"]))
    undo(p); s = saved(p)
    check("one Undo: the food, the goal, the kinds and how hard, all back", all(same(s.get(k), prev.get(k)) for k in ("goal", "cardioGoal", "cardioPlan", "cardioTypes", "cardioEffort")), [k for k in ("goal", "cardioGoal", "cardioPlan", "cardioTypes", "cardioEffort") if not same(s.get(k), prev.get(k))])
    ctx.close()

    # ---- from before b126 ----
    old = copy.deepcopy(base); old["gymPlan"]["ans"] = {"days": "5", "time": "120", "goal": "fat", "focus": "all", "rest": "", "lifted": "new", "long": True}
    old["cardioPlan"] = {"count": "min", "likes": ["Walking"], "when": "after", "at": day(0)}; old["cardioGoal"] = {"kind": "min", "period": "week", "v": 150}
    ctx, p = open_phone(b, stored=copy.deepcopy(old)); go(p, "gym")
    check("an older plan still reads", "Your plan · Whole body, 5 days" in text(p, "#gpLine") and "about 2 hours" in text(p, "#gpLine"), text(p, "#gpLine")[:160])
    p.click('[data-planday="%s"]' % day(5)); p.click('[data-setplan="~rest"]'); p.wait_for_timeout(100); p.click('[data-planday="%s"]' % day(2)); p.click('[data-setplan="%s"]' % ids["Legs"]); p.wait_for_timeout(150)
    p.click("#gpChange"); p.wait_for_timeout(200); p.click("#pfWhereNext"); p.wait_for_timeout(150)
    pressed = p.evaluate("() => [...document.querySelectorAll('#profCard [aria-pressed=\"true\"]')].map(b => b.innerText)")
    check("its answers as the ones asked now, and the days as the board has them", pressed == ["The same days each week", "Mon", "Tue", "Wed", "Thu", "Fri", "1 hour or more", "Build muscle", "All over"], pressed)
    p.click("#pfBack"); p.wait_for_timeout(80); p.click("#pfBack"); p.wait_for_timeout(200)
    go(p, "cardio"); check("an older cardio plan keeps its 150", "150 min a week" in text(p, "#bcLine") and "TODAY · 30 MIN" in text(p, "#bcLine").upper(), text(p, "#bcLine")); ctx.close()
    nocp = copy.deepcopy(old); del nocp["cardioPlan"]; del nocp["cardioGoal"]
    ctx, p = open_phone(b, stored=nocp); go(p, "cardio")
    check("a Beginner never asked about cardio can set it up", text(p, "#bcChange").upper() == "SET UP MY CARDIO", text(p, "#bcLine"))
    p.click("#bcChange"); p.wait_for_timeout(150); cardio(p, now="none", when="after"); p.click("#pfCardioSave"); p.wait_for_timeout(300)
    check("and it's saved", saved(p)["cardioPlan"]["now"] == "none" and saved(p)["cardioGoal"]["v"] == 60); undo(p)
    check("Undo: as if never asked", "cardioPlan" not in saved(p) and "cardioGoal" not in saved(p)); ctx.close()

    # ---- 320px and dark ----
    ctx, p = open_phone(b, size=SMALL, scheme="dark"); setup(p); p.click("#pfOwnI"); train(p); p.click("#pfGSomeGo"); p.click('[data-pfgextra="glutes"]'); p.click("#pfGPick"); p.click('[data-pfgdays="3"]')
    p.click('[data-pfgon="5"]'); p.click('[data-pfgon="2"]'); p.wait_for_timeout(100)
    targets(p, "#profCard button", "the plan questions, everything open, at 320px"); contrast(p, "#profCard *", "the plan questions, everything open, dark"); no_sideways(p, "the plan questions, everything open, at 320px")
    p.click("#pfPlanNext"); p.wait_for_timeout(150); cardio(p, count="cal", now="some", likes=("Walking", "Swimming"), when="rest"); p.click("#pfCCountI"); p.wait_for_timeout(80)
    targets(p, "#profCard button", "the cardio questions at 320px"); contrast(p, "#profCard *", "the cardio questions, dark"); no_sideways(p, "the cardio questions at 320px")
    p.click("#pfCMoreGo"); p.click("#pfCOwnOpen"); p.click("#pfCOwnAdd"); p.wait_for_timeout(80)
    targets(p, "#profCard button, #profCard input", "Something else you like at 320px"); contrast(p, "#profCard *", "Something else you like, dark"); no_sideways(p, "Something else you like at 320px")
    ctx.close()
    ctx, p = open_phone(b, stored=copy.deepcopy(base), size=SMALL, scheme="dark", now=day(2)); go(p, "gym")
    targets(p, "#gpLine button", "a missed workout at 320px"); contrast(p, "#gpMiss *", "a missed workout, dark"); no_sideways(p, "a missed workout at 320px"); ctx.close()

    b.close()

for st, n, det in res:
    print("%s  %s%s" % (st, n, ("   " + str(det)[:300]) if st == "FAIL" and det != "" else ""))
bad = [r for r in res if r[0] == "FAIL"]
print("\n%d passed, %d FAILED" % (len(res) - len(bad), len(bad)))
print("pageerrors:", errs if errs else "none")
sys.exit(1 if bad or errs else 0)
