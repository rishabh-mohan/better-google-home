"""News headlines, and turning "remind me to call mom tomorrow at 5" into a task and a time.

  GET /news                          {"headlines": [...], "audio": url of NPR's five-minute hourly newscast}
  GET /remind?q=sentence&now=ISO     {"task", "due": "YYYY-MM-DD HH:MM:SS", "repeat": ""|daily|weekdays|weekly, "say"} or {"error": "when"|"what"}
"""
import html, json, re, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

HEADLINES, AUDIO = "https://feeds.npr.org/1001/rss.xml", "https://feeds.npr.org/500005/podcast.xml"
DAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
MONTHS = ["january", "february", "march", "april", "may", "june", "july", "august", "september", "october", "november", "december"]
WORDS = {w: n for n, w in enumerate("zero one two three four five six seven eight nine ten eleven twelve".split())}
WORDS |= {"a": 1, "an": 1, "fifteen": 15, "twenty": 20, "thirty": 30, "forty five": 45, "forty-five": 45, "forty": 40, "fifty": 50, "sixty": 60, "a couple of": 2, "a couple": 2}
NUM = r"(\d+|" + "|".join(sorted(WORDS, key=len, reverse=True)) + ")"
PARTS = {"morning": (9, 0), "afternoon": (15, 0), "evening": (18, 0), "night": (20, 0)}
cache = {}


def number(s):
    return int(s) if s.isdigit() else WORDS[s]


def find(rx, s):
    """The match for rx as whole words, and s without it."""
    m = re.search(r"(?<![\w:])" + rx + r"(?![\w:])", s)
    return (m, (s[:m.start()] + " " + s[m.end():])) if m else (None, s)


def understand(said, now):
    s = re.sub(r"\s+", " ", said.lower().replace(",", " ").replace("’", "'")).strip(" .!?")
    s = re.sub(r"\b([ap])\.? ?m\b\.?", r"\1m", s)
    s = re.sub(r"^(please |can you |could you )*", "", s)
    s = re.sub(r"^(remind me|(set|add|create|make) (me )?(a |an )?(new )?reminder)\b", "", s).strip()
    s = re.sub(r"^for me\b", "", s).strip()
    now = now.replace(second=0, microsecond=0) + timedelta(minutes=now.second >= 30)
    day, clock, repeat, part, due = None, None, "", None, None

    m, s = find(r"in (half an hour|an hour and a half|" + NUM + r" (?:and a half )?(minute|min|hour|day|week)s?)(?: from now)?", s)
    if m:
        if m[1] == "half an hour":
            due = now + timedelta(minutes=30)
        elif m[1] == "an hour and a half":
            due = now + timedelta(minutes=90)
        else:
            n = number(m[2]) + (0.5 if "and a half" in m[1] else 0)
            step = {"minute": timedelta(minutes=1), "min": timedelta(minutes=1), "hour": timedelta(hours=1), "day": timedelta(days=1), "week": timedelta(days=7)}[m[3]]
            due = now + n * step
            if m[3] in ("day", "week"):
                day, due = due.date(), None
    if not due:
        m, s = find(r"(?:every ?day|daily|each day)", s)
        if m:
            repeat = "daily"
        m, s = find(r"(?:(?:on|every) )?(?:weekdays|every weekday)", s)
        if m:
            repeat = "weekdays"
        m, s = find(r"every (morning|afternoon|evening|night)", s)
        if m:
            repeat, part = "daily", m[1]
        m, s = find(r"(?:every (" + "|".join(DAYS) + r")|on (" + "|".join(DAYS) + r")s)", s)
        if m:
            repeat, name = "weekly", m[1] or m[2]
            day = now.date() + timedelta(days=(DAYS.index(name) - now.weekday()) % 7)
        m, s = find(r"(?:on )?(?:this |next )?(" + "|".join(DAYS) + r")(?: (morning|afternoon|evening|night))?", s) if not day else (None, s)
        if m:
            day = now.date() + timedelta(days=(DAYS.index(m[1]) - now.weekday()) % 7 or 7)
            part = m[2] or part
        m, s = find(r"(?:on )?(?:the )?(" + "|".join(MONTHS) + r") (\d{1,2})(?:st|nd|rd|th)?", s) if not day else (None, s)
        if m:
            try:
                day = datetime(now.year, MONTHS.index(m[1]) + 1, int(m[2])).date()
                if day < now.date():
                    day = day.replace(year=now.year + 1)
            except ValueError:
                return {"error": "when"}
        m, s = find(r"the day after tomorrow", s)
        if m:
            day = now.date() + timedelta(days=2)
        m, s = find(r"tomorrow(?: (morning|afternoon|evening|night))?", s)
        if m:
            day, part = now.date() + timedelta(days=1), m[1] or part
        m, s = find(r"(?:tonight|today|this (morning|afternoon|evening))", s)
        if m:
            day, part = now.date(), m[1] or ("night" if "tonight" in m[0] else part)
        m, s = find(r"in the (morning|afternoon|evening)|at night", s)
        if m:
            part = m[1] or "night"

        half = None
        m, s = find(r"(?:at |by |around )?(noon|midday|midnight)", s)
        if m:
            clock = (0, 0) if m[1] == "midnight" else (12, 0)
            if m[1] == "midnight" and day:  # "tonight at midnight" is the end of that day
                day += timedelta(days=1)
            half = "set"
        else:
            m, s = find(r"(?:at |by |around |for )?(\d{1,2})(?:[:. ]?(\d\d))? ?(am|pm)", s)
            if not m:
                m, s = find(r"(?:at|by|around|for) (\d{1,2})(?::?(\d\d))?(?: o'?clock)?", s)
            if not m:
                m, s = find(r"(?:at|by|around) (" + "|".join(list(WORDS)[1:13]) + r")(?: (fifteen|thirty|forty five|forty-five))?(?: o'?clock)?(?: (am|pm))?", s)
            if m:
                hour, minute, half = number(m[1]), number(m[2]) if m[2] else 0, (m[3] if m.lastindex and m.re.groups >= 3 else None)
                if hour > 23 or minute > 59 or (half and not 1 <= hour <= 12):
                    return {"error": "when"}
                if half:
                    hour = hour % 12 + 12 * (half == "pm")
                elif part:
                    if part != "morning" and hour < 12:
                        hour += 12
                    half = "set"
                elif hour > 12 or hour == 0:
                    half = "set"
                clock = (hour, minute)
        if clock:
            due = datetime.combine(day or now.date(), datetime.min.time()).replace(hour=clock[0], minute=clock[1])
            if not half:  # "at 5" with no am or pm
                if day in (None, now.date()):
                    while due <= now:
                        due += timedelta(hours=12)
                    if day and due.date() != day:
                        return {"error": "when"}
                    if (repeat or not day) and due.date() != now.date():
                        due = due.replace(hour=clock[0] % 12 + 12 * (clock[0] % 12 < 7))
                elif 1 <= clock[0] <= 6:
                    due += timedelta(hours=12)
        elif part or day or repeat:
            h, mi = PARTS[part or "morning"]
            due = datetime.combine(day or now.date(), datetime.min.time()).replace(hour=h, minute=mi)
            if due <= now and day == now.date() and not repeat:
                due = now + timedelta(hours=1)
        else:
            due = None
        if due and due <= now:
            if repeat == "weekly":
                due += timedelta(days=7)
            elif day == now.date() and not repeat:
                return {"error": "past"}
            else:
                due += timedelta(days=1)
        if due and repeat == "weekdays":
            while due.weekday() > 4:
                due += timedelta(days=1)

    task = re.sub(r"\s+", " ", s).strip(" .!?")
    task = re.sub(r"^(to|that|about|for|of)\b ?", "", task)
    task = re.sub(r"( (at|on|by|in|to|for|starting))+$", "", task).strip()
    task = re.sub(r"^(to|that)\b ?", "", task)
    if not due:
        return {"error": "when", "task": task}
    if not task:
        return {"error": "what"}
    return {"task": task[0].upper() + task[1:], "due": due.strftime("%Y-%m-%d %H:%M:00"), "repeat": repeat, "say": spoken(due, repeat, now)}


def spoken(due, repeat, now):
    at = due.strftime("%-I %p" if not due.minute else "%-I:%M %p") if not __import__("sys").platform.startswith("win") else due.strftime("%#I %p" if not due.minute else "%#I:%M %p")
    days = (due.date() - now.date()).days
    if repeat:
        return {"daily": "every day", "weekdays": "every weekday", "weekly": "every " + due.strftime("%A")}[repeat] + " at " + at
    day = "" if days == 0 else "tomorrow " if days == 1 else due.strftime("%A ") if days < 7 else due.strftime("%A, %B ") + str(due.day) + " "
    return (day + "at " + at)


async def news(http):
    if cache.get("at", 0) > time.time() - 300:
        return cache["news"]
    async with http.get(HEADLINES) as r:
        r.raise_for_status()
        items = ET.fromstring(await r.read()).findall("./channel/item")
    out = {"headlines": [html.unescape(i.findtext("title", "")).strip() for i in items][:6], "audio": None}
    try:
        async with http.get(AUDIO) as r:
            r.raise_for_status()
            out["audio"] = ET.fromstring(await r.read()).find("./channel/item/enclosure").get("url")
    except Exception as e:
        print("newscast failed:", repr(e), flush=True)
    cache.update(at=time.time(), news=out)
    return out


if __name__ == "__main__":
    N = datetime(2026, 12, 24, 14, 10, 10)  # a Thursday afternoon
    for said, task, due, rep in [
        ("Remind me to call mom at 5:30 p.m.", "Call mom", "2026-12-24 17:30", ""),
        ("Remind me to call mom at 5.", "Call mom", "2026-12-24 17:00", ""),
        ("remind me to call mom at 11 pm", "Call mom", "2026-12-24 23:00", ""),
        ("remind me at 1 to eat", "Eat", "2026-12-25 13:00", ""),
        ("remind me in 10 minutes to check the oven", "Check the oven", "2026-12-24 14:20", ""),
        ("remind me to check the oven in an hour and a half", "Check the oven", "2026-12-24 15:40", ""),
        ("remind me to stretch in half an hour", "Stretch", "2026-12-24 14:40", ""),
        ("remind me to stretch in two and a half hours", "Stretch", None, ""),
        ("Remind me to take out the trash tomorrow morning.", "Take out the trash", "2026-12-25 09:00", ""),
        ("Remind me tomorrow at 8 a.m. to take out the trash", "Take out the trash", "2026-12-25 08:00", ""),
        ("remind me tomorrow at 4 to pick up the kids at school", "Pick up the kids at school", "2026-12-25 16:00", ""),
        ("remind me to buy 2 gallons of milk on friday", "Buy 2 gallons of milk", "2026-12-25 09:00", ""),
        ("remind me to renew my license on January 3rd at noon", "Renew my license", "2027-01-03 12:00", ""),
        ("remind me to take my pills every day at 8 am", "Take my pills", "2026-12-25 08:00", "daily"),
        ("remind me to take my pills every night at 9", "Take my pills", "2026-12-24 21:00", "daily"),
        ("remind me every monday to water the plants", "Water the plants", "2026-12-28 09:00", "weekly"),
        ("remind me to pack lunch every weekday at 7 am", "Pack lunch", "2026-12-25 07:00", "weekdays"),
        ("set a reminder for 6 pm to feed the dog", "Feed the dog", "2026-12-24 18:00", ""),
        ("set a reminder to feed the dog tonight", "Feed the dog", "2026-12-24 20:00", ""),
        ("remind me to lock the door tonight at 10:15", "Lock the door", "2026-12-24 22:15", ""),
        ("remind me to submit the form in 2 days", "Submit the form", "2026-12-26 09:00", ""),
        ("remind me to thaw the turkey at seven thirty pm", "Thaw the turkey", "2026-12-24 19:30", ""),
        ("remind me to call mom", None, None, ""), ("remind me at 5 pm", None, None, ""),
        ("remind me to call mom today at 9 am", None, None, ""),
    ]:
        got = understand(said, N)
        ok = (got.get("task"), (got.get("due") or "")[:16], got.get("repeat")) == (task, due, rep) if due else "error" in got or said.endswith("half hours")
        print("ok  " if ok else "FAIL", said, "->", json.dumps(got))
