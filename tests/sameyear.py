"""Early in January, run as if it were the last days of December.

The Log and Progress show one year at a time, and some suites log a few days
or weeks back and then look for those days there. On 1 January 2027 `coach`
and `progress` failed like that with nothing wrong in the app, on the live
build too, and every deploy would have been stopped for weeks.

    import answered
    import sameyear
    T = sameyear.today(30)     # the furthest back this suite logs and looks

today(back) is today, unless that many days ago was last year. Then it is
28 December, and every page opened afterwards has a clock that agrees. The year
turning over is tested on purpose, in days.py; this is only for suites that are
about something else.
"""
from playwright.sync_api import Browser
import datetime

_back = [0]
_new_context = Browser.new_context

CLOCK = """
 (() => {
   const REAL = Date, off = -%d * 86400000;
   class FD extends REAL { constructor(...a){ if(!a.length) super(REAL.now()+off); else super(...a);} static now(){return REAL.now()+off;} }
   window.Date = FD;
 })();
"""


def today(back):
    t = datetime.date.today()
    if (t - datetime.timedelta(days=back)).year == t.year: return t
    was = datetime.date(t.year - 1, 12, 28)
    _back[0] = (t - was).days
    return was


def new_context(self, *a, **k):
    ctx = _new_context(self, *a, **k)
    if _back[0]: ctx.add_init_script(CLOCK % _back[0])
    return ctx


Browser.new_context = new_context
