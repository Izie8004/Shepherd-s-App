"""Pure date, recurrence, and display helpers (no Kivy imports)."""

from calendar import monthrange
from datetime import date, datetime, timedelta

DATE_FMT = "%Y-%m-%d"
DT_FMT = "%Y-%m-%d %H:%M:%S"

REPEAT_OPTIONS = [
    ("none", "Does not repeat"),
    ("daily", "Daily"),
    ("weekly", "Weekly"),
    ("biweekly", "Every 2 weeks"),
    ("monthly", "Monthly"),
]
REPEAT_LABELS = dict(REPEAT_OPTIONS)
REPEAT_SHORT = {"none": "", "daily": "Daily", "weekly": "Weekly", "biweekly": "Every 2 weeks", "monthly": "Monthly"}


def now_local():
    return datetime.now().replace(microsecond=0)


def parse_dt(value):
    if isinstance(value, datetime):
        return value.replace(microsecond=0)
    text = str(value).strip()
    for fmt in (DT_FMT, "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S", DATE_FMT):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    raise ValueError("Not a valid date/time: %r" % (value,))


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value).strip()[:10])


def fmt_dt(value):
    return parse_dt(value).strftime(DT_FMT)


def fmt_date(value):
    return parse_date(value).isoformat()


def fmt_date_opt(value):
    return fmt_date(value) if value else ""


def add_months(dt, months):
    month_index = dt.month - 1 + months
    year = dt.year + month_index // 12
    month = month_index % 12 + 1
    day = min(dt.day, monthrange(year, month)[1])
    return dt.replace(year=year, month=month, day=day)


def next_occurrence(dt, repeat):
    repeat = (repeat or "none").lower()
    if repeat == "daily":
        return dt + timedelta(days=1)
    if repeat == "weekly":
        return dt + timedelta(days=7)
    if repeat == "biweekly":
        return dt + timedelta(days=14)
    if repeat == "monthly":
        return add_months(dt, 1)
    return None


def advance_occurrence(due, repeat, after=None, include_current=False):
    """Return the next occurrence after ``after``. None for one-off reminders."""
    repeat = (repeat or "none").lower()
    if repeat == "none":
        return None
    after = after or now_local()
    candidate = due if include_current else next_occurrence(due, repeat)
    guard = 0
    while candidate <= after and guard < 10000:
        candidate = next_occurrence(candidate, repeat)
        guard += 1
    return candidate


def fmt_money(amount, symbol="$"):
    try:
        value = float(amount or 0)
    except (TypeError, ValueError):
        value = 0.0
    return "%s%s" % (symbol or "", format(value, ",.2f"))


def initials(name):
    parts = [p for p in str(name or "").replace(".", " ").split() if p]
    if not parts:
        return "?"
    if len(parts) == 1:
        return parts[0][:2].upper()
    return (parts[0][0] + parts[-1][0]).upper()


def first_name(name):
    parts = str(name or "").strip().split()
    return parts[0] if parts else "friend"


def fmt_time(dt):
    text = dt.strftime("%I:%M %p")
    return text[1:] if text.startswith("0") else text


def _as_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    return parse_date(value)


def fmt_date_long(d):
    d = _as_date(d)
    return "%s, %d %s %d" % (d.strftime("%A"), d.day, d.strftime("%B"), d.year)


def fmt_date_short(d):
    d = _as_date(d)
    return "%s, %d %s" % (d.strftime("%a"), d.day, d.strftime("%b"))


def fmt_date_medium(d):
    d = _as_date(d)
    today = date.today()
    text = "%s %d %s" % (d.strftime("%b"), d.day, d.strftime("%Y"))
    if d.year == today.year:
        text = "%s %d" % (d.strftime("%b"), d.day)
    return text


def human_date(value, now=None):
    """'Today', 'Tomorrow', or 'Fri, 19 Dec' for a date or datetime."""
    d = value.date() if isinstance(value, datetime) else parse_date(value)
    today = (now or now_local()).date()
    if d == today:
        return "Today"
    if d == today + timedelta(days=1):
        return "Tomorrow"
    if d == today - timedelta(days=1):
        return "Yesterday"
    return fmt_date_short(d)


def human_datetime(value, now=None, year=False):
    dt = parse_dt(value)
    now = now or now_local()
    today = now.date()
    d = dt.date()
    day_part = human_date(d, now)
    if day_part in ("Today", "Tomorrow", "Yesterday"):
        return "%s, %s" % (day_part, fmt_time(dt))
    if year or d.year != today.year:
        return "%s %d %s, %s" % (d.strftime("%a"), d.day, d.strftime("%b %Y"), fmt_time(dt))
    return "%s %d %s, %s" % (d.strftime("%a"), d.day, d.strftime("%b"), fmt_time(dt))


def days_ago_text(value, now=None):
    d = value.date() if isinstance(value, datetime) else parse_date(value)
    today = (now or now_local()).date()
    days = (today - d).days
    if days <= 0:
        return "today"
    if days == 1:
        return "yesterday"
    if days < 7:
        return "%d days ago" % days
    if days < 30:
        weeks = days // 7
        return "%d week%s ago" % (weeks, "" if weeks == 1 else "s")
    if days < 365:
        months = days // 30
        return "%d month%s ago" % (months, "" if months == 1 else "s")
    years = days // 365
    return "%d year%s ago" % (years, "" if years == 1 else "s")


def relative_moment(value, now=None):
    """Compact '3h ago' / 'in 20m' for activity rows."""
    dt = parse_dt(value) if not isinstance(value, datetime) else value
    now = now or now_local()
    seconds = int((dt - now).total_seconds())
    future = seconds > 0
    seconds = abs(seconds)
    if seconds < 60:
        text = "now"
        return "just now" if not future else "in a moment"
    if seconds < 3600:
        text = "%dm" % (seconds // 60)
    elif seconds < 86400:
        text = "%dh" % (seconds // 3600)
    elif seconds < 86400 * 7:
        text = "%dd" % (seconds // 86400)
    else:
        text = "%dw" % (seconds // (86400 * 7))
    return ("in " + text) if future else (text + " ago")


def until_text(value, now=None):
    """'in 25 min', 'in 2 days', or '2 days overdue'."""
    dt = parse_dt(value) if not isinstance(value, datetime) else value
    now = now or now_local()
    seconds = int((dt - now).total_seconds())
    if seconds >= 0:
        if seconds < 60:
            return "due now"
        if seconds < 3600:
            return "in %d min" % max(1, round(seconds / 60))
        if seconds < 86400:
            hours = round(seconds / 3600)
            return "in %d hour%s" % (hours, "" if hours == 1 else "s")
        days = seconds // 86400
        if days < 14:
            return "in %d day%s" % (days, "" if days == 1 else "s")
        weeks = days // 7
        return "in %d week%s" % (weeks, "" if weeks == 1 else "s")
    seconds = -seconds
    if seconds < 3600:
        return "%d min overdue" % max(1, round(seconds / 60))
    if seconds < 86400:
        hours = round(seconds / 3600)
        return "%d hour%s overdue" % (hours, "" if hours == 1 else "s")
    days = seconds // 86400
    return "%d day%s overdue" % (days, "" if days == 1 else "s")


def greeting(now=None):
    hour = (now or now_local()).hour
    if hour < 12:
        return "Good morning"
    if hour < 17:
        return "Good afternoon"
    return "Good evening"


def date_from_input(text):
    """Parse a typed date such as 2026-12-19 or 19/12/2026."""
    text = (text or "").strip()
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y", "%d %B %Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None
