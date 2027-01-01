"""Pounds and kilograms (b127): one preference, and typing in either.

Asked for by the owner (2027-01-01): a kg/lb preference in Settings, and a
weight typed in the other one turning into the preference as it goes in. The
converter he also asked for waits for later, his call the same day.

  - Settings -> Weights is store.bwUnit, the one the Log's weight card and the
    profile already switched. Lifts, plates, totals, history and compare follow
    it. Switching changes what is shown, never what is saved.
  - lb / kg beside Today on a card says what its numbers are typed in, kept for
    that movement at that gym. The line under the row says what it comes to,
    the set is saved in pounds with the kilograms typed beside it (s.kg), and
    a card that reads 140 against 140 says Matched whichever way it was typed.
  - Lifts from before had no unit, so the first time the app is in kilograms
    with any in the log it asks, once, with Undo, and never guesses.
  - A backup from before that question is read the way it was answered.

Pinned to noon today, so midnight passing never moves a day.
"""
import answered   # every page has said 18 or older: tests/answered.py
from playwright.sync_api import sync_playwright
import os, sys, re, json, copy, datetime
d = os.getcwd().replace("\\", "/"); d = "/" + d if d[1:2] == ":" else d

SRC = open("mntl-dt.html", encoding="utf-8").read()
BUILD = re.search(r'var BUILD = "([^"]+)"', SRC).group(1)
TERMS = re.search(r'var TERMS = "([^"]+)"', SRC).group(1)
T0 = datetime.date.today()
def k(n): return (T0 + datetime.timedelta(days=n)).isoformat()
T = k(0)
CLOCK = """
 (() => {
   const REAL = Date;
   window.__off = new REAL(%d, %d, %d, 12).getTime() - REAL.now();
   class FD extends REAL { constructor(...a){ if(!a.length) super(REAL.now()+window.__off); else super(...a);} static now(){return REAL.now()+window.__off;} }
   window.Date = FD;
 })();
""" % (T0.year, T0.month - 1, T0.day)

G = {"cal": {"dir": "-", "v": 2270}, "pro": {"dir": "+", "v": 160}}
MOVES = {"push": ["Bench Press", "Chest Press Machine", "Fly"]}
GYMS = [{"id": "g1", "name": "Downtown", "tag": "DT"}, {"id": "g2", "name": "Apartment", "tag": "APT"}]
ME = {"name": "Tommy", "dob": "1992-03-14", "sex": "m", "ft": "5", "inch": "11", "act": "1.55", "aim": "-500", "setup": True}
uid = [0]
def S(w, r, **kw): return dict({"w": w, "r": r}, **kw)
def lift(mv, *sets):
    uid[0] += 1
    return {"id": "l%d" % uid[0], "cat": "push", "movement": mv, "sets": [dict(s) for s in sets]}
def on(*lifts, **kw): return dict({"food": [], "updated": 1, "goal": G, "gym": "g1", "cat": "push", "lifts": list(lifts)}, **kw)

def store(days=None, **kw):
    dd = days if days is not None else {
        k(-14): on(lift("Bench Press", S(180, 8), S(180, 8)), lift("Chest Press Machine", S(135, 10), S(135, 10))),
        k(-7): on(lift("Bench Press", S(185, 8), S(185, 7)), lift("Chest Press Machine", S(140, 10), S(140, 9)), bw=181.8, workoutMs=3300000),
        T: on(lift("Chest Press Machine"), lift("Bench Press"), bw=180.6)}
    s = {"v": 1, "build": BUILD, "adult": True, "terms": TERMS, "termsAt": 1, "region": "United States", "pantry": [],
         "moves": MOVES, "movesOwned": True, "goal": G, "days": copy.deepcopy(dd), "wrapPop": False,
         "profile": dict(ME), "lineGot": {}, "gyms": GYMS, "gymLast": "g1", "gymAsked": True, "seen": True}
    s.update(kw)
    return s

res = []
def check(n, ok, det=""): res.append((("PASS" if ok else "FAIL"), n, det))

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 402, "height": 874}, has_touch=True, is_mobile=True)
    ctx.add_init_script("delete window.claude;")
    ctx.add_init_script(CLOCK)
    p = ctx.new_page(); errs = []
    p.set_default_timeout(8000)
    p.on("pageerror", lambda e: errs.append(str(e)))
    URL = "file://" + d + "/mntl-dt.html"
    p.goto(URL)

    def ready():
        p.wait_for_function("()=>{const v=document.getElementById('view');return !!v&&v.children.length>0}")
        p.wait_for_timeout(120)
    def go(tab): p.click('[data-tab="%s"]' % tab); p.wait_for_timeout(150)
    def open_with(s, tab="gym"):
        p.evaluate("s=>{localStorage.clear(); localStorage.setItem('iron-ledger-v1',JSON.stringify(s))}", s)
        p.goto(URL); ready()
        if tab: go(tab)
    def sv(): return json.loads(p.evaluate("()=>localStorage.getItem('iron-ledger-v1')"))
    def txt(sel): return p.evaluate("s=>{const e=document.querySelector(s);return e?e.innerText.replace(/\\s+/g,' ').trim():null}", sel)
    def vis(sel): return p.evaluate("s=>{const e=document.querySelector(s);return !!e&&!e.hidden&&e.getClientRects().length>0}", sel)
    def card(mv): return p.evaluate("m=>[...document.querySelectorAll('.lift')].findIndex(c=>c.querySelector('h3').textContent.startsWith(m))", mv)
    def C(mv): return '.lift[data-li="%d"] ' % card(mv)
    def use(mv, u): p.click(C(mv) + '[data-typeunit="%s"]' % u); p.wait_for_timeout(120)
    def phs(mv): return p.evaluate("s=>[...document.querySelectorAll(s)].map(e=>e.placeholder)", C(mv) + ".trow.is-plan .tw")
    def put(mv, w=None, r=None):
        n = C(mv) + ".trow.is-next "
        if w is not None: p.fill(n + ".tw", w)
        if r is not None: p.fill(n + ".tr", r)
    def tick(mv): p.click(C(mv) + ".trow.is-next [data-logrow]"); p.wait_for_timeout(150)
    def sets(mv, day=T): return [x for l in sv()["days"][day]["lifts"] if l["movement"] == mv for x in l["sets"]]
    def bare(ss): return [{a: x[a] for a in x if a != "t"} for x in ss]
    def undo(): p.click("#undoBtn"); p.wait_for_timeout(150)
    def reach(sel):
        return p.evaluate("""s=>[...document.querySelectorAll(s)].filter(e=>e.getClientRects().length).map(e=>{
          e.scrollIntoView({block:'center'}); const r=e.getBoundingClientRect();
          const h=document.elementFromPoint(r.left+r.width/2, r.top+r.height/2);
          return {w:Math.round(r.width), h:Math.round(r.height), ok: !!h && (h===e || e.contains(h))};})""", sel)
    def big(sel, n):
        g = reach(sel); return len(g) == n and all(x["w"] >= 44 and x["h"] >= 44 and x["ok"] for x in g), str(g)

    # ================= someone in pounds who never touches it =================
    open_with(store())
    check("pounds: a card starts in lb, with no second number",
          p.get_attribute(C("Chest Press Machine") + '[data-typeunit="lb"]', "aria-pressed") == "true" and p.locator(".teq").count() == 1 and not vis(".lift .teq"), str(p.locator(".teq").count()))
    check("pounds: the grey numbers are last time's", phs("Chest Press Machine") == ["140", "140"], str(phs("Chest Press Machine")))
    tick("Chest Press Machine")
    check("pounds: a set is saved as it always was", bare(sets("Chest Press Machine")) == [{"w": 140, "r": 10}], str(sets("Chest Press Machine")))
    check("pounds: and nothing about units is saved with it", not [x for x in ("typeIn", "liftsIn", "bwUnit") if x in sv()], str(sorted(sv())))
    check("pounds: lb moved", txt(".sess-stats") == "2 movements · 1 set · 1,400 lb moved", txt(".sess-stats"))

    # ================= a machine marked in kilograms =================
    open_with(store())
    CP = "Chest Press Machine"
    ok, det = big(C(CP) + "[data-typeunit]", 2)
    check("switch: lb and kg are 44px and take the tap", ok, det)
    use(CP, "kg")
    check("switch: says what is typed and what is saved", txt(C(CP) + ".td-head") == "Today · typing in kg, saved in lb", txt(C(CP) + ".td-head"))
    check("switch: says so out loud, with the gym", txt("#undoLabel") == "Chest Press Machine is typed in kilograms at Downtown from now on", txt("#undoLabel"))
    check("switch: last time's numbers, in kilograms", phs(CP) == ["63.5", "63.5"], str(phs(CP)))
    check("switch: the grey number says what it is in pounds", txt(C(CP) + ".teq") == "63.5 kg = 140 lb", txt(C(CP) + ".teq"))
    check("switch: only that movement", phs("Bench Press") == ["185", "185"], str(phs("Bench Press")))
    put(CP, "65")
    check("typing: the pounds follow as it is typed", txt(C(CP) + ".teq") == "65 kg = 143.3 lb", txt(C(CP) + ".teq"))
    tick(CP)
    check("typing: saved in pounds, with the kilograms typed", bare(sets(CP)) == [{"w": 143.3, "r": 10, "kg": 65}], str(sets(CP)))
    row = txt(C(CP) + ".trow.is-logged")
    check("typing: the row reads in pounds, what was typed beside it, and Beat", "143.3×10" in row and "65 kg" in row and "Beat" in row.title(), row)
    check("typing: Beaten is in pounds", "143.3×10" in txt(C(CP) + ".beat") and "over 140×10" in txt(C(CP) + ".beat"), txt(C(CP) + ".beat"))
    put(CP, "67,5")
    check("comma: 67,5 is sixty-seven and a half", txt(C(CP) + ".teq") == "67.5 kg = 148.8 lb", txt(C(CP) + ".teq"))
    tick(CP)
    check("comma: and is saved as it", sets(CP)[1]["kg"] == 67.5 and sets(CP)[1]["w"] == 148.81, str(sets(CP)))
    p.goto(URL); ready(); go("gym")
    check("remembered: after closing the app", p.get_attribute(C(CP) + '[data-typeunit="kg"]', "aria-pressed") == "true")
    check("remembered: for this gym only", sv().get("typeIn") == {"g1": {CP: "kg"}}, str(sv().get("typeIn")))
    s = store(typeIn={"g1": {CP: "kg"}}); s["days"][T]["gym"] = "g2"; open_with(s)
    check("remembered: at the other gym the card is still in lb", p.get_attribute(C(CP) + '[data-typeunit="lb"]', "aria-pressed") == "true")
    s["days"][T]["gym"] = "g1"; open_with(s); use(CP, "lb")
    check("back to lb: nothing is kept", not sv().get("typeIn"), str(sv().get("typeIn")))

    open_with(store(typeIn={"g1": {CP: "kg"}})); tick(CP)
    row = txt(C(CP) + ".trow.is-logged")
    check("as last time: 63.5 kg ticked off against 140 lb is Matched, not Short", "140×10" in row and "Matched" in row.title(), row)
    open_with(store()); put(CP, "65"); use(CP, "kg")
    check("typed first, then kg: the number stays and is read as kilograms",
          p.input_value(C(CP) + ".trow.is-next .tw") == "65" and txt(C(CP) + ".teq") == "65 kg = 143.3 lb", txt(C(CP) + ".teq"))
    use("Bench Press", "kg"); put("Bench Press", "100")
    check("plates: a 20 kg bar and kilogram plates", "20 kg bar + 25 + 15 a side" in txt(C("Bench Press") + ".tbar"), txt(C("Bench Press") + ".tbar"))
    put("Bench Press", "100"); use("Bench Press", "lb")
    check("plates: back in pounds, as they were", "Bar + 25 + 2.5 a side" in txt(C("Bench Press") + ".tbar"), txt(C("Bench Press") + ".tbar"))
    use(CP, "kg"); put(CP, "0", "12"); tick(CP)
    check("no weight is still no weight", bare(sets(CP)) == [{"w": 0, "r": 12}], str(sets(CP)))

    # ================= changing a logged set =================
    s = store(); s["days"][T]["lifts"][0]["sets"] = [S(65, 10)]; open_with(s)
    p.click(C(CP) + "[data-set]"); p.wait_for_timeout(150)
    check("sheet: opens in what it was typed in", txt("#seWLab").lower() == "weight · lb" and p.input_value("#seW") == "65" and not vis("#seEq"), txt("#seWLab"))
    ok, det = big("#seUnit button", 2); check("sheet: lb and kg are 44px and take the tap", ok, det)
    p.click('[data-seunit="kg"]'); p.wait_for_timeout(100)
    check("sheet: kg keeps the number and says the pounds", p.input_value("#seW") == "65" and txt("#seEq") == "65 kg = 143.3 lb", txt("#seEq"))
    p.click("#seSave"); p.wait_for_timeout(150)
    check("sheet: saved", bare(sets(CP)) == [{"w": 143.3, "r": 10, "kg": 65}] and txt("#undoLabel") == "Changed to 143.3×10", str(sets(CP)))
    p.click(C(CP) + "[data-set]"); p.wait_for_timeout(150)
    check("sheet: and opens in kilograms next time", txt("#seWLab").lower() == "weight · kg" and p.input_value("#seW") == "65")
    p.click("#seCancel"); p.wait_for_timeout(100); undo()
    check("sheet: undo puts the pounds back", bare(sets(CP)) == [{"w": 65, "r": 10}], str(sets(CP)))

    # ================= the setting, and lifts from before =================
    base = store(); open_with(base); days0 = sv()["days"]
    p.click("#setBtn"); p.wait_for_timeout(150)
    ok, det = big("#setUnits button", 2); check("Settings: both choices are 44px and take the tap", ok, det)
    check("Settings: starts in pounds", p.get_attribute('[data-pick-unit="lb"]', "aria-pressed") == "true")
    p.click('[data-pick-unit="kg"]'); p.wait_for_timeout(200)
    check("asks: the first time, with lifts in the log", vis("#liftAskSheet") and "Bench Press" in txt("#laEgs") and "185×8" in txt("#laEgs"), txt("#laEgs"))
    ok, det = big("#laLb, #laKg", 2); check("asks: both answers are 44px and take the tap", ok, det)
    p.mouse.click(200, 20); p.wait_for_timeout(120)
    check("asks: only an answer closes it", vis("#liftAskSheet"))
    p.click("#laLb"); p.wait_for_timeout(200)
    check("pounds: closes, and nothing logged has changed", not vis("#liftAskSheet") and sv()["days"] == days0 and sv()["liftsIn"] == "lb")
    check("Settings: now in kilograms", p.get_attribute('[data-pick-unit="kg"]', "aria-pressed") == "true" and "81.9 kg" in txt("#setWho"), txt("#setWho"))
    p.click("#setDone"); p.wait_for_timeout(120)
    check("says what the answer was", txt("#undoLabel") == "Your lifts so far are in pounds", txt("#undoLabel"))
    check("kg: cards start in kg, with no second number", phs("Bench Press") == ["83.9", "83.9"] and not vis(C("Bench Press") + ".teq"), str(phs("Bench Press")))
    check("kg: last time and To beat", "Set 1 · 83.9×8" in txt(C("Bench Press") + ".lastbox") and "To beat · 83.9×8" in txt(C("Bench Press") + ".lastbox"), txt(C("Bench Press") + ".lastbox"))
    check("kg: moved", txt(".sess-stats").endswith("kg moved"), txt(".sess-stats"))
    p.click(C("Bench Press") + "[data-hist]"); p.wait_for_timeout(200)
    h = txt("#histBody")
    check("kg: history, its change and its rule", "Best 83.9×8" in h and "Up 2.3 kg in 7 days" in h, h[:220])
    p.click("#histDone"); p.wait_for_timeout(100)
    use("Bench Press", "lb")
    check("kg: a machine marked in pounds", phs("Bench Press") == ["185", "185"] and txt(C("Bench Press") + ".teq") == "185 lb = 83.9 kg", str(phs("Bench Press")))
    check("kg: on a pound bar, which says so", "45 lb bar + 45 + 25 a side" in txt(C("Bench Press") + ".tbar"), txt(C("Bench Press") + ".tbar"))
    tick("Bench Press"); row = txt(C("Bench Press") + ".trow.is-logged")
    check("kg: logged in kilograms, the pounds typed beside it, Matched", "83.9×8" in row and "185 lb" in row and "Matched" in row.title(), row)
    check("kg: the log keeps the pounds", bare(sets("Bench Press")) == [{"w": 185, "r": 8}], str(sets("Bench Press")))
    go("log")
    check("kg: the Log's year and Your lifts", "kg moved" in txt("#view").lower() and "▲ 2.3 kg" in txt("#liftsCard"), txt("#liftsCard"))
    p.click('[data-bwunit="lb"]'); p.wait_for_timeout(150)
    check("one switch: the Log's weight card changes the lifts too", sv()["bwUnit"] == "lb" and "lb moved" in txt("#view").lower() and "185×8" in txt("#liftsCard"), txt("#liftsCard"))
    check("and says so", txt("#undoLabel") == "Weights now show in pounds: lifts, plates and body weight", txt("#undoLabel"))
    after = sv()["days"]
    check("there and back: not one logged number has moved", all(after[x] == days0[x] for x in (k(-14), k(-7))))
    p.click('[data-bwunit="kg"]'); p.wait_for_timeout(150)
    check("asked once: never again", not vis("#liftAskSheet"))

    # typed in kilograms all along, under a box that said lb
    s = store({k(-7): on(lift("Bench Press", S(82.5, 8), S(0, 12))), T: on(lift("Bench Press"))}, bwUnit="kg")
    open_with(s, None)
    check("already in kg: asked on opening", vis("#liftAskSheet"))
    p.click("#laKg"); p.wait_for_timeout(200); go("gym")
    check("kilograms: the numbers stay as typed", bare(sets("Bench Press", k(-7))) == [{"w": 181.88, "r": 8, "kg": 82.5}, {"w": 0, "r": 12}] and "Set 1 · 82.5×8" in txt(".lastbox"), txt(".lastbox"))
    check("kilograms: the day is newer, so a copy of it cannot win", sv()["days"][k(-7)]["updated"] > 1)
    s = store({k(-7): on(lift("Bench Press", S(82.5, 8))), T: on(lift("Bench Press"))}, bwUnit="kg")
    open_with(s, None); p.click("#laKg"); p.wait_for_timeout(200); undo()
    check("kilograms: undo puts it back, and asks again", sets("Bench Press", k(-7)) == [{"w": 82.5, "r": 8}] and vis("#liftAskSheet"), str(sets("Bench Press", k(-7))))
    open_with(store({T: on(lift("Bench Press"))}, bwUnit="kg", typeIn={"g1": {"Bench Press": "lb"}}))
    check("new in kg, nothing logged: not asked", not vis("#liftAskSheet"))
    put("Bench Press", "135", "8"); tick("Bench Press"); p.goto(URL); ready()
    check("new in kg, then a set in pounds: still not asked", not vis("#liftAskSheet") and sv()["liftsIn"] == "lb")

    # ================= the owner's rate, in kilograms =================
    def pair(a, c, **kw):
        open_with(store({k(-7): on(lift("Fly", a)), T: on(lift("Fly", c))}, bwUnit="kg", liftsIn="lb", **kw))
        return txt(C("Fly") + ".trow.is-logged").title()
    def KG(v, r): return S(round(v / 0.45359237, 2), r, kg=v)
    check("2.5 kg is a rep: 100×7 is 97.5×8", "Matched" in pair(KG(97.5, 8), KG(100, 7)))
    check("2.5 kg is a rep: 100×8 beats it", "Beat" in pair(KG(97.5, 8), KG(100, 8)))
    days = {k(-7): on(lift("Fly", KG(80, 10), KG(80, 10))), T: on(lift("Fly", KG(82.5, 10), KG(82.5, 10)), gymLocked=True, workoutMs=3000000)}
    open_with(store(days, bwUnit="kg", liftsIn="lb"))
    check("day complete: kg volume", "1,650 kg volume" in txt("#view"), "")
    p.click("#openCompare"); p.wait_for_timeout(200); c = txt("#cmpBody")
    check("compare: in kilograms, halves kept", "Top weight · kg 80 → 82.5 ▲ 2.5" in c and "Volume · kg 1,600 → 1,650 ▲ 50" in c, c[:400])
    p.click("#cmpDone")

    # a Beginner's time to go up, in real steps
    def up(mv, st, **kw):
        s = store({k(-7): on(lift(mv, st, st, st, st)), T: on(lift(mv))}, liftsIn="lb", **kw)
        s["profile"]["mode"] = "beginner"; s["moves"] = {"push": [mv]}; open_with(s)
        return txt(".bc-up") or "", phs(mv)
    t, ph = up("Back Squat", KG(60, 20), bwUnit="kg")
    check("go up: 5 kg on a barbell for the legs", "at 60 kg." in t and "go up to 65 kg" in t and ph[0] == "65", (t, ph))
    t, ph = up("Lat Pulldown", KG(40, 20), bwUnit="kg")
    check("go up: 2.5 kg on the rest", "go up to 42.5 kg" in t and ph[0] == "42.5", (t, ph))
    t, ph = up("Lat Pulldown", S(140, 20), typeIn={"g1": {"Lat Pulldown": "kg"}})
    check("go up: pounds on a kilogram stack land on a real step", "at 63.5 kg." in t and "go up to 65 kg" in t and ph[0] == "65", (t, ph))
    t, ph = up("Lat Pulldown", S(100, 20))
    check("go up: in pounds, as it was", "at 100 lb." in t and "go up to 105 lb" in t and ph[0] == "105", (t, ph))

    # ================= backups =================
    def restore(onto, backup):
        open_with(onto, None); p.click("#backupBtn"); p.wait_for_timeout(150)
        p.fill("#backupText", json.dumps(backup)); p.click("#restoreBtn"); p.wait_for_timeout(300)
        return sv()
    old = store({k(-30): on(lift("Fly", S(50, 10)))}); old.pop("build")
    def fly(s): return bare(s["days"][k(-30)]["lifts"][0]["sets"])
    mine = {k(-7): on(lift("Fly", KG(55, 10))), T: on(lift("Fly"))}
    got = restore(store(mine, bwUnit="kg", liftsIn="kg"), old)
    check("old backup, lifts were kilograms: it comes in as kilograms", fly(got) == [{"w": 110.23, "r": 10, "kg": 50}], str(fly(got)))
    got = restore(store(mine, bwUnit="kg", liftsIn="lb"), old)
    check("old backup, lifts were pounds: it comes in as pounds", fly(got) == [{"w": 50, "r": 10}], str(fly(got)))
    got = restore(store(mine, bwUnit="kg", liftsIn="kg"), dict(old, liftsIn="kg"))
    check("a backup that knows its units is left alone", fly(got) == [{"w": 50, "r": 10}], str(fly(got)))
    got = restore(store({}), dict(old, liftsIn="kg", bwUnit="kg", typeIn={"g1": {"Fly": "lb"}}))
    check("a new phone takes the setting, the answer and the machines", (got["bwUnit"], got["liftsIn"], got["typeIn"]) == ("kg", "kg", {"g1": {"Fly": "lb"}}) and not vis("#liftAskSheet"), str((got.get("bwUnit"), got.get("liftsIn"), got.get("typeIn"))))
    got = restore(store({}, bwUnit="kg", liftsIn="lb"), old)
    check("a new phone in kg, never really asked: an old backup's lifts are asked about", vis("#liftAskSheet") and "Fly" in txt("#laEgs") and fly(got) == [{"w": 50, "r": 10}], str(got.get("liftsIn")))
    p.click("#laKg"); p.wait_for_timeout(200)
    check("and the answer is kept", fly(sv()) == [{"w": 110.23, "r": 10, "kg": 50}] and sv()["liftsIn"] == "kg", str(fly(sv())))
    got = restore(store(mine, typeIn={"g1": {"Fly": "kg"}}), dict(old, typeIn={"g1": {"Fly": "lb", "Dip": "kg"}}))
    check("this phone's own machines stay", got["typeIn"] == {"g1": {"Fly": "kg", "Dip": "kg"}}, str(got["typeIn"]))

    # ================= a small phone =================
    p.set_viewport_size({"width": 320, "height": 640})
    s = store(typeIn={"g1": {"Bench Press": "kg"}})
    s["days"][T]["lifts"] = [lift("Bench Press", KG(107.75, 12) | {"tech": "restpause"})]
    open_with(s)
    fit = p.evaluate("()=>{const e=document.querySelector('.tset');return [e.scrollWidth<=e.clientWidth, e.scrollHeight<=e.clientHeight, document.documentElement.scrollWidth<=innerWidth]}")
    check("320px: a set with what was typed and how it was done is not cut off", fit == [True, True, True], str(fit))
    ok, det = big("[data-typeunit]", 2); check("320px: the switch still takes the tap", ok, det)

    check("no page errors", not errs, "; ".join(errs[:3]))
    b.close()

fails = [r for r in res if r[0] == "FAIL"]
for r in res:
    print(("  " if r[0] == "PASS" else "✕ ") + r[1] + ("" if r[0] == "PASS" else "  [" + str(r[2]) + "]"))
print("%d passed, %d FAILED" % (len(res) - len(fails), len(fails)))
sys.exit(1 if fails else 0)
