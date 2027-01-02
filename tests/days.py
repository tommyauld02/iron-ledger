import answered   # every page has said 18 or older: tests/answered.py
import logways   # Macros' ways in are on the plate's sheet: tests/logways.py
import gymways    # the Gym's bottom bar opens its boxes: tests/gymways.py
from playwright.sync_api import sync_playwright
import os, json, datetime
d=os.getcwd().replace("\\","/"); d="/"+d if d[1:2]==":" else d
G={"cal":{"dir":"-","v":2000},"pro":{"dir":"+","v":150}}
res=[]
def ck(n,ok,det=""): res.append((("PASS" if ok else "FAIL"),n,det))

# The first three days of January look back into last year, which the Log's
# year does not show: the calendar checks failed on 1 January 2027 with nothing
# wrong. On those days the suite runs as if it were the week before.
_t = datetime.date.today()
SHIFT = -5*86400000 if (_t - datetime.timedelta(days=3)).year != _t.year else 0
CLOCK = """
 const REAL = Date; const SHIFT = """ + str(SHIFT) + """; let off = %d + SHIFT;
 window.__setOffsetDays = n => { off = n*86400000 + SHIFT; };
 class FD extends REAL { constructor(...a){ if(!a.length) super(REAL.now()+off); else super(...a);} static now(){return REAL.now()+off;} }
 window.Date = FD;
"""

def resume(p):
    """background then foreground, the way iOS suspends and restores a home-screen app"""
    p.evaluate("""()=>{Object.defineProperty(document,'hidden',{value:true,configurable:true});
                      document.dispatchEvent(new Event('visibilitychange'));}""")
    p.wait_for_timeout(120)
    p.evaluate("""()=>{Object.defineProperty(document,'hidden',{value:false,configurable:true});
                      document.dispatchEvent(new Event('visibilitychange'));}""")
    p.wait_for_timeout(500)
    # A jump that crosses the start of a week brings up the week wrap-up
    # (b104), which is weekwrap's business. Put away, the suite runs the same
    # on every weekday: from b104 to b108 it failed whenever its three days
    # crossed a Sunday (CI on Monday 2026-11-23), with the wrap-up over the tabs.
    if p.locator("#wrapDone").count() and p.locator("#wrapDone").is_visible():
        p.click("#wrapDone"); p.wait_for_timeout(200)

def keys(p): return p.evaluate("()=>Object.keys(JSON.parse(localStorage.getItem('iron-ledger-v1')).days).sort()")
def saved_days(p): return p.evaluate("()=>JSON.parse(localStorage.getItem('iron-ledger-v1')).days")
def logged(d):
    """what was logged and the goal it was judged against; a clock left
    running is stopped on waking (docs/gym.md, A forgotten clock), so not that"""
    return {k: (d or {}).get(k) for k in ("food", "lifts", "goal")}
def has_entries(d): return bool(d.get("food") or d.get("lifts") or d.get("cardio") or d.get("bw") or d.get("water"))


def add_movement(pg, name, wait=350):
    gymways.move(pg)
    have = pg.eval_on_selector_all("#mSel option", "e=>e.map(o=>o.value)")
    if name in have: pg.select_option("#mSel", name)
    else: pg.select_option("#mSel", "__new"); pg.fill("#mNew", name)
    pg.click("#addLift"); pg.wait_for_timeout(wait)
def way(p, w):
    """Open one of the ways in under the checklist; they start folded."""
    logways.open_way(p, w)


with sync_playwright() as pw:
    b=pw.chromium.launch()

    # ---- open 3 days ago, then walk forward one day at a time ----
    ctx=b.new_context(viewport={"width":393,"height":852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("delete window.claude;")
    ctx.add_init_script(CLOCK % (-3*86400000))
    p=ctx.new_page(); errs=[]
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto("file://"+d+"/mntl-dt.html"); p.wait_for_timeout(900)
    day0=p.text_content("#dateFull")

    # log food + a workout on day 0
    way(p, "numbers"); p.fill("#fCal","1800"); p.fill("#fPro","160"); p.fill("#fNote","Full day")
    p.click("#addFood"); p.wait_for_timeout(400)
    p.click('.tabs button[data-tab="gym"]'); p.wait_for_timeout(400)
    add_movement(p, "Barbell Row")
    p.fill(".lift .trow.is-next .tw","135"); p.fill(".lift .trow.is-next .tr","10")
    p.click(".lift .trow.is-next .tlog"); p.wait_for_timeout(350)
    p.click('.tabs button[data-tab="macros"]'); p.wait_for_timeout(350)
    k0=keys(p)
    before0=logged(saved_days(p)[k0[0]])
    ck("day 0: logged", len(k0)==1, k0[0])

    # ---- midnight passes, app resumes ----
    p.evaluate("()=>window.__setOffsetDays(-2)"); resume(p)
    day1=p.text_content("#dateFull")
    ck("rollover: date advances", day1!=day0, "%s -> %s" % (day0.strip(), day1.strip()))
    ck("rollover: new day starts empty", p.eval_on_selector_all(".t-row","e=>e.length")==0)
    ck("rollover: 'back to today' hidden", p.evaluate("()=>document.getElementById('todayBtn').hidden"))
    # Yesterday's record exactly as it was, and nothing logged anywhere else.
    # Not a count of days: an empty record for today is written whenever
    # something saves on waking, such as the week wrap-up when the jump
    # crosses into a new week. That made this fail at some hours on some
    # weekdays (CI, Tuesday 2026-12-08 21:00 UTC) with nothing wrong.
    sd=saved_days(p); others=[k for k in sd if k!=k0[0] and has_entries(sd[k])]
    ck("rollover: yesterday untouched", logged(sd.get(k0[0]))==before0 and not others, " + ".join(sorted(sd)))

    way(p, "numbers"); p.fill("#fCal","2400"); p.fill("#fPro","120"); p.fill("#fNote","Over day")
    p.click("#addFood"); p.wait_for_timeout(400)
    k1=keys(p)
    ck("rollover: logs to the NEW day", len(k1)==2 and k1[1]!=k1[0], " + ".join(k1))

    # ---- last-session lookup must reach back across the day boundary ----
    p.click('.tabs button[data-tab="gym"]'); p.wait_for_timeout(400)
    add_movement(p, "Barbell Row", wait=400)
    last=p.eval_on_selector(".lift .lastbox","e=>e.textContent")
    ck("rollover: last-session crosses days", "135" in last and "10" in last, last.strip())
    p.click('.tabs button[data-tab="macros"]'); p.wait_for_timeout(300)

    # ---- goal changed today must NOT rewrite yesterday's verdict ----
    p.click("#openGoal"); p.wait_for_timeout(300)
    p.fill("#gCal","3000"); p.click("#saveGoal"); p.wait_for_timeout(400)
    store=p.evaluate("()=>JSON.parse(localStorage.getItem('iron-ledger-v1'))")
    ck("rollover: yesterday keeps its own target",
       store["days"][k1[0]]["goal"]["cal"]["v"]==2000 and store["days"][k1[1]]["goal"]["cal"]["v"]==3000,
       "%s=%s, %s=%s" % (k1[0], store["days"][k1[0]]["goal"]["cal"]["v"], k1[1], store["days"][k1[1]]["goal"]["cal"]["v"]))

    # ---- skip two days entirely (app closed over a weekend) ----
    p.evaluate("()=>window.__setOffsetDays(0)"); resume(p)
    ck("gap: jumps straight to today", p.evaluate("()=>document.getElementById('todayBtn').hidden"))
    # The days with something in them. A new week's first look saves the log
    # (the wrap-up's wrapSeen), and with it the empty day render() made for
    # today: harmless, a day nobody logged, so it is not counted here.
    logged=p.evaluate("()=>{const d=JSON.parse(localStorage.getItem('iron-ledger-v1')).days;return Object.keys(d).filter(k=>(d[k].food||[]).length||(d[k].lifts||[]).length).sort()}")
    ck("gap: today empty, history intact", p.eval_on_selector_all(".t-row","e=>e.length")==0 and logged==k1, str(logged))

    # ---- calendar reflects all of it ----
    p.click('.tabs button[data-tab="log"]'); p.wait_for_timeout(600)
    hit=p.eval_on_selector_all(".cal-cell.hit","e=>e.length")
    miss=p.eval_on_selector_all(".cal-cell.miss","e=>e.length")
    today_ring=p.eval_on_selector_all(".cal-cell.is-today","e=>e.length")
    ck("calendar: one hit + one miss", hit==1 and miss==1, "hit=%d miss=%d"%(hit,miss))
    ck("calendar: exactly one today ring", today_ring==1)
    stats=p.eval_on_selector_all(".yearstats b","e=>e.map(x=>x.textContent)")
    ck("calendar: stats count both gym days", stats[0]=="2", "stats=%s"%(" | ".join(stats)))
    ctx.close()

    # ---- viewing a PAST day when midnight hits: cursor must stay put ----
    ctx=b.new_context(viewport={"width":393,"height":852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("delete window.claude;"); ctx.add_init_script(CLOCK % 0)
    p=ctx.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto("file://"+d+"/mntl-dt.html"); p.wait_for_timeout(800)
    p.click("#prevDay"); p.click("#prevDay"); p.wait_for_timeout(400)
    viewing=p.text_content("#dateFull")
    p.evaluate("()=>window.__setOffsetDays(1)"); resume(p)
    ck("rollover while browsing history: stays on that day", p.text_content("#dateFull")==viewing, viewing.strip())
    ck("rollover while browsing: 'back to today' offered", p.evaluate("()=>!document.getElementById('todayBtn').hidden"))
    ctx.close()

    # ---- month and year boundaries ----
    for label, iso in [("month boundary (Sep30->Oct1)","2026-09-30T22:00:00"),
                       ("year boundary (Dec31->Jan1)","2026-12-31T22:00:00")]:
        ctx=b.new_context(viewport={"width":393,"height":852}, has_touch=True, is_mobile=True)
        ctx.add_init_script("delete window.claude;")
        ctx.add_init_script("""
          const REAL=Date; let base=new REAL('%s').getTime(); let off=0;
          window.__jump=ms=>{off=ms;};
          class FD extends REAL{constructor(...a){if(!a.length)super(base+off);else super(...a);}static now(){return base+off;}}
          window.Date=FD;""" % iso)
        p=ctx.new_page(); p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto("file://"+d+"/mntl-dt.html"); p.wait_for_timeout(800)
        before=p.text_content("#dateFull")
        way(p, "numbers"); p.fill("#fCal","500"); p.fill("#fPro","40"); p.fill("#fNote","Before midnight")
        p.click("#addFood"); p.wait_for_timeout(400)
        p.evaluate("()=>window.__jump(4*3600*1000)"); resume(p)
        after=p.text_content("#dateFull")
        way(p, "numbers"); p.fill("#fCal","600"); p.fill("#fPro","50"); p.fill("#fNote","After midnight")
        p.click("#addFood"); p.wait_for_timeout(400)
        ks=keys(p)
        ck(label, len(ks)==2 and after!=before, "%s -> %s (%s)" % (before.strip(), after.strip(), " + ".join(ks)))
        if "year" in label:
            p.click('.tabs button[data-tab="log"]'); p.wait_for_timeout(600)
            ck("year boundary: calendar opens on the new year",
               p.text_content(".yearnav .y")=="2027", "showing "+p.text_content(".yearnav .y"))
            p.click("#prevYear"); p.wait_for_timeout(500)
            ck("year boundary: previous year still reachable",
               p.eval_on_selector_all(".cal-cell.hit, .cal-cell.miss","e=>e.length")>=1)
        ctx.close()

    # ---- a workout clock still running when midnight passes ----
    # Nobody locks in the day from the car park. The clock has to stop on the
    # day it started on, and a clock left running all night has to not become
    # a fourteen hour session on the calendar.
    NEARMIDNIGHT = """
     const REAL = Date;
     const n0 = new REAL();
     const target = new REAL(n0.getFullYear(), n0.getMonth(), n0.getDate(), 23, 58, 0);
     let off = target.getTime() - n0.getTime();
     window.__bump = ms => { off += ms; };
     class FD extends REAL { constructor(...a){ if(!a.length) super(REAL.now()+off); else super(...a);} static now(){return REAL.now()+off;} }
     window.Date = FD;
    """
    for label, jump, expect in (("a session that runs past midnight", 4*60000, True),
                                ("a clock left running all night", 7*3600*1000, False)):
        ctx=b.new_context(viewport={"width":393,"height":852}, has_touch=True, is_mobile=True)
        ctx.add_init_script("delete window.claude;")
        ctx.add_init_script(NEARMIDNIGHT)
        p=ctx.new_page()
        p.on("pageerror", lambda e: errs.append(str(e)))
        p.goto("file://"+d+"/mntl-dt.html"); p.wait_for_timeout(900)
        p.click('.tabs button[data-tab="gym"]'); p.wait_for_timeout(450)
        add_movement(p, "Barbell Row")
        # Start first: a set logged first now starts the clock by itself, and
        # this is about what midnight does to a clock, however it started
        p.click("#startWorkout"); p.wait_for_timeout(500)
        p.fill(".lift .trow.is-next .tw","135"); p.fill(".lift .trow.is-next .tr","10")
        p.click(".lift .trow.is-next .tlog"); p.wait_for_timeout(350)
        started=keys(p)[0]
        p.evaluate("ms=>window.__bump(ms)", jump); resume(p)
        rec=p.evaluate("k=>JSON.parse(localStorage.getItem('iron-ledger-v1')).days[k]", started)
        ck("midnight: %s stops the clock" % label, "workoutStart" not in rec,
           "workoutStart=%s" % rec.get("workoutStart"))
        ck("midnight: %s is %s" % (label, "banked" if expect else "dropped, not invented"),
           bool(rec.get("workoutMs")) == expect, "workoutMs=%s" % rec.get("workoutMs"))
        ck("midnight: %s leaves the lifts alone" % label, len(rec.get("lifts") or [])==1)
        ck("midnight: today gets a clean clock",
           p.evaluate("()=>!!document.getElementById('startWorkout') && !document.getElementById('workoutClock')"))
        ctx.close()

    for st,n,det in res: print("%-6s %-46s %s" % (st,n,det))
    f=[r for r in res if r[0]=="FAIL"]
    print("\n%d passed, %d FAILED" % (len(res)-len(f), len(f)))
    print("pageerrors:", errs if errs else "none")
    b.close()

    # A suite that prints FAIL and exits 0 cannot gate anything — verify.sh
    # says ALL SUITES PASSED and CI deploys anyway. Page errors count too: a
    # thrown exception is what leaves the buttons after it dead and silent.
    _bad = sum(1 for r in res if r[0] == "FAIL")
    raise SystemExit(1 if (_bad or errs) else 0)
