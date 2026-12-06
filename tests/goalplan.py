"""Get there by a date (b111): how much to lose, by when, and what to stay under.

Asked for by the owner (2026-12-06): a friend asked him how much he could eat to
lose 2 lb a week for 3 weeks, and he wanted the same for himself, 10 lb in 4
weeks, "given that the app knows me". A sheet off the Log's body weight card:
  - the calories to stay under, from the profile by calcNumbers() (the real
    burn in its place once the log has one), at 3,500 kcal a pound;
  - past 1% of the weight a week it says so and offers 1%; under 1,500 (men) it
    will not go, and offers the soonest date at that floor; each offer's
    number is what tapping it shows;
  - Use sets the target from today, the goal weight and the plan, with Undo;
  - someone else's numbers, never saved;
  - the plan followed on the card and, when keeping the target would miss the
    date, a line on Macros with Use and Move, each with Undo. Judged by a
    straight line through the weigh-ins since it started, not the trend, which
    runs about a week behind.

The clock is pinned to Sunday 2026-12-06 (and 2026-12-20 for two weeks in), so
the dates in the words are exact. Every expected number is worked out here in
Python with the same arithmetic, not read back from the app.
"""
import answered   # every page has said 18 or older: tests/answered.py
from playwright.sync_api import sync_playwright
import os, sys, re, json, math, datetime
d = os.getcwd().replace("\\", "/"); d = "/" + d if d[1:2] == ":" else d

SRC = open("mntl-dt.html", encoding="utf-8").read()
BUILD = re.search(r'var BUILD = "([^"]+)"', SRC).group(1)
TERMS = re.search(r'var TERMS = "([^"]+)"', SRC).group(1)

def clock(dt):
    return """(() => { const REAL = Date; window.__off = new REAL(%d, %d, %d, 12).getTime() - REAL.now();
 class FD extends REAL { constructor(...a){ if(!a.length) super(REAL.now()+window.__off); else super(...a);} static now(){return REAL.now()+window.__off;} }
 window.Date = FD; })();""" % (dt.year, dt.month - 1, dt.day)

D0 = datetime.date(2026, 12, 6)            # a Sunday
D1 = datetime.date(2026, 12, 20)           # two weeks into a four-week plan
def k(dt, n=0): return (dt + datetime.timedelta(days=n)).isoformat()
def day_name(dt): return dt.strftime("%a, %b ") + str(dt.day)          # Sun, Jan 3
def short(dt): return dt.strftime("%b ") + str(dt.day)                   # Jan 3

LB_KG = 0.45359237
def r10(x): return int(math.floor(x / 10.0 + 0.5)) * 10
def r5(x): return int(math.floor(x / 5.0 + 0.5)) * 5
def fmt(n): return "{:,}".format(int(n))
G = {"cal": {"dir": "-", "v": 2270}, "pro": {"dir": "+", "v": 160}}
ME = {"name": "Tommy", "dob": "2000-03-14", "sex": "m", "ft": "5", "inch": "11", "act": "1.55", "aim": "-500", "setup": True}

def tdee(lb, age=26, cm=71 * 2.54, male=True, act=1.55):
    return (10 * lb * LB_KG + 6.25 * cm - 5 * age + (5 if male else -161)) * act

def flat_log(today, lb=197.0):
    """Weigh-ins of exactly lb, so the trend is lb; no food, so no real burn."""
    days = {}
    for n in range(14, -1, -2):
        days[k(today, -n)] = {"food": [], "lifts": [], "updated": 1, "goal": G, "bw": lb}
    return days

def store(today, days, **kw):
    sun = today - datetime.timedelta(days=(today.weekday() + 1) % 7)
    s = {"v": 1, "build": BUILD, "adult": True, "terms": TERMS, "termsAt": 1, "region": "United States", "pantry": [],
         "goal": G, "days": days, "wrapSeen": sun.isoformat(), "newsSeen": BUILD, "profile": dict(ME), "lineGot": {},
         "bwGoal": 187}
    s.update(kw)
    return s

res = []
def check(n, ok, det=""): res.append((("PASS" if ok else "FAIL"), n, det))

with sync_playwright() as pw:
    b = pw.chromium.launch()
    errs = []
    def phone(dt, w=402, h=874):
        ctx = b.new_context(viewport={"width": w, "height": h}, has_touch=True, is_mobile=True)
        ctx.add_init_script("delete window.claude;")
        ctx.add_init_script(clock(dt))
        pg = ctx.new_page()
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto("file://" + d + "/mntl-dt.html"); pg.wait_for_timeout(200)
        return pg

    def open_with(p, s, tab=None):
        p.evaluate("s=>{localStorage.clear(); localStorage.setItem('iron-ledger-v1',JSON.stringify(s))}", s)
        p.goto("file://" + d + "/mntl-dt.html")
        p.wait_for_function("()=>{const v=document.getElementById('view');return !!v&&v.children.length>0}", timeout=15000)
        p.wait_for_timeout(200)
        for sel in ["#wrapDone", "#newsDone"]:
            if p.locator(sel).count() and p.locator(sel).first.is_visible():
                p.click(sel); p.wait_for_timeout(150)
        if tab: p.click('[data-tab="%s"]' % tab); p.wait_for_timeout(300)

    # textContent: buttons and labels are capitalised by the look, not in the words.
    def text(p, sel): return p.evaluate("s=>{const e=document.querySelector(s);return e?e.textContent:''}", sel)
    def saved(p): return p.evaluate("()=>JSON.parse(localStorage.getItem('iron-ledger-v1'))") or {}
    def bar(p): return p.evaluate("()=>document.getElementById('undobar').hidden?'':document.getElementById('undoLabel').textContent")
    def typ(p, sel, v):
        p.fill(sel, ""); p.type(sel, v); p.wait_for_timeout(120)
    def sizes(p, sel):
        return p.evaluate("""s=>[...document.querySelectorAll(s)].filter(e=>e.offsetParent).map(e=>{e.scrollIntoView({block:'center'});
          const r=e.getBoundingClientRect(), hit=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2), cs=getComputedStyle(e);
          return {id:e.id||e.textContent.trim().slice(0,18),h:Math.round(r.height),w:Math.round(r.width),
                  ok:!!hit&&(hit===e||e.contains(hit)),fs:parseFloat(cs.fontSize),tag:e.tagName}})""", sel)
    def line(p):
        return p.evaluate("""()=>{const e=document.querySelector('.dayline');return e?{head:e.querySelector('b').textContent,
          sub:e.querySelector('.dl-text span').textContent,btns:[...e.querySelectorAll('button')].map(b=>b.textContent)}:null}""")

    T = tdee(197.0)

    # ================= the way in =================
    p = phone(D0)
    open_with(p, store(D0, flat_log(D0)), "log")
    check("card: Plan it, to the goal weight", text(p, "#planOpen") == "Plan it: get to 187 lb by a date", text(p, "#planOpen"))
    p.click("#planOpen"); p.wait_for_timeout(250)
    check("sheet opens", p.evaluate("()=>!document.getElementById('planSheet').hidden"))
    check("from you: age, the trend, height, how active",
          text(p, "#planWho") == "From you: 26, 197.0 lb on the trend, 5\u203211\u2033, training 3\u20135 days a week.",
          text(p, "#planWho"))
    check("lose and down to, from the goal weight", [p.input_value("#plLose"), p.input_value("#plTo")] == ["10", "187"],
          str([p.input_value("#plLose"), p.input_value("#plTo")]))
    check("nothing yet: says what to type", "how much to lose and by when" in text(p, "#planSay"), text(p, "#planSay"))

    # ================= 10 lb in 4 weeks =================
    typ(p, "#plWeeks", "4")
    cal = r10(T - 1250)
    check("that's: the date four weeks on", text(p, "#planThat") == day_name(D0 + datetime.timedelta(days=28)), text(p, "#planThat"))
    big = text(p, "#planBig")
    check("stay under: 10 lb in 4 weeks", ("STAY UNDER" in big.upper()) and (fmt(cal) + " kcal a day") in big and "at least 160 g protein" in big
          and "28 days, 2½ lb a week" in big, big)
    check("the number the owner asked for: 1,690", cal == 1690, str(cal))
    say = text(p, "#planSay")
    check("the working, and the 1% warning", say == "You burn about %s kcal a day. 10 lb is about 35,000 kcal, so 1,250 a day under that for 28 days. "
          "That’s faster than 1%% of your weight a week, which makes it hard to keep muscle." % fmt(r10(T)), say)
    kd = math.ceil(10 / 1.97 * 7); kc = r10(T - 35000.0 / kd)
    opt = text(p, "[data-plpick]")
    check("kinder on muscle: 1% a week, from whole days", ("Kinder on muscle: %s a day" % fmt(kc)) in opt and
          ("there by " + day_name(D0 + datetime.timedelta(days=kd))) in opt and "2 lb a week, 1% of your weight" in opt, opt)
    check("Use names the number", text(p, "#planUse") == "Use %s from today" % fmt(cal), text(p, "#planUse"))
    p.click("[data-plpick]"); p.wait_for_timeout(250)
    check("kinder tapped: the date is set and the big number is the button's",
          p.input_value("#plDate") == k(D0, kd) and (fmt(kc) + " kcal a day") in text(p, "#planBig") and "Date moved to" in bar(p),
          p.input_value("#plDate") + " | " + text(p, "#planBig") + " | " + bar(p))
    check("not past 1% any more: no warning, no offer", "1%" not in text(p, "#planSay") and not p.locator("[data-plpick]").count(), text(p, "#planSay"))
    check("date mode: that's says how long", text(p, "#planThat") == ("%d days" % kd if kd % 7 else "%d weeks" % (kd // 7)), text(p, "#planThat"))
    p.click('[data-plmode="weeks"]'); p.wait_for_timeout(200)
    check("back to weeks: the same plan in weeks", p.input_value("#plWeeks") == str(round(kd / 7.0, 1)), p.input_value("#plWeeks"))

    # ================= too fast =================
    typ(p, "#plWeeks", "2")
    need = r10(T - 2500)
    big = text(p, "#planBig")
    check("too fast: what it would need, and the floor", ("%s kcal a day" % fmt(need)) in big and "5 lb a week" in big and "under 1,500" in big, big)
    check("too fast: no Use", not p.locator("#planUse").count())
    soon = math.ceil(35000 / (T - 1500)); scal = r10(T - 35000.0 / soon)
    opts = p.eval_on_selector_all("[data-plpick]", "e=>e.map(x=>x.innerText)")
    check("too fast: two dates that work instead", text(p, "#planSay") == "Two dates that work instead:" and len(opts) == 2 and
          ("Soonest: %s a day" % fmt(scal)) in opts[0] and ("there about " + day_name(D0 + datetime.timedelta(days=soon))) in opts[0], str(opts))
    p.click("[data-plpick]"); p.wait_for_timeout(250)
    check("soonest tapped: the button's number, and Use is back",
          (fmt(scal) + " kcal a day") in text(p, "#planBig") and text(p, "#planUse") == "Use %s from today" % fmt(scal), text(p, "#planBig"))

    # ================= lose and down to follow each other =================
    p.click('[data-plmode="weeks"]'); p.wait_for_timeout(150)
    typ(p, "#plTo", "185")
    check("down to 185: lose 12", p.input_value("#plLose") == "12", p.input_value("#plLose"))
    typ(p, "#plLose", "10")
    check("lose 10: down to 187", p.input_value("#plTo") == "187", p.input_value("#plTo"))
    typ(p, "#plWeeks", "0.5")
    check("under a week: says so", text(p, "#planSay") == "Give it at least a week.", text(p, "#planSay"))

    # ================= the sheet as a phone =================
    typ(p, "#plWeeks", "4")
    sz = sizes(p, "#planSheet button")
    check("every button 44px and takes the tap", sz and all(x["h"] >= 44 and x["ok"] for x in sz), str([x for x in sz if x["h"] < 44 or not x["ok"]]))
    fs = sizes(p, "#planSheet input, #planSheet select")
    check("every box 16px or more", fs and all(x["fs"] >= 16 for x in fs), str(fs))

    # ================= Use, and Undo =================
    p.click("#planUse"); p.wait_for_timeout(300)
    s = saved(p)
    check("use: the target from today", s.get("goal") == {"cal": {"dir": "-", "v": cal}, "pro": {"dir": "+", "v": 160}} and
          s["days"][k(D0)]["goal"]["cal"]["v"] == cal, json.dumps(s.get("goal")))
    check("use: the plan kept", s.get("bwPlan") == {"from": k(D0), "by": k(D0, 28), "start": 197, "goal": 187, "cal": cal}, json.dumps(s.get("bwPlan")))
    check("use: the sheet goes and it says so", p.evaluate("()=>document.getElementById('planSheet').hidden") and
          bar(p) == "Plan set: %s a day until %s" % (fmt(cal), short(D0 + datetime.timedelta(days=28))), bar(p))
    card = text(p, "#bwPlan")
    check("card: the plan, and what it says before any weigh-ins", card.startswith("Plan: 187 lb by Sun, Jan 3 · 4 weeks left") and
          "Under 1,690 a day. After a few weigh-ins" in card, card)
    check("card: Change the plan", text(p, "#planOpen") == "Change the plan", text(p, "#planOpen"))
    p.click("#undoBtn"); p.wait_for_timeout(250)
    s = saved(p)
    check("undo: target and plan as they were", s.get("goal") == G and "bwPlan" not in s and s["days"][k(D0)]["goal"] == G,
          json.dumps([s.get("goal"), s.get("bwPlan")]))

    # Change the plan opens on it; Stop keeps the target.
    p.click("#planOpen"); p.wait_for_timeout(200); typ(p, "#plWeeks", "4"); p.click("#planUse"); p.wait_for_timeout(250)
    p.click("#planOpen"); p.wait_for_timeout(250)
    check("change: opens on the plan's date", p.input_value("#plDate") == k(D0, 28), p.input_value("#plDate"))
    p.click("#planStop"); p.wait_for_timeout(250)
    s = saved(p)
    check("stop: the plan goes, the target stays", "bwPlan" not in s and s["goal"]["cal"]["v"] == cal and "Stopped the plan" in bar(p), bar(p))
    p.click("#undoBtn"); p.wait_for_timeout(200)
    check("stop, undone: the plan is back", saved(p).get("bwPlan", {}).get("by") == k(D0, 28))

    # ================= someone else =================
    before = p.evaluate("()=>localStorage.getItem('iron-ledger-v1')")
    p.click("#planOpen"); p.wait_for_timeout(200)
    p.click("#planOther"); p.wait_for_timeout(200)
    check("someone else: nothing saved, said", "Nothing here is saved" in text(p, "#planBody"))
    for sel, v in [("#plAge", "30"), ("#plWt", "220"), ("#plFt", "6"), ("#plIn", "0"), ("#plLose", "6"), ("#plWeeks", "3")]:
        typ(p, sel, v)
    T2 = tdee(220, age=30, cm=72 * 2.54)
    big = text(p, "#planBig")
    check("the friend's 2 lb a week for 3 weeks", (fmt(r10(T2 - 1000)) + " kcal a day") in big and "2 lb a week for 3 weeks, down to 214 lb" in big, big)
    check("someone else: burn said, no warning at under 1%", text(p, "#planSay").startswith("Burns about %s kcal a day." % fmt(r10(T2))) and
          "1%" not in text(p, "#planSay"), text(p, "#planSay"))
    check("share button", text(p, "#planShare") == "Share these numbers")
    p.click('[data-plsex="f"]'); p.wait_for_timeout(150)
    T3 = tdee(220, age=30, cm=72 * 2.54, male=False)
    check("female: the other equation", (fmt(r10(T3 - 1000)) + " kcal a day") in text(p, "#planBig"), text(p, "#planBig"))
    p.click("#planBack"); p.wait_for_timeout(200)
    check("back to me", "From you" in text(p, "#planWho"))
    p.click("#planOther"); p.wait_for_timeout(150)
    check("someone else's boxes kept while the app is open", p.input_value("#plWt") == "220")
    p.click("#planBack"); p.click("#planClose"); p.wait_for_timeout(150)
    check("someone else: the log untouched", p.evaluate("()=>localStorage.getItem('iron-ledger-v1')") == before)
    p.context.close()

    # ================= what it needs first =================
    p = phone(D0)
    nos = store(D0, flat_log(D0)); nos["profile"] = {"name": "Tommy", "dob": "2000-03-14", "setup": True}
    open_with(p, nos, "log"); p.click("#planOpen"); p.wait_for_timeout(200)
    check("no gender or height: says what it needs, and where", "needs your gender, birth date and height" in text(p, "#planBody") and
          p.locator("#planProfile").count() == 1, text(p, "#planBody"))
    p.click("#planProfile"); p.wait_for_timeout(250)
    check("fill them in: opens the profile", p.evaluate("()=>!document.getElementById('profGate').hidden"))
    open_with(p, store(D0, {}), "log")
    check("no weigh-in: no way in yet", not p.locator("#planOpen").count())
    nog = store(D0, flat_log(D0)); del nog["bwGoal"]
    open_with(p, nog, "log")
    check("no goal weight: plan it by a date", text(p, "#planOpen") == "Plan it: lose weight by a date", text(p, "#planOpen"))
    p.click("#planOpen"); p.wait_for_timeout(200)
    check("no goal weight: lose starts empty", p.input_value("#plLose") == "")
    kgs = store(D0, flat_log(D0), bwUnit="kg")
    open_with(p, kgs, "log"); p.click("#planOpen"); p.wait_for_timeout(200)
    check("kilograms: the boxes are kg", p.input_value("#plLose") == str(round(10 * LB_KG, 1)) and "Lose · kg" in text(p, "#planBody"),
          p.input_value("#plLose"))
    p.context.close()

    # ================= two weeks in =================
    WS = [196.5, 196.2, 196.2, 196.1, 195.8, 195.3, 195.0, 194.2, 193.9, 193.6, 193.9, 193.4, 192.4, 192.1]
    def two_weeks(ws=WS, plan_cal=1690, **kw):
        days = flat_log(D0)
        for i, w in enumerate(ws):
            days[k(D0, i + 1)] = {"food": [], "lifts": [], "updated": 1, "goal": G, "bw": w}
        pl = {"from": k(D0), "by": k(D0, 28), "start": 197.0, "goal": 187.0, "cal": plan_cal}
        g = {"cal": {"dir": "-", "v": plan_cal}, "pro": {"dir": "+", "v": 160}}
        return store(D1, days, goal=g, bwPlan=pl, **kw)
    def fit(ws):
        pts = [(0, 197.0)] + [(i + 1, w) for i, w in enumerate(ws)]
        mx = sum(x for x, _ in pts) / len(pts); my = sum(y for _, y in pts) / len(pts)
        sl = sum((x - mx) * (y - my) for x, y in pts) / sum((x - mx) ** 2 for x, _ in pts)
        return my + sl * (14 - mx)
    now = fit(WS); B = tdee(now); togo = now - 187
    need = r10(B - togo * 3500 / 14)
    keep = math.ceil(togo * 3500 / (B - 1690))
    p = phone(D1)
    open_with(p, two_weeks(), "log")
    card = text(p, "#bwPlan")
    check("card two weeks in: on pace, the weigh-ins, the target that keeps the date",
          card.startswith("Plan: 187 lb by Sun, Jan 3 · 2 weeks left") and
          ("On pace you’d be at 192.0 today. Your weigh-ins since Dec 6 put you at %.1f (the trend line runs about a week behind). "
           "Under %s a day from here keeps the date." % (now, fmt(need))) in card, card + " | want %.2f %d" % (now, need))
    open_with(p, two_weeks(), "macros")
    ln = line(p)
    behind = now - 192.0
    want_head = "187 lb by Jan 3: %.1f lb behind" % behind
    check("macros line: behind, with Use and Move", ln and ln["head"] == want_head and
          ln["sub"] == "%s of 10 lb down by your weigh-ins, 2 weeks left. %s a day from here keeps the date, or move it to %s." %
          (str(float("%.1f" % (197 - now))).rstrip("0").rstrip("."), fmt(need), short(D1 + datetime.timedelta(days=keep))) and
          ln["btns"] == ["Use " + fmt(need), "Move to " + short(D1 + datetime.timedelta(days=keep)), "Got it"], str(ln))
    sz = sizes(p, ".dayline button")
    check("the line's three buttons take the tap", len(sz) == 3 and all(x["h"] >= 44 and x["ok"] for x in sz), str(sz))
    p.click("[data-useline]"); p.wait_for_timeout(250)
    s = saved(p)
    check("use: the target and the plan's number", s["goal"]["cal"]["v"] == need and s["bwPlan"]["cal"] == need and line(p) is None,
          json.dumps([s["goal"], s["bwPlan"]]))
    p.click("#undoBtn"); p.wait_for_timeout(250)
    s = saved(p)
    check("use, undone", s["goal"]["cal"]["v"] == 1690 and s["bwPlan"]["cal"] == 1690 and line(p) is not None, json.dumps(s["bwPlan"]))
    p.click("[data-moveplan]"); p.wait_for_timeout(250)
    s = saved(p)
    check("move: the plan's date, said with Undo", s["bwPlan"]["by"] == k(D1, keep) and bar(p) == "Plan moved to " + day_name(D1 + datetime.timedelta(days=keep)) and
          line(p) is None, json.dumps(s["bwPlan"]) + " | " + bar(p))
    p.click("#undoBtn"); p.wait_for_timeout(250)
    check("move, undone", saved(p)["bwPlan"]["by"] == k(D0, 28) and line(p) is not None)
    p.click("[data-gotline]"); p.wait_for_timeout(250)
    check("got it: quiet", line(p) is None)

    # on pace: the card says so, no line
    ahead = [197 - 0.45 * (i + 1) for i in range(14)]
    open_with(p, two_weeks(ahead), "macros")
    check("ahead of pace: no line", line(p) is None, str(line(p)))
    p.click('[data-tab="log"]'); p.wait_for_timeout(250)
    check("ahead of pace: keep under and be there early", "Keep under 1,690 and you’ll be there early, about" in text(p, "#bwPlan"), text(p, "#bwPlan"))
    # there already: gold
    there = [197 - 0.8 * (i + 1) for i in range(14)]
    open_with(p, two_weeks(there), "log")
    check("there: gold, with time to spare", "You got there: 187 lb" in text(p, "#bwPlan") and "2 weeks to spare" in text(p, "#bwPlan") and
          p.evaluate("()=>document.getElementById('bwPlan').classList.contains('is-met')") and text(p, "#planOpen") == "Plan again", text(p, "#bwPlan"))
    # one week in, few weigh-ins: still quiet on Macros
    open_with(p, two_weeks(WS[:3] + [None] * 0), "macros")
    check("too few weigh-ins: no line", line(p) is None, str(line(p)))
    # far behind: even the floor won't make it, so Move only
    slow = [197 - 0.05 * (i + 1) for i in range(14)]
    open_with(p, two_weeks(slow), "macros")
    ln = line(p)
    check("far behind: even 1,500 won't make it, Move only", ln and "Even 1,500 a day won’t make it: move it to" in ln["sub"] and
          len(ln["btns"]) == 2 and ln["btns"][0].startswith("Move to"), str(ln))
    p.context.close()

    # the plan ended a while ago: back to Plan it
    p = phone(datetime.date(2027, 1, 30))
    old = two_weeks(); old["days"] = flat_log(D0)
    open_with(p, old, "log")
    check("ended over two weeks ago: Plan it again", not p.locator("#bwPlan").count() and text(p, "#planOpen").startswith("Plan it"), text(p, "#planOpen"))
    p.context.close()

    # ================= a small phone =================
    p = phone(D0, 320, 568)
    open_with(p, store(D0, flat_log(D0)), "log"); p.click("#planOpen"); p.wait_for_timeout(200); typ(p, "#plWeeks", "2")
    wide = p.evaluate("()=>{const i=document.querySelector('#planSheet .sheet-inner');return i.scrollWidth<=i.clientWidth+1}")
    check("320px: the sheet fits", wide)
    sz = sizes(p, "#planSheet button")
    check("320px: every button takes the tap", all(x["h"] >= 44 and x["ok"] for x in sz), str([x for x in sz if not x["ok"] or x["h"] < 44]))
    p.context.close()

    check("no page errors", not errs, "; ".join(errs[:3]))
    b.close()

fails = [r for r in res if r[0] == "FAIL"]
for r in res:
    print(("  " if r[0] == "PASS" else "✕ ") + r[1] + ("" if r[0] == "PASS" else "  [" + str(r[2]) + "]"))
print("%d passed, %d FAILED" % (len(res) - len(fails), len(fails)))
sys.exit(1 if fails else 0)
