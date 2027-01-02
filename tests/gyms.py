"""Where you train, and a gym for each day (b125), on a phone.

Asked for by the owner: he goes to two gyms, a commercial one with every
machine and an apartment one with dumbbells, a barbell and a cable, and a plan
full of machines the second doesn't have is a plan you spend swapping. So
setup asks where you train and what is there, and the plan fits it. It checks:

- the movement list: every movement says what it needs, in keys the app
  knows, and has its muscles and a how-to; every key is used by a movement
- every plan at thirteen kinds of gym, from a commercial one to a pair of
  dumbbells: no movement the gym can't do, none twice in a workout, nothing at
  the hardest level for someone new, no workout under three movements, and a
  commercial gym changes nothing
- setup: more than one gym; a small one needs one thing ticked; the fit line;
  Something else with search; a machine of their own, which needs a name and
  a muscle; the plan's days each at a gym, moved with a tap
- the Gym tab: today's gym, Start workout there, Choose gym swaps what that
  gym can't do and going back undoes only that; a movement with a set logged
  keeps its name (rule 7); a swap of their own stays; moving a day for good
- What's there in Edit gyms, for Pro too; Swap puts what's there first and
  still offers more, saying so; logging something not ticked adds it
- a plan from before b125 is asked once, Not now is kept, and saying where
  fits it without rebuilding it
- a routine loaded from a code is offered stand-ins, never changed unasked
- a backup brings the gyms' lists back
- every one of these has Undo, and Undo puts it back exactly
"""
from playwright.sync_api import sync_playwright
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import os, io, re, json, datetime, threading, functools, sys, copy

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KEY = "iron-ledger-v1"
SRC = io.open(os.path.join(ROOT, "mntl-dt.html"), encoding="utf-8").read()
BUILD = re.search(r'BUILD = "([^"]+)"', SRC).group(1)
PHONE = {"width": 393, "height": 852}
SMALL = {"width": 320, "height": 640}
TODAY = datetime.date.today()
T = TODAY.isoformat()
DOW = (TODAY.weekday() + 1) % 7      # Sunday is 0, as the app counts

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



def open_phone(b, stored=None, size=PHONE, scheme=None):
    ctx = b.new_context(viewport=size, has_touch=True, is_mobile=True, color_scheme=scheme or "light")
    ctx.add_init_script("delete window.claude;")
    if stored is not None:
        ctx.add_init_script("if (location.protocol !== 'about:' && !window.name) { window.name = 'seeded'; "
                            "localStorage.getItem(%r) || localStorage.setItem(%r, %s) }"
                            % (KEY, KEY, json.dumps(json.dumps(stored))))
    p = ctx.new_page()
    p.set_default_timeout(8000)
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
def at(s, name):
    return [g for g in s.get("gyms", []) if g["name"] == name][0]
def cards(p):
    return [l["movement"] for l in (saved(p)["days"].get(T) or {}).get("lifts", [])]
def day_id(s, name):
    return [d["id"] for d in s["routine"]["days"] if d["name"].split(" · ")[0] == name][0]
def names(s, cid):
    return [x["m"] for x in s["gymPlan"]["days"][cid]]
def choose(p, name):
    if shown(p, "[data-gymgear]"): p.click("#editGyms"); p.wait_for_timeout(150)
    if not shown(p, ".gym-pick"): p.click('[data-gymway="gym"]'); p.wait_for_timeout(150)
    p.click('.gym-pick .cat:has-text("%s")' % name); p.wait_for_timeout(200)
def edit_gyms(p):
    if not shown(p, ".gym-pick"): p.click('[data-gymway="gym"]'); p.wait_for_timeout(150)
    if not shown(p, "[data-gymgear]"): p.click("#editGyms"); p.wait_for_timeout(150)


with sync_playwright() as pw:
    b = pw.chromium.launch()

    # ---- the list, and every plan at every kind of gym ----
    ctx, p = open_phone(b)
    a = SRC.index("  var MUSCLES = [")
    w = SRC.index("  function worksOf(name)"); w = SRC.index("\n  }\n", w) + 4
    c = SRC.index("  // ----- Beginner's gym plan (b114) -----")
    d = SRC.index("  // The training answers on screen", SRC.index("  var GP_TIMES", c))
    got = p.evaluate("() => { var store = {}, pf = null; " + SRC[a:w] + SRC[c:d] + """
      var keys = GEAR.map(function (g) { return g[0]; }), all = Object.keys(MOVE_INFO), used = {}, badKeys = [];
      Object.keys(GEAR_MOVES).forEach(function (k) { if (k) k.split(" ").forEach(function (x) { used[x] = 1; if (keys.indexOf(x) < 0) badKeys.push(x); }); });
      var r = { moves: all.length, noGear: all.filter(function (n) { return !MOVE_GEAR[n]; }), extra: Object.keys(MOVE_GEAR).filter(function (n) { return !MOVE_INFO[n]; }),
        badKeys: badKeys, unused: keys.filter(function (k) { return !used[k]; }), noHow: all.filter(function (n) { return !MOVE_HOW[n] || !MOVE_WORKS[n]; }), n: 0, bad: [], changed: 0, thin: {} };
      var G = { commercial: { kind: "big" }, "no free bar": { kind: "big", no: ["bb", "rack"] },
        apartment: { kind: "small", have: ["db", "bb", "bar", "tilt", "hi", "lo"] },
        "with a leg extension": { kind: "small", have: ["db", "bb", "bar", "tilt", "hi", "lo", "ankle", "legext"] },
        hotel: { kind: "small", have: ["db", "flat"] }, dumbbells: { kind: "small", have: ["db"] },
        garage: { kind: "small", have: ["db", "bb", "rack", "bar", "tilt"] }, barbell: { kind: "small", have: ["bb", "rack", "flat"] },
        station: { kind: "small", have: ["pulldown", "chestpress", "legext", "hi", "lo"] }, bands: { kind: "small", have: ["band"] },
        kettlebells: { kind: "small", have: ["kb"] }, "pull-up bar": { kind: "small", have: ["bar"] }, bare: { kind: "small", have: [] } };
      Object.keys(G).forEach(function (k) { ["new", "lifted"].forEach(function (l) { ["1","2","3","4","5","6"].forEach(function (n) {
      ["all","upper","lower"].forEach(function (f) { ["30","60"].forEach(function (t) { ["build","keep"].forEach(function (goal) {
        var a = { days: n, time: t, goal: goal, focus: f, rest: "little", lifted: l }, g = G[k], q = gpBuild(a, [g, g, g, g, g, g]), id = k + " " + JSON.stringify(a);
        r.n++;
        if (k === "commercial") { var plain = gpBuild(a); if (JSON.stringify(plain.days.map(function (d) { return d.s; })) !== JSON.stringify(q.days.map(function (d) { return d.s; }))) r.changed++; }
        q.days.forEach(function (d) {
          var seen = {};
          if (d.s.length < 3 && gpBuild(a).days.every(function (x) { return x.s.length > 2; })) r.bad.push(id + " " + d.n + " has " + d.s.length);
          d.s.forEach(function (x) {
            if (seen[x.m]) r.bad.push(id + " " + x.m + " twice"); seen[x.m] = 1;
            if (!gymHas(g, x.m)) r.bad.push(id + " " + x.m + " can't be done there");
            if (l === "new" && moveInfo(x.m).lvl === 3) r.bad.push(id + " " + x.m + " is at the hardest level");
            if (!(x.sets >= 1) || !x.reps || !x.rest) r.bad.push(id + " " + x.m + " incomplete");
          });
        });
        if (q.lost.length) r.thin[k] = 1;
      }); }); }); }); }); });
      r.count = r.bad.length; r.bad = r.bad.slice(0, 10); r.thin = Object.keys(r.thin);
      return r; }""")
    check("the list: all %d movements say what they need, with muscles and a how-to" % got["moves"], got["moves"] >= 157
          and not got["noGear"] and not got["extra"] and not got["noHow"], (got["noGear"], got["extra"], got["noHow"]))
    check("the equipment: every key is known and used", not got["badKeys"] and not got["unused"], (got["badKeys"], got["unused"]))
    check("every plan (%d) at 13 kinds of gym: only what's there, nothing twice, nothing too hard, never thin" % got["n"], got["n"] == 1872 and not got["count"], got["bad"])
    check("a commercial gym changes nothing", got["changed"] == 0, got["changed"])
    check("dumbbells alone, a hotel, a garage and an apartment lose nothing", not set(got["thin"]) & {"commercial", "no free bar", "apartment", "with a leg extension", "hotel", "dumbbells", "garage"}, got["thin"])

    # ---- setup, with two gyms ----
    born(p)
    p.click("#pfPickBeg"); p.click('[data-pfsex="m"]'); p.fill("#pfWt", "206"); p.fill("#pfFt", "5"); p.fill("#pfIn", "11"); p.click("#pfNext")
    for sel in ['[data-pfbwt="lose"]', '[data-pfbpace="1"]', '[data-pfbday="sit"]', '[data-pfbgym="5"]', "#pfGymNext"]: p.click(sel)
    p.wait_for_timeout(200)
    card = text(p, "#profCard")
    check("the owner's wording: every place now, more any time, and why each is separate", "Pick every place you go now. You can add more gyms, or change what’s in one, any time on the Gym tab." in card
          and "WHY EACH GYM IS SEPARATE" in card.upper(), card[:400])
    check("why: machines differ, so each gym keeps its own numbers", "isn’t the same effort on every machine" in text(p, "#profCard") and "each gym keeps its own numbers" in text(p, "#profCard"))
    p.click("#pfSepI"); p.wait_for_timeout(100); shut = "isn’t the same effort" not in text(p, "#profCard")
    p.click("#pfSepI"); p.wait_for_timeout(100)
    check("its i closes and opens it", shut and "isn’t the same effort" in text(p, "#profCard"))
    p.click('[data-pfglift="new"]'); p.click('[data-pfwhere="big"]'); p.click('[data-pfwhere="small"]'); p.wait_for_timeout(100)
    check("both can be picked, each with a name", shown(p, "#pfPN0") and shown(p, "#pfPN1"))
    check("a commercial gym asks nothing more", "has it all" in text(p, "#profCard") and not shown(p, '[data-pfgear^="0|"]'))
    check("new to lifting: no squat rack asked", not shown(p, '[data-pfgear="1|rack"]'))
    p.click('[data-pfgear="1|band"]'); p.wait_for_timeout(80)
    check("bands alone: says what the plan is light on, and what would fix it", "works your hamstrings directly" in text(p, "[data-fit]") and "pair of dumbbells would fix that" in text(p, "[data-fit]"), text(p, "[data-fit]"))
    p.click('[data-pfgear="1|band"]')
    p.click('[data-pfglift="lifted"]'); p.wait_for_timeout(80)
    check("lifted before: it is", shown(p, '[data-pfgear="1|rack"]'))
    p.click('[data-pfglift="new"]')
    p.fill("#pfPN0", "24 Hour Fitness"); p.fill("#pfPN1", "Apartment"); p.click("#pfWhereNext"); p.wait_for_timeout(150)
    check("nothing ticked: says so, by the gym's name, with a way on", "Tick at least one thing at Apartment" in text(p, "#pfErr") and "Skip the plan" in text(p, "#pfErr"), text(p, "#pfErr"))
    for k in ("db", "bb", "bar"): p.click('[data-pfgear="1|%s"]' % k)
    check("a tick keeps its place, and the names", p.evaluate("() => document.activeElement && document.activeElement.dataset.pfgear") == "1|bar" and p.input_value("#pfPN1") == "Apartment")
    p.click('[data-pfbench="1|tilt"]'); p.click('[data-pfcable="1|both"]'); p.wait_for_timeout(100)
    check("the fit line says the plan fits, and names a swap", "Your plan fits here." in text(p, "[data-fit]") and "in place of" in text(p, "[data-fit]"), text(p, "[data-fit]"))
    targets(p, "#profCard button, #profCard input", "Where you train")
    fields16(p, "#profCard", "Where you train")
    contrast(p, "#profCard *", "Where you train, light")
    no_sideways(p, "Where you train")
    p.click('[data-pfmore="1"]'); p.wait_for_timeout(150)
    check("Something else is its own page, named for the gym", text(p, "#profTitle") == "What else is at Apartment?", text(p, "#profTitle"))
    targets(p, "#profCard button, #profCard input", "Something else")
    contrast(p, "#profCard *", "Something else, light")
    p.fill("#pfGearQ", "leg ex"); p.wait_for_timeout(100)
    check("search finds a leg extension", shown(p, '[data-pfgear="1|legext"]') and len(p.query_selector_all("#pfGearList [data-pfgear]")) == 1)
    p.click('[data-pfgear="1|legext"]'); p.wait_for_timeout(80)
    p.fill("#pfGearQ", "Belt squat thing"); p.wait_for_timeout(80)
    check("not on the list: said, and offered as their own", "isn’t on the list" in text(p, "#pfGearList") and "Belt squat thing" in text(p, "#pfOwnOpen"), text(p, "#pfGearList"))
    p.click("#pfOwnOpen"); p.wait_for_timeout(80); p.click("#pfOwnAdd"); p.wait_for_timeout(80)
    check("their own needs what it works", "Pick what it works" in text(p, "#pfGearSay"), text(p, "#pfGearSay"))
    p.click('[data-pfownw="quads"]'); p.click("#pfOwnAdd"); p.wait_for_timeout(100)
    check("then it's added, and said", "Added Belt squat thing" in text(p, "#pfGearSay"), text(p, "#pfGearSay"))
    p.click("#pfGearDone"); p.wait_for_timeout(100)
    card = text(p, "#profCard")
    check("back on the page: both are there, and the plan keeps the leg extension", "Leg extension" in card and "Belt squat thing" in card and "Leg Extension stays in" in text(p, "[data-fit]"), text(p, "[data-fit]"))
    check("nothing is saved yet", not saved(p).get("gyms"))
    p.click("#pfWhereNext"); p.wait_for_timeout(200)
    for sel in ['[data-pfgtime="60"]', '[data-pfggoal="build"]', '[data-pfgfocus="all"]', "#pfPlanNext", '[data-pfccount="none"]', '[data-pfcnone="less"]', "#pfCardioNext"]: p.click(sel)
    p.wait_for_timeout(250)
    p.click('[data-gpday="0"]'); p.wait_for_timeout(100)
    where_now = p.evaluate("() => [...document.querySelectorAll('.wp-gym')].map(e => e.innerText)")
    check("Your plan: each day says its gym, and both are used", len(where_now) == 5 and set(where_now) == {"24 Hour Fitness", "Apartment"}, where_now)
    p.click("#pfFoldWhy"); p.wait_for_timeout(80)
    check("and says what it did about it", "Built around what your gyms have" in text(p, "#profCard") and ("Fitted to" in text(p, ".wp-fit") or "has everything" in text(p, ".wp-fit")), text(p, ".wp-fit"))
    was = text(p, ".wp-moves")
    pressed = p.get_attribute('[data-pfgat^="0|"]:has-text("Apartment")', "aria-pressed")
    p.click('[data-pfgat^="0|"][aria-pressed="false"]'); p.wait_for_timeout(150)
    check("another gym for a day: its movements change with it", text(p, ".wp-moves") != was and p.get_attribute('[data-pfgat^="0|"]:has-text("Apartment")', "aria-pressed") != pressed)
    targets(p, "#profCard button", "Your plan with gyms")
    contrast(p, "#profCard *", "Your plan with gyms, light")
    p.click('[data-pfgat^="0|"][aria-pressed="false"]'); p.wait_for_timeout(150)
    p.click("#pfPlanUse"); p.wait_for_timeout(200); p.click("#pfStartSave"); p.wait_for_timeout(600)
    base = saved(p); APT, BIG = at(base, "Apartment"), at(base, "24 Hour Fitness")
    check("saved: both gyms and what's there", BIG["kind"] == "big" and APT["kind"] == "small" and "legext" in APT["have"] and APT.get("own") == ["Belt squat thing"], base["gyms"])
    check("saved: what their machine works", base["muscles"]["belt squat thing"]["p"] == ["quads"], base.get("muscles"))
    check("saved: every plan day has its gym", set(base["gymPlan"]["gyms"]) == set(base["gymPlan"]["days"]) and set(base["gymPlan"]["gyms"].values()) == {APT["id"], BIG["id"]})
    undo(p)
    check("Undo on setup takes the gyms back out too", not saved(p).get("gyms") and not saved(p).get("gymPlan"), saved(p).get("gyms"))
    ctx.close()

    # From here on: Lower today, at 24 Hour Fitness, whatever day it is.
    low = day_id(base, "Lower"); up = day_id(base, "Upper")
    base["gymPlan"]["gyms"][low] = BIG["id"]
    base["week"] = [low if i == DOW else ("~rest" if base["week"][i] == low else base["week"][i]) for i in range(7)]
    base["days"] = {}; base["seen"] = True
    check("Lower at the commercial gym is the machine workout", names(base, low)[:3] == ["Hack Squat", "Romanian Deadlift", "Leg Press"], names(base, low))

    # ---- the Gym tab: Choose gym ----
    ctx, p = open_phone(b, stored=copy.deepcopy(base)); go(p, "gym")
    check("today's line says where", "At 24 Hour Fitness" in text(p, "#gpLine"), text(p, "#gpLine")[:200])
    p.click("#startWorkout"); p.wait_for_timeout(250)
    check("Start workout is at the plan's gym", saved(p)["days"][T].get("gym") == BIG["id"] and cards(p) == names(base, low), cards(p))
    choose(p, "Apartment"); s = saved(p)
    check("the other gym today: what it can't do is swapped, said with a number", re.search(r"^At Apartment · \d swapped to fit$", bar(p)) is not None, bar(p))
    check("the cards follow, and the line says instead of", "Hack Squat" not in cards(p) and "Romanian Deadlift" in cards(p) and "instead of Hack Squat" in text(p, "#gpLine") and "At Apartment" in text(p, "#gpLine"), cards(p))
    check("only for today: the plan is as it was", same(s["gymPlan"], base["gymPlan"]) and same(s["moves"], base["moves"]))
    swapped = cards(p)
    check("the message fits the bar", p.evaluate("() => { const e = document.getElementById('undoLabel'); return e.scrollWidth <= e.clientWidth + 1 }"), bar(p))
    check("a gym with no tag shows its name once", p.evaluate("() => !document.querySelector('.gym-pick .cat[data-gym] .tag')") and "24 Hour Fitness" in text(p, ".gym-pick"))
    choose(p, "24 Hour")
    check("back again: every one comes back, nothing left behind", cards(p) == names(base, low) and "swaps" not in saved(p)["days"][T] and "gymSwaps" not in saved(p)["days"][T], cards(p))
    undo(p); check("Undo: at the apartment again", cards(p) == swapped and saved(p)["days"][T]["gym"] == APT["id"])
    # their own swap stays
    p.click('[data-gpswap] >> nth=0'); p.wait_for_timeout(200)
    check("Swap is for the one on today's card", "GOBLET SQUAT" in text(p, "#swapSheet h2").upper(), text(p, "#swapSheet h2"))
    p.click('[data-swapto="Split Squat"]'); p.wait_for_timeout(200)
    check("swapped once more, the card with it", cards(p)[0] == "Split Squat" and bar(p) == "Today: Split Squat for Goblet Squat", (cards(p), bar(p)))
    choose(p, "24 Hour")
    check("their own swap is kept when the gym changes", cards(p) == ["Split Squat"] + names(base, low)[1:], cards(p))
    ctx.close()

    # a set logged keeps its name
    s0 = copy.deepcopy(base)
    s0["days"][T] = {"food": [], "gym": BIG["id"], "updated": 1, "lifts": [{"id": "l%d" % i, "cat": low, "movement": m, "sets": [{"w": 90, "r": 10}] if m == "Hack Squat" else []} for i, m in enumerate(names(base, low))]}
    ctx, p = open_phone(b, stored=copy.deepcopy(s0)); go(p, "gym"); choose(p, "Apartment")
    check("a movement with a set logged keeps its name (rule 7), the rest are fitted", cards(p)[0] == "Hack Squat" and "Leg Press" not in cards(p) and len(set(cards(p))) == len(cards(p)), cards(p))
    # moving the plan's day for good leaves today's workout alone once it's going
    undo(p)
    p.click('[data-planday="%s"]' % T); p.wait_for_timeout(200)
    check("the week's board: where that day is", "Lower" in text(p, "#wbWhere") and shown(p, '[data-plangym]'), text(p, "#wbWhere"))
    targets(p, ".week-card button", "the week's board with gyms")
    contrast(p, ".week-card *", "the week's board with gyms")
    p.click('[data-plangym="%s|%s"]' % (low, APT["id"])); p.wait_for_timeout(200); s = saved(p)
    check("moved for good: said, and the plan's day fits there", re.search(r"^Lower at Apartment · \d swapped to fit$", bar(p)) and s["gymPlan"]["gyms"][low] == APT["id"] and "Hack Squat" not in names(s, low)
          and names(s, low) == s["moves"][low], (bar(p), names(s, low)))
    check("a workout already going is left as it is", cards(p) == names(base, low) and s["days"][T]["gym"] == BIG["id"], cards(p))
    undo(p); s = saved(p)
    check("Undo: the plan's day is back", same(s["gymPlan"], base["gymPlan"]) and same(s["moves"], base["moves"]))
    ctx.close()

    # ---- What's there ----
    ctx, p = open_phone(b, stored=copy.deepcopy(base)); go(p, "gym"); edit_gyms(p)
    check("Edit gyms says what each has", "Everything a commercial gym has" in text(p, '[data-gymgear="%s"]' % BIG["id"]) and "Dumbbells" in text(p, '[data-gymgear="%s"]' % APT["id"]))
    p.click('[data-gymgear="%s"]' % BIG["id"]); p.wait_for_timeout(200)
    check("opens on that gym alone", text(p, "#profTitle") == "What’s at 24 Hour Fitness?" and not shown(p, "[data-pfglift]"), text(p, "#profTitle"))
    p.click('[data-pfmore="0"]') if shown(p, '[data-pfmore="0"]') else p.click("#profCard button:has-text('Missing something')")
    p.wait_for_timeout(150); p.click('[data-pfgear="0|hack"]') if shown(p, '[data-pfgear="0|hack"]') else (p.fill("#pfGearQ", "hack"), p.wait_for_timeout(80), p.click('#pfGearList [data-pfgear]'))
    p.click("#pfGearDone") if shown(p, "#pfGearDone") else None
    p.click("#pfWhereSave"); p.wait_for_timeout(250); s = saved(p)
    check("no hack squat there: saved, and the plan's days there change", at(s, "24 Hour Fitness").get("no") and "Hack Squat" not in names(s, low) and re.search(r"^Saved · \d movements? changed$", bar(p)), (bar(p), names(s, low)))
    undo(p); s = saved(p)
    check("Undo: the gym and the plan as they were", same(s["gyms"], base["gyms"]) and same(s["gymPlan"], base["gymPlan"]) and same(s["moves"], base["moves"]))
    # a gym the plan uses, removed
    n_big = len([1 for v in base["gymPlan"]["gyms"].values() if v == BIG["id"]])
    edit_gyms(p); p.click('[data-rmgym="%s"]' % BIG["id"]); p.wait_for_timeout(250); s = saved(p)
    check("a gym the plan uses, removed: its days go to the one that's left, fitted", bar(p) == "Removed 24 Hour Fitness · %d day%s moved" % (n_big, "" if n_big == 1 else "s")
          and set(s["gymPlan"]["gyms"].values()) == {APT["id"]} and "Hack Squat" not in names(s, low) and names(s, low) == s["moves"][low], (bar(p), names(s, low)))
    undo(p); s = saved(p)
    check("Undo: the gym, its days and their movements", same(s["gyms"], base["gyms"]) and same(s["gymPlan"], base["gymPlan"]) and same(s["moves"], base["moves"]) and not (s.get("gymsRetired") or {}).get(BIG["id"]))
    # Swap at the apartment
    choose(p, "Apartment"); p.click('[data-gpswap] >> nth=0'); p.wait_for_timeout(200)
    sheet = text(p, "#swapSheet"); opts = p.evaluate("() => [...document.querySelectorAll('[data-swapto]')].map(e => [e.dataset.swapto, e.innerText.includes('Not at ')])")
    away = [i for i, o in enumerate(opts) if o[1]]
    check("Swap: what's there first, their own machine among it", "What’s at Apartment comes first" in sheet and any(o[0] == "Belt squat thing" for o in opts) and "your own machine at Apartment" in sheet
          and (not away or min(away) > max(i for i, o in enumerate(opts) if not o[1])), opts)
    hard = p.evaluate("() => [...document.querySelectorAll('[data-swapto]')].map(e => e.dataset.swapto)")
    check("new to lifting: the hardest ones aren't near the top", "Sissy Squat" not in hard[:3], hard)
    check("a learning week's swap keeps 2 sets, as the plan shows", "2 × " in sheet and "Each keeps your 2 sets" in sheet, sheet[-300:])
    targets(p, "#swapSheet button", "Swap at a gym")
    contrast(p, "#swapSheet *", "Swap at a gym")
    p.click("#swapGear"); p.wait_for_timeout(200)
    check("and a way to change what's there", text(p, "#profTitle") == "What’s at Apartment?")
    p.click("#profCard button:has-text('Cancel')"); p.wait_for_timeout(200)
    check("Cancel changes nothing", same(saved(p)["gyms"], base["gyms"]))
    # logging something it didn't say it had
    p.click('[data-gymway="move"]'); p.wait_for_timeout(200); p.click('[data-mvgroup="quads"]'); p.wait_for_timeout(200)
    check("Add movement: one that isn't there says so, and can still be added", "Not at Apartment" in text(p, '[data-mvadd="Leg Press"]'), text(p, '[data-mvadd="Leg Press"]'))
    first_away = p.evaluate("() => { const l = [...document.querySelectorAll('[data-mvadd]')].map(e => e.innerText.includes('Not at ')); return [l.indexOf(true), l.lastIndexOf(false)] }")
    check("what's there comes first", first_away[0] > first_away[1] >= 0, first_away)
    p.click('[data-mvadd="Leg Press"]'); p.wait_for_timeout(250)
    c = p.query_selector_all(".lift")[-1]; box = c.query_selector_all("input"); box[0].fill("100"); box[1].fill("10"); c.query_selector(".tick, [data-logrow], .tdo").click(); p.wait_for_timeout(250)
    check("logged there: the gym learns it, and says so", "Leg press added at Apartment" in bar(p) and "legpress" in at(saved(p), "Apartment")["have"], bar(p))
    undo(p); s = saved(p)
    check("Undo takes back the tick and keeps the set", "legpress" not in at(s, "Apartment")["have"] and sum(len(l["sets"]) for l in s["days"][T]["lifts"]) == 1)
    ctx.close()

    # ---- a plan from before b125 ----
    old = copy.deepcopy(base)
    for k in ("gyms", "gymLast", "muscles"): old.pop(k, None)
    g = old["gymPlan"]; g.pop("gyms")
    for cid, l in g["days"].items():
        for x in l:
            if "o" in x:
                ml = old["moves"][cid]; ml[ml.index(x["m"])] = x["o"]; x["m"] = x.pop("o")
    old["gymPlan"]["days"][low][2]["sets"] = 5; old["gymPlan"]["days"][up].pop(); old["moves"][up].pop()   # edits of theirs
    ctx, p = open_phone(b, stored=copy.deepcopy(old)); go(p, "gym")
    check("a plan with no gyms is asked once", "Where do you train?" in text(p, "#gpWhereAsk"))
    targets(p, "#gpWhereAsk button", "the question"); contrast(p, "#gpWhereAsk *", "the question")
    p.click("#gpWhereNo"); p.wait_for_timeout(200)
    check("Not now: gone, says where it lives, and stays gone", not shown(p, "#gpWhereAsk") and "Edit gyms" in bar(p) and saved(p).get("whereAsked") is True, bar(p))
    undo(p); check("Undo: asked again", shown(p, "#gpWhereAsk"))
    p.click("#gpWhere"); p.wait_for_timeout(200)
    check("no question about lifting: the plan knows", text(p, "#profTitle") == "Where you train" and not shown(p, "[data-pfglift]"))
    p.click('[data-pfwhere="small"]'); p.click('[data-pfgear="0|db"]'); p.click('[data-pfbench="0|flat"]'); p.click("#pfWhereSave"); p.wait_for_timeout(300); s = saved(p)
    check("fitted, not rebuilt: their sets and the one they took out are kept", s["gymPlan"]["days"][low][2]["sets"] == 5 and len(s["gymPlan"]["days"][up]) == len(old["gymPlan"]["days"][up])
          and "Leg Press" not in names(s, low) and all(names(s, k) == s["moves"][k] for k in s["gymPlan"]["days"]) and re.search(r"^Plan fitted · \d+ movements changed$", bar(p)), bar(p))
    undo(p); s = saved(p)
    check("Undo: exactly as it was, and the question with it", same(s["gymPlan"], old["gymPlan"]) and same(s["moves"], old["moves"]) and not s.get("gyms") and shown(p, "#gpWhereAsk"))
    ctx.close()

    # ---- Pro ----
    pro = copy.deepcopy(base); pro["profile"]["mode"] = "pro"; pro.pop("gymPlan"); pro["coachOn"] = True
    pro["gyms"] = [{"id": "g1", "name": "24 Hour Fitness", "tag": "24"}, {"id": "g2", "name": "Apartment", "tag": "APT"}]; pro["gymLast"] = "g2"; pro["gymAsked"] = True
    pro["days"][T] = {"food": [], "updated": 1, "lifts": [{"id": "l1", "cat": up, "movement": "Lat Pulldown", "sets": []}]}
    ctx, p = open_phone(b, stored=copy.deepcopy(pro)); go(p, "gym")
    check("Pro with plain gyms: as before, no Swap and no question", not shown(p, "[data-swaplift]") and not shown(p, "#gpWhereAsk") and not shown(p, "#gpLine"))
    edit_gyms(p); p.click('[data-gymgear="g2"]'); p.wait_for_timeout(200)
    check("Pro: nothing about a plan", "plan" not in text(p, "#profCard").lower(), text(p, "#profCard"))
    p.click('[data-pfpkind="0|small"]'); p.click('[data-pfgear="0|db"]'); p.click('[data-pfcable="0|both"]'); p.wait_for_timeout(80)
    check("Pro is asked about a rack", shown(p, '[data-pfgear="0|rack"]') and "plan" not in text(p, "#profCard").lower())
    p.click("#pfWhereSave"); p.wait_for_timeout(200)
    check("saved, and Swap is there at that gym", bar(p) == "Saved what’s at Apartment" and shown(p, "[data-swaplift]"), bar(p))
    p.click("[data-swaplift]"); p.wait_for_timeout(200); first = p.get_attribute("[data-swapto]", "data-swapto"); sheet = text(p, "#swapSheet")
    check("Swap for Pro: what's there first, no plan's sets", "What’s at Apartment comes first" in sheet and "Each keeps" not in sheet and "×" not in sheet and first != "Lat Pulldown", sheet[:300])
    p.click("[data-swapto]"); p.wait_for_timeout(200)
    check("swapped on the card, with Undo", cards(p) == [first], cards(p))
    undo(p); check("Undo", cards(p) == ["Lat Pulldown"])
    choose(p, "24 Hour")
    check("a gym that says nothing: no Swap, targets from there", not shown(p, "[data-swaplift]") and bar(p) == "Training at 24 Hour Fitness — targets from there", bar(p))
    choose(p, "Apartment")

    # ---- a routine from a code ----
    go(p, "coach"); before = saved(p)
    p.click("#loadRoutine") if shown(p, "#loadRoutine") else p.click("button:has-text('Load a routine')"); p.wait_for_timeout(200)
    p.fill("#routineCode", json.dumps({"name": "Friend", "days": [{"name": "Their legs", "moves": ["Hack Squat", "Goblet Squat", "Leg Press", "Thing I made up"]}]}))
    p.click("#applyRoutine"); p.wait_for_timeout(300); s = saved(p); new = s["routine"]["days"][-1]["id"]
    check("added as they wrote it", s["moves"][new] == ["Hack Squat", "Goblet Squat", "Leg Press", "Thing I made up"], s["moves"].get(new))
    check("and stand-ins offered for what isn't there", "2 movements in it can’t be done at Apartment" in text(p, "#coachFit") and "Hack Squat, Leg Press" in text(p, "#coachFit"), text(p, "#coachFit"))
    targets(p, "#coachFit button", "the offer"); contrast(p, "#coachFit *", "the offer")
    p.click("#coachFitGo"); p.wait_for_timeout(250); got = saved(p)["moves"][new]
    check("Swap them to fit: only those two, none twice", got[1] == "Goblet Squat" and got[3] == "Thing I made up" and got[0] not in ("Hack Squat", "Goblet Squat") and got[2] != "Leg Press" and len(set(got)) == 4 and bar(p) == "Swapped 2 movements to fit Apartment", (got, bar(p)))
    undo(p); check("Undo: as they wrote it", saved(p)["moves"][new] == ["Hack Squat", "Goblet Squat", "Leg Press", "Thing I made up"])
    ctx.close()

    # ---- 320px and dark ----
    ctx, p = open_phone(b, stored=copy.deepcopy(base), size=SMALL, scheme="dark"); go(p, "gym")
    p.click('[data-planday="%s"]' % T); p.wait_for_timeout(200)
    targets(p, ".week-card button", "the week's board at 320px"); contrast(p, ".week-card *", "the week's board, dark"); no_sideways(p, "the week's board at 320px")
    edit_gyms(p); targets(p, "#gymWays button, #gymWays input", "Edit gyms at 320px"); contrast(p, "#gymWays *", "Edit gyms, dark"); no_sideways(p, "Edit gyms at 320px")
    p.click('[data-gymgear="%s"]' % APT["id"]); p.wait_for_timeout(200)
    targets(p, "#profCard button, #profCard input", "What's there at 320px"); contrast(p, "#profCard *", "What's there, dark"); no_sideways(p, "What's there at 320px")
    ctx.close()

    b.close()

# ---- read off the source ----
check("a rack's bar: the safety line is on the movements done under it", "Alone with the bar?" in SRC and "Back Squat|Front Squat|Bench Press" in SRC)
check("a backup fills in a gym this phone never described", "if (mine && !mine.kind && g.kind)" in SRC)

for st, n, det in res:
    print("%s  %s%s" % (st, n, ("   " + str(det)[:300]) if st == "FAIL" and det != "" else ""))
bad = [r for r in res if r[0] == "FAIL"]
print("\n%d passed, %d FAILED" % (len(res) - len(bad), len(bad)))
print("pageerrors:", errs if errs else "none")
sys.exit(1 if bad or errs else 0)
