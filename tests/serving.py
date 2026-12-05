"""Servings eaten, on Log numbers (b110; docs/food.md, *One serving's numbers,
times how many*).

One serving's numbers and a count go in as the total, with the count in the
row's name; blank is one serving and changes nothing; a count that can't be
read is said and logs nothing. Run as a phone.
"""
import answered   # every page has said 18 or older: tests/answered.py
import logways    # Macros' ways in are on the plate's sheet: tests/logways.py
from playwright.sync_api import sync_playwright
import os, json, sys

d = os.getcwd().replace("\\", "/"); d = "/" + d if d[1:2] == ":" else d
res = []
def check(n, ok, det=""): res.append((("PASS" if ok else "FAIL"), n, str(det)))

ROWS = """()=>{const s=JSON.parse(localStorage.getItem('iron-ledger-v1'));
  const out=[];for(const k in s.days){for(const r of (s.days[k].food||[])){out.push(r);}}return out;}"""

def fresh(p):
    p.evaluate("()=>localStorage.removeItem('iron-ledger-v1')")
    p.reload(); p.wait_for_timeout(800)

def add(p, cal, pro, serv, note):
    logways.open_way(p, "numbers")
    p.fill("#fCal", cal); p.fill("#fPro", pro)
    p.fill("#fServ", serv); p.fill("#fNote", note)

with sync_playwright() as pw:
    b = pw.chromium.launch()
    ctx = b.new_context(viewport={"width": 393, "height": 852}, has_touch=True, is_mobile=True)
    ctx.add_init_script("delete window.claude;")
    p = ctx.new_page(); errs = []
    p.on("pageerror", lambda e: errs.append(str(e)))
    p.goto("file://" + d + "/mntl-dt.html"); p.wait_for_timeout(900)

    # ---- the owner's example: bacon, 40 kcal and 6 g a slice, 3.5 slices ----
    add(p, "40", "6", "3.5", "Bacon")
    line = p.text_content("#fServOut")
    check("the line shows the sum before Add", "140 kcal" in line and "21 g" in line, line)
    check("the labels say the numbers are each",
          p.text_content('label[for="fCal"]') == "Calories · each" and
          p.text_content('label[for="fPro"]') == "Protein · g each")
    p.click("#addFood"); p.wait_for_timeout(400)
    rows = p.evaluate(ROWS)
    check("it logs 140 / 21", len(rows) == 1 and rows[0]["cal"] == 140 and rows[0]["pro"] == 21, rows)
    check("the count stays in the name", rows and rows[0]["note"] == "Bacon · 3.5 servings", rows)
    flash = p.text_content("#view")
    check("it says what went in", "Added Bacon · 3.5 servings · 140 kcal · 21 g" in flash)
    check("the day's list shows the total", "140" in p.inner_text(".tchart"))

    # ---- blank is one serving, exactly as before ----
    fresh(p)
    add(p, "250", "20", "", "Bar")
    check("blank: the labels are plain",
          p.text_content('label[for="fCal"]') == "Calories" and p.text_content('label[for="fPro"]') == "Protein · g")
    p.click("#addFood"); p.wait_for_timeout(400)
    rows = p.evaluate(ROWS)
    check("blank: logs the numbers as typed, name untouched",
          len(rows) == 1 and rows[0]["cal"] == 250 and rows[0]["pro"] == 20 and rows[0]["note"] == "Bar", rows)

    # ---- fractions, and no name ----
    fresh(p)
    add(p, "100", "7", "3 1/2", "")
    p.click("#addFood"); p.wait_for_timeout(400)
    rows = p.evaluate(ROWS)
    check("3 1/2 reads as 3.5, and with no name the count is the name",
          len(rows) == 1 and rows[0]["cal"] == 350 and rows[0]["pro"] == 24.5 and rows[0]["note"] == "3.5 servings", rows)

    fresh(p)
    add(p, "90", "3", "½", "Egg white")
    p.focus("#fServ"); p.keyboard.press("Enter"); p.wait_for_timeout(400)
    rows = p.evaluate(ROWS)
    check("½, and Enter in the servings box adds",
          len(rows) == 1 and rows[0]["cal"] == 45 and rows[0]["pro"] == 1.5, rows)

    # ---- a count that can't be read logs nothing and says so ----
    fresh(p)
    add(p, "40", "6", "abc", "Bacon")
    p.click("#addFood"); p.wait_for_timeout(400)
    rows = p.evaluate(ROWS) if p.evaluate("()=>!!localStorage.getItem('iron-ledger-v1')") else []
    bad = p.evaluate("()=>{const o=document.getElementById('fServOut');return {t:o.textContent,bad:o.classList.contains('is-bad')}}")
    check("an unreadable count logs nothing", len(rows) == 0, rows)
    check("and says so on the line", bad["bad"] and "can’t be read" in bad["t"], bad)
    check("the typed numbers stay", p.input_value("#fCal") == "40" and p.input_value("#fServ") == "abc")

    # ---- carbs and fat multiply too ----
    fresh(p)
    # turn carbs & fat on through the stored setting the app reads
    p.evaluate("""()=>{const k='iron-ledger-v1';const s=JSON.parse(localStorage.getItem(k)||'{}');s.cfOn=true;localStorage.setItem(k,JSON.stringify(s));}""")
    p.reload(); p.wait_for_timeout(800)
    logways.open_way(p, "numbers")
    if p.locator("#fCarb").count():
        p.fill("#fCal", "40"); p.fill("#fPro", "6"); p.fill("#fCarb", "1"); p.fill("#fFat", "3")
        p.fill("#fServ", "2"); p.fill("#fNote", "Bacon")
        p.click("#addFood"); p.wait_for_timeout(400)
        rows = p.evaluate(ROWS)
        check("carbs and fat multiply too", rows and rows[-1].get("carb") == 2 and rows[-1].get("fat") == 6, rows)
    else:
        check("carbs and fat fields could be turned on for the check", False, "no #fCarb after setting cf")

    # ---- a phone's rules: 16px field, 44px tall ----
    fresh(p)
    logways.open_way(p, "numbers")
    m = p.evaluate("""()=>{const e=document.getElementById('fServ');const r=e.getBoundingClientRect();
      return {fs:parseFloat(getComputedStyle(e).fontSize),h:r.height,im:e.inputMode}}""")
    check("the servings field is 16px or more (no iOS zoom) and 44px tall", m["fs"] >= 16 and m["h"] >= 44, m)
    check("it brings up a keypad with a decimal point", m["im"] == "decimal", m)

    check("no page errors", not errs, "; ".join(errs[:3]))
    b.close()

fails = [r for r in res if r[0] == "FAIL"]
for r in res:
    print(("  " if r[0] == "PASS" else "✕ ") + r[1] + ("" if r[0] == "PASS" else "  [" + r[2] + "]"))
print("%d passed, %d FAILED" % (len(res) - len(fails), len(fails)))
sys.exit(1 if fails else 0)
